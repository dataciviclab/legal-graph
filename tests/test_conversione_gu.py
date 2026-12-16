"""Coerenza tra esito parlamentare (`esito`) e fatto pubblicato dalla GU (`esito_gu`).

Design: questi test verificano **proprietà** che devono valere sempre, non
righe specifiche di dati live. Gli elenchi di URN noti (legal-graph#91) sono
stati rimossi: un DL che viene convertito upstream faceva fallire il gate
senza alcuna regressione di codice. Le discrepanze residue (iter `in_esame`/`restituito`
con GU `convertito`) sono uno stato ammesso e vanno lette come data quality,
non come errore di build.
"""

from __future__ import annotations

import pytest

from legal_graph.mcp import db


@pytest.fixture(scope="module")
def edges_gu(con):
    """Skip su un mart costruito prima di `esito_gu` (colonna assente)."""
    if not db._has_col(con, "edges", "esito_gu"):
        pytest.skip("mart senza esito_gu: build precedente a legal-graph#91")
    return con


@pytest.mark.parametrize(
    ("gu", "allowed"),
    [
        # GU convertito: l'iter o è allineato o è rimasto indietro (gap noto).
        # `restituito` può precedere la conversione (DL restituito al Governo e
        # ripresentato) e resta nell'iter finché lo snapshot parlamentare non
        # recepisce la legge: il fatto formale GU prevale.
        ("convertito", {"convertito", "in_esame", "restituito"}),
        # GU mancata conversione: l'iter non può dire convertito.
        ("mancata_conversione", {"in_esame", "decaduto"}),
    ],
)
def test_esito_gu_coerente(edges_gu, gu, allowed):
    rows = edges_gu.execute(
        "SELECT source_id, esito FROM edges "
        "WHERE relation='converte_decreto_legge' AND esito_gu = ?",
        [gu],
    ).fetchall()
    incompatibili = [(urn, esito) for urn, esito in rows if esito not in allowed]
    assert not incompatibili, (
        f"{len(incompatibili)} conversioni con esito_gu={gu} e iter incompatibile: "
        f"{incompatibili[:5]}"
    )


def test_copertura_conversioni_dal_2024(edges_gu):
    """Dal 2024 la GU copre; un `convertito` senza esito_gu è un buco di parse."""
    n = edges_gu.execute(
        """
        SELECT count(*) FROM edges
        WHERE relation='converte_decreto_legge' AND esito='convertito'
          AND TRY_CAST(regexp_extract(source_id, ':(\\d{4})-', 1) AS INT) >= 2024
          AND esito_gu IS NULL
        """
    ).fetchone()[0]
    assert n == 0, f"{n} conversioni dal 2024 senza atto in Gazzetta"


def test_prima_del_2023_resta_null(edges_gu):
    """La GU pubblica dal 2024: gli atti precedenti non hanno esito formale."""
    n = edges_gu.execute(
        """
        SELECT count(*) FROM edges
        WHERE relation='converte_decreto_legge'
          AND TRY_CAST(regexp_extract(source_id, ':(\\d{4})-', 1) AS INT) <= 2022
          AND esito_gu IS NOT NULL
        """
    ).fetchone()[0]
    assert n == 0


def test_nessun_fan_out(edges_gu):
    tot, distinte = edges_gu.execute(
        "SELECT count(*), count(DISTINCT (source_id, target_id)) FROM edges "
        "WHERE relation='converte_decreto_legge'"
    ).fetchone()
    assert tot == distinte


def test_esito_gu_solo_sulle_conversioni(edges_gu):
    n = edges_gu.execute(
        "SELECT count(*) FROM edges "
        "WHERE relation <> 'converte_decreto_legge' "
        "AND (esito_gu IS NOT NULL OR esito_gu_data IS NOT NULL)"
    ).fetchone()[0]
    assert n == 0


def test_esito_gu_porta_la_data_della_gazzetta(edges_gu):
    """Il fatto formale include anche quando la GU ha pubblicato l'atto."""
    n = edges_gu.execute(
        "SELECT count(*) FROM edges "
        "WHERE relation='converte_decreto_legge' "
        "AND esito_gu IS NOT NULL AND esito_gu_data IS NULL"
    ).fetchone()[0]
    assert n == 0, f"{n} conversioni con esito_gu senza data Gazzetta"


def test_parse_id_urn_e_fallback_dl():
    """Il join legge sia l'URN sia il fallback `dl:YYYY-N` (nessun arco oggi,
    ma un DL post-2024 nel fallback perderebbe `esito_gu` in silenzio)."""
    import duckdb

    rows = duckdb.connect().execute(
        """
        SELECT s,
               TRY_CAST(COALESCE(NULLIF(regexp_extract(s, ':(\\d{4})-', 1), ''),
                                 NULLIF(regexp_extract(s, 'dl:(\\d{4})-', 1), '')) AS INT) AS anno,
               TRY_CAST(COALESCE(NULLIF(regexp_extract(s, ';(\\d+)$', 1), ''),
                                 NULLIF(regexp_extract(s, 'dl:\\d{4}-(\\d+)$', 1), '')) AS INT) AS numero
        FROM (VALUES
            ('urn:nir:stato:decreto.legge:2026-04-03;42'),
            ('dl:1996-254'),
            ('dl:2025-10')
        ) t(s)
        """
    ).fetchall()
    assert rows[0][1:] == (2026, 42)
    assert rows[1][1:] == (1996, 254)
    assert rows[2][1:] == (2025, 10)
