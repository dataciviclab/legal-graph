"""Legal Graph — bilancio di copertura (mart_legal_coverage).

Il compose scarta le righe che non riesce a collegare: senza questo mart il
grafo sembra completo (0 dangling) mentre una parte delle citazioni upstream
non entra. Questi test proteggono il contratto della tabella e il fatto che
non diverga dal grafo pubblicato.

Usage:
  pytest tests/ -q
"""

from __future__ import annotations

import pytest

# La connessione ai mart (coverage + edges inclusi) è la fixture `con`
# di `tests/conftest.py`.


class TestCoverageContract:
    def test_columns(self, con):
        cols = {r[0] for r in con.execute("DESCRIBE coverage").fetchall()}
        assert {
            "relation",
            "upstream",
            "upstream_rows",
            "natural_pairs",
            "edges",
            "edge_pct",
            "note",
            "formulaic_edges",
            "formulaic_pct",
            "reading_clause_edges",
            "missing_evidence_edges",
            "missing_evidence_pct",
            "lost_temporal",
            "lost_in_catalogo",
            "lost_dominio_ue",
            "lost_fuori_perimetro",
            "lost_in_corpus",
            "lost_altro",
            "collapsed",
        } <= cols

    def test_one_row_per_relation(self, con):
        dups = con.execute("""
            SELECT relation, COUNT(*) FROM coverage GROUP BY 1 HAVING COUNT(*) > 1
        """).fetchall()
        assert not dups, f"relation duplicate in coverage: {dups}"

    def test_no_relation_missing(self, con):
        """Ogni relazione del grafo deve comparire nel bilancio."""
        missing = con.execute("""
            SELECT DISTINCT e.relation
            FROM edges e
            LEFT JOIN coverage c ON c.relation = e.relation
            WHERE c.relation IS NULL
        """).fetchall()
        assert not missing, f"relazioni senza bilancio: {[m[0] for m in missing]}"

    def test_edges_match_graph(self, con):
        """Il bilancio non può divergere dal mart: edges = COUNT(*) per relazione."""
        diff = con.execute("""
            SELECT c.relation, c.edges, e.n
            FROM coverage c
            JOIN (SELECT relation, COUNT(*) AS n FROM edges GROUP BY 1) e
              ON e.relation = c.relation
            WHERE c.edges <> e.n
        """).fetchall()
        assert not diff, f"coverage divergente da edges: {diff[:5]}"

    def test_edge_pct_range(self, con):
        bad = con.execute("""
            SELECT relation, edge_pct FROM coverage
            WHERE edge_pct IS NOT NULL AND (edge_pct < 0 OR edge_pct > 100)
        """).fetchall()
        assert not bad, f"edge_pct fuori range: {bad}"


class TestFunnel:
    """Le relazioni con un funnel reale devono avere numeri propri."""

    @pytest.mark.parametrize(
        "relation",
        ["riferimento", "abroga", "diventa_legge", "invoca_parametro", "emendamento"],
    )
    def test_funnel_declared(self, con, relation):
        row = con.execute(
            """SELECT upstream, upstream_rows, natural_pairs, edge_pct
               FROM coverage WHERE relation = ?""",
            [relation],
        ).fetchone()
        assert row is not None, f"{relation} assente dal bilancio"
        upstream, upstream_rows, natural_pairs, edge_pct = row
        assert upstream, f"{relation}: upstream non dichiarato"
        assert upstream_rows and upstream_rows > 0, f"{relation}: upstream_rows vuoto"
        assert natural_pairs and natural_pairs > 0, f"{relation}: natural_pairs vuoto"
        assert natural_pairs <= upstream_rows, (
            f"{relation}: coppie distinte ({natural_pairs}) > righe ({upstream_rows})"
        )
        assert edge_pct is not None, f"{relation}: edge_pct assente"

    def test_emendamenti_grano_upstream(self, con):
        """Il denominatore è il mart a grano emendamento, non i documenti.

        Dal 2026-12 `senato-akn.mart_emendamenti` è già deduplicato su
        (legislatura, fase, emend_id): `upstream_rows` e `natural_pairs`
        coincidono per costruzione. Prima il clean portava una riga per
        documento (copie replicate) e il denominatore contava coppie distinte.
        """
        upstream_rows, natural_pairs = con.execute(
            "SELECT upstream_rows, natural_pairs FROM coverage WHERE relation = 'emendamento'"
        ).fetchone()
        assert upstream_rows == natural_pairs, (
            f"mart emendamenti non al grano dichiarato: "
            f"{upstream_rows} righe vs {natural_pairs} coppie"
        )

    def test_emendamenti_quota_collegati(self, con):
        """Quota emendamenti collegati all'atto, sul denominatore giusto.

        `emendamento` non è 1:1: il denominatore sono gli emendamenti
        (legislatura, fase, emend_id), non i nodi. `emend_id` è il numero
        *dentro* l'atto ("1.1" esiste in centinaia di atti): contare i nodi
        darebbe una quota di orfani sbagliata.
        """
        pct = con.execute(
            "SELECT edge_pct FROM coverage WHERE relation = 'emendamento'"
        ).fetchone()[0]
        assert pct is not None, "emendamento senza funnel dichiarato"
        assert pct >= 80, f"emendamenti collegati al {pct}% (atteso >=80%)"

    def test_formulaici_dichiarati(self, con):
        """Gli edge formulaici restano nel conteggio, ma sono dichiarati.

        Il funnel non deve sembrare migliore solo perché un edge è etichettato:
        `edges` è il lordo, `formulaic_edges` dice quanti sono di preambolo.
        """
        edges, formulaic = con.execute(
            "SELECT edges, formulaic_edges FROM coverage WHERE relation = 'riferimento'"
        ).fetchone()
        ricalcolati = con.execute(
            "SELECT COUNT(*) FROM edges WHERE is_formulaic"
        ).fetchone()[0]
        assert formulaic == ricalcolati, (formulaic, ricalcolati)
        assert 0 < formulaic < edges, (formulaic, edges)

        missing = con.execute(
            "SELECT missing_evidence_edges FROM coverage WHERE relation = 'riferimento'"
        ).fetchone()[0]
        ricalcolati_missing = con.execute(
            "SELECT COUNT(*) FROM edges WHERE evidence_kind = 'missing'"
        ).fetchone()[0]
        assert missing == ricalcolati_missing, (missing, ricalcolati_missing)

        reading = con.execute(
            "SELECT reading_clause_edges FROM coverage WHERE relation = 'riferimento'"
        ).fetchone()[0]
        ricalcolate = con.execute(
            "SELECT COUNT(*) FROM edges WHERE is_reading_clause"
        ).fetchone()[0]
        assert reading == ricalcolate, (reading, ricalcolate)

    def test_citation_funnel_not_collapsing(self, con):
        """Guardrail: le citazioni non devono perdere più della metà delle coppie.

        Se il mapping URN o la guardia temporale peggiorano, questo test lo
        segnala prima che il calo arrivi a un'analisi pubblica.
        """
        pct = con.execute(
            "SELECT edge_pct FROM coverage WHERE relation = 'riferimento'"
        ).fetchone()[0]
        # Dal 2026-11 il denominatore include le citation AKN con bersaglio
        # fuori corpus (prima scartate a monte e quindi invisibili): entrano
        # nel grafo solo quelle il cui URN aggancia un nodo, quindi la quota
        # fisiologica scende (36,4% al primo build, era ~51% sul denominatore
        # dei soli risolti). La soglia protegge dal collasso, non dal cambio.
        assert pct >= 60, f"copertura citazioni al {pct}% (atteso >=60%)"

    def test_only_declared_funnels_have_denominator(self, con):
        """Nessun denominatore inventato sulle relazioni 1:1."""
        rels = {
            r[0]
            for r in con.execute(
                "SELECT relation FROM coverage WHERE upstream_rows IS NOT NULL"
            ).fetchall()
        }
        extra = rels - {
            "riferimento",
            "abroga",
            "diventa_legge",
            "invoca_parametro",
            "emendamento",
        }
        assert not extra, f"relazioni con denominatore non dichiarato: {extra}"

    @pytest.mark.parametrize(
        "relation,baseline",
        [
            # 2026-11: il denominatore include le citation AKN fuori corpus
            # (prima scartate a monte: 200.080 righe risolte soltanto).
            # 2026-11: denominatore = coppie URN del mart (stesso spazio degli
            # edge), non più righe del clean filename-based.
            # 2026-12-17: IC esclude le citazioni in nota redazionale GU
            # (`in_nota`) a monte: il denominatore scende a ~177k.
            ("riferimento", 176_757),
            # Il funnel legge il solo mart URN: dal 2026-11 include anche i
            # `repeal` AKN (prima letti da akn_relations), quindi regex + AKN
            # arrivano dalla stessa sorgente e deduplicati = 69.385.
            ("abroga", 69_385),
            # 2026-12-16: `mart_atti` ha URN su 5.661 atti.
            ("diventa_legge", 5_661),
            # 2026-12: denominatore = mart a grano emendamento (dedup upstream),
            # non più i documenti del clean (758.852 → 563.641 righe).
            ("emendamento", 563_641),
        ],
    )
    def test_upstream_numerators_stable(self, con, relation, baseline):
        """Drift delle righe upstream: banda ±20% sui numeratori dichiarati.

        Il funnel replica tre filtri del compose (`r.risolto`, guardia
        temporale, join DDL/leggi). Se il compose cambia un filtro e il funnel
        no, `upstream_rows` resta fermo mentre `edges` si muove: il rapporto
        scivola senza che nessun test su `edges` lo veda. Una banda (non il
        valore esatto) intercetta il drift strutturale senza fallire a ogni
        aggiornamento legittimo della fonte.
        """
        valore = con.execute(
            "SELECT upstream_rows FROM coverage WHERE relation = ?", [relation]
        ).fetchone()[0]
        basso, alto = baseline * 0.8, baseline * 1.2
        assert basso <= valore <= alto, (
            f"{relation}: upstream_rows {valore} fuori banda [{basso:.0f}, {alto:.0f}] "
            f"(baseline {baseline}) — il filtro del funnel è cambiato nel compose?"
        )


class TestPerditeRiferimento:
    """Le perdite di `riferimento` attribuite per causa (2026-11).

    Prima erano un numero solo (`100 - edge_pct`) e mescolavano tre lavori
    diversi: guardia temporale, atto noto senza nodo, direttiva UE senza nodo.
    """

    def test_bilancio_quadra(self, con):
        """edges + collapsed + perdite = coppie distinte. Nessun residuo ignoto."""
        row = con.execute("""
            SELECT natural_pairs, edges, lost_temporal, lost_in_catalogo,
                   lost_dominio_ue, lost_fuori_perimetro, lost_in_corpus,
                   lost_altro, collapsed
            FROM coverage WHERE relation = 'riferimento'
        """).fetchone()
        natural, edges, *rest = row
        assert all(v is not None for v in rest), f"bucket NULL: {row}"
        assert edges + sum(rest) == natural, (
            f"perdite non quadrano: edges {edges} + perdite/collassati {sum(rest)} "
            f"!= coppie {natural}"
        )

    def test_alias_allineati(self, con):
        """`senza_nodo_in_corpus` deve essere 0.

        Una coppia con `esito='in_corpus'` ha il nodo per costruzione: se
        manca, gli alias URN di `mart_legal_edges.sql` sono divergenti da
        quelli replicati in `mart_legal_coverage.sql`.
        """
        n = con.execute(
            "SELECT lost_in_corpus FROM coverage WHERE relation = 'riferimento'"
        ).fetchone()[0]
        assert n == 0, f"{n} coppie in_corpus senza nodo: alias divergenti"
