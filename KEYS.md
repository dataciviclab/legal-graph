# Cross-Repo Key Schema — Legal Graph

Data: 2026-09-07  
Aggiornato: 2026-12-16 (cutover ai mart consumer: IC, senato-akn, open-politica, costituzione-italiana, gu-monitor)
Stato: ATTUALE — contratto chiavi per il compose e per i bridge cross-repo

## Architettura (oggi)

```
upstream (GCS / GitHub raw)
  → compose toolkit (compose/legal-graph + compose/legal-index)
  → out/data/mart/legal_graph/2026/  · out/data/mart/legal_texts/2026/  · out/data/mart/legal_index/2026/
      mart_legal_nodes · edges · node_metrics · search_keys · node_rel · emend_leg
      mart_legal_texts · mart_legal_massime (legal_texts)
      mart_legal_search_terms (legal_index)
  → MCP legal-graph (search thin / node views / legal_text / query / insights)
```

`attua_delega`: edge tipizzato nel mart (D.Lgs → legge-base), non solo hint runtime.


## Cutover ai mart consumer (2026-12-16)

`legal-graph` non legge più i clean pesanti: `mart_lg_atti` (identità e
metadati atto, corpus + atti_api), `mart_lg_relazioni` (riferimenti+AKN
tipizzate, `stg_riferimenti`), `mart_lg_catalogo`, `mart_lg_direttive`,
`mart_atti`/`mart_dl`/`mart_fasi_ddl`/`mart_relazioni_parlamentari`/
`mart_votazioni_senato`/`mart_persone`, `mart_pronunce`/`mart_pronunce_testi`/
`mart_massime_preview`/`mart_iter_ddl`, `mart_normativi_urn` (2024-2026) e
`mart_conversioni_dl`. Le chiavi e i bridge restano quelli sotto.

## Le Chiavi

### id_ddl / atto_num (chiave parlamentare — Senato)

```
58074
```

- **open-politica** (`senato_ddl`): `id_ddl` — 38,372 DDL (Leg13-19)
- **senato-akn** (`senato_corpus`): `atto_num` — 7,659 atti (derivato da `atto_dir`)
- **Stesso numero, nomi diversi.** `atto_dir = "Atto58074"` → `atto_num = 58074` = `id_ddl = 58074`
- **Overlap**: 1,944 atti presenti in entrambi i repo

### fase (chiave iter parlamentare)

```
S.1670
```

- **open-politica**: dal SPARQL `osr:fase` — 9,861 valori unici (Leg14-19)
- **senato-akn** (`senato_emendamenti`): da work_uri regex — 1,614 fasi uniche
- **1:1 con id_ddl dentro una legislatura**, many-to-many cross-legge
- **Join corretto**: `atto_num == id_ddl` (bridge esatto, PR #23)
- ⚠️ `fase` NON è usata nel join emend→atto: emend.fase è formato Senato (S.NNNN), ddl.fase è formato Camera (C.NNNN)

⚠️ **fase numero ≠ id_ddl**: il numero nella fase (es. 1689) è diverso da id_ddl (es. 55177). Sono due sistemi di numerazione diversi.

### URN:NIR (chiave universale — enacted legislation)

```
urn:nir:stato:legge:2012-12-24;234
```

- **italia-corpus**: 100% coverage (22,449 atti)
- **open-politica**: ~100% sui DDL promulgati (4,326 con URN); 845 URN non in corpus (misurato 2026-10-17 su `senato_ddl`)
- **Copre solo**: leggi, decreti diventati legge
- **Fetch API**: leggi ordinarie mancanti via `dettaglio-atto-urn` (atti_api support)

### attua_delega (D.Lgs → legge delega)

```
urn:nir:stato:decreto.legislativo:2023-03-31;43 → urn:nir:stato:legge:2022-06-21;78
```

- **Da 2026-10-17**: soglia `peso >= 1` (prima `>= 5`, che azzerava i D.Lgs post-2015 perché le citazioni nei preamboli valgono 1) + guardia temporale.
- `weight` = peso reale della citazione: **`weight < 5` = edge debole/euristico** (cross-reference possibili), `>= 5` = forte.
- Copertura: **1.375/3.356 D.Lgs (41,0%)**; 2022–2026: 85–100% per anno. Prima del fix: 498 (14,8%).
- Due euristiche: citation (`delega al governo` nel titolo della legge) + title-regex ("…della legge N/YYYY").
- `normativa_types` è il mart `mart_lg_atti` (`normativa` + `atti_api`): include le leggi fuori collezione fetchate via API. 182 D.Lgs agganciati via leggi API (top: L.124/2015 → 23).
- Nota produzione: `atti_api` è dentro il mart `italia-corpus.mart_lg_atti` (nessun support separato nel compose dal 2026-12).

### modifica (AKN insertion — atto che modifica un altro atto)

```
urn:nir:stato:decreto.legislativo:2026-07-03;136 → urn:nir:stato:decreto.legislativo:2014-07-04;102
```

- Da 2026-10-17: `akn_relations.rel_type='insertion'` → edge `modifica` (disposizioni inserite in un altro atto).
- Solo coppie con entrambi i nodi nel grafo: **12.661 edge**, 3.821 sorgenti, 5.376 target.
- `evidence = akn:activeModification`; guardia temporale `source_year >= target_year`.
- Non sostituisce `riferimento`: `insertion` è modifica attiva, non citazione.

### senatore_id / persona_id (chiave persona — cross-chamber)

```
senatore:25407 ↔ deputato:302741
```

- **open-politica** `ponte_persona`: match cognome+nome (Leg 13-19, 505 righe)
- **open-politica** `senato_anagrafica`: senatore_id da SPARQL Senato (Leg 13-19)
- **senato-akn** `senato_dibattito`: senatore_id (590 unici)
- **Stesso namespace** senatore_id tra firmatari e dibattito (189 overlap)
- **Edge `collega`**: ponte_persona → `senatore:*` ↔ `deputato:*` (**505 edge**, copertura piena del ponte)
- **Nodi persona**: 1.657 `senatore:*` (anagrafica + dibattito), **11.277 `deputato:*`** (anagrafica Camera tutte le legislature, fallback firmatari)

### filename (chiave Normattiva interna)

```
2012-12-24_023U0012_ORIGINALE_V0.md
```

- **italia-corpus**: PK del dataset normativa

## Le Mappe Cross-Repo

```
open-politica.id_ddl  ←→  senato-akn.atto_num        [1:1, esplicito]
open-politica.fase    ←→  senato-akn.emendamenti.fase  [NO — formati diversi]
open-politica.urn_normattiva  ←→  italia-corpus.urn   [1:1, ~100% sui promulgati]
open-politica.ponte_persona   ←→  senatore:* ↔ deputato:*  [collega edge]
```

Catena emend→atto: `emend.atto_num → nodo senato:{atto_num} → (DDL.urn_normattiva) → normativa.urn`

> Dal 2026-11 la chiave del bridge è **`fase`** (S.NNN), non `atto_num`: quest'ultimo
> è la directory di archiviazione e può essere replicata (fino a 57 copie per fase).
> Dal 2026-12 il compose legge `mart_fasi_ddl` (`fase + legislatura → id_ddl → senato:{id_ddl}`);
> `atto_num` resta solo come fallback quando la directory è unica (`n_atti_fase = 1`).
>
> Id del nodo emendamento: `senato:emend:{legislatura}:{fase}:{numero}` — la fase
> (S.NNN) è parte dell'identità, altrimenti lo stesso numero in atti diversi
> collassa su un nodo solo.

## I Marts del compose legal-graph (2026)

| Mart | Key | Uso |
|------|-----|-----|
| `mart_legal_nodes` | `id` (URN / namespace) | grafo nodi (`eiv` da `mart_lg_atti`) |
| `mart_legal_edges` | `(source_id, relation, target_id)` | grafo relazioni |
| `mart_legal_node_metrics` | `id` | intelligence MCP (insights, ranking) |
| `mart_legal_search_keys` | `id` + `id_num`/`id_year` | ranking `legal_search` |
| `mart_legal_node_rel` | `(id, relation)` | conteggi view overview/parliament |
| `mart_legal_emend_leg` | `(target_id, legislatura)` | emendamenti per DDL |
| `mart_legal_texts` | `id` | testi articoli Cost. + pronunce (locale/MCP) |
| `mart_legal_massime` | `sentenza_id` | massime (locale/MCP) |

> Storico dashboard (senato-akn `mart_per_*`) non fa più parte di questo repo.

## Tipi canonici (`nodes.tipo`)

Il mart espone **30 tipi** (prima 457, con date e `Legge ordinaria` mescolati a
`LEGGE`). Il filtro `legal_search(tipo=…)` confronta in maiuscolo:

| gruppo | valori |
|---|---|
| normativi | `LEGGE` · `LEGGE COSTITUZIONALE` · `LEGGE REGIONALE` · `DECRETO-LEGGE` · `DECRETO LEGISLATIVO` · `DECRETO LEGISLATIVO LUOGOTENENZIALE` · `DECRETO` · `DECRETO DEL PRESIDENTE DELLA REPUBBLICA` · `DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI` · `DECRETO MINISTERIALE` · `REGIO DECRETO` · `REGIO DECRETO LEGGE` · `REGIO DECRETO LEGISLATIVO` · `DECRETO LUOGOTENENZIALE` · `COSTITUZIONE` |
| parlamentari | `DDL` · `DDL COSTITUZIONALE` · `EMENDAMENTO` · `SOMMARIO` · `RISOLUZIONE` · `VOTAZIONE` · `ATTO CAMERA` |
| persone | `SENATORE` · `DEPUTATO` · `GIUDICE` |
| giurisprudenza | `SENTENZA` · `ORDINANZA` · `ATTO DI PROMOVIMENTO` |
| altro | `PNRR` · `ALTRO` (0,1%) |

Regola: un atto parlamentare è **sempre** `DDL` o `DDL COSTITUZIONALE`, anche se
open-politica mette la natura nel campo `tipo` (`Legge ordinaria`, una data,
`di conversione di decreto-legge`). La legge è il nodo URN, non il DDL.

## Bug Fixati

| # | Bug | Fix | Stato |
|---|-----|-----|-------|
| 1 | Dibattito clean droppa `atto_dir` | +`atto_num` da `path` | ✅ |
| 2 | Dashboard `atto_tag` usa 7 cifre | `Atto{N:08d}` | ✅ |
| 3 | Riferimenti source edges dangling | `regexp_extract(fonte_filename)` | ✅ |
| 4 | Emendamento edges 47% fantasma | JOIN con `legislatura` | ✅ |
| 5 | Fallback table schemas mismatch | 7-column schema | ✅ |
| 6 | `frbr_number` case mismatch | `FRBRnumber` | ✅ |

## Cosa è stato rimosso

- `senato-composed/` (dataset + marts) — il composed era un 3-way join che non funzionava (fase ≠ atto_num)
- `scripts/build_legislative_edges.py` — logica spostata in legal-graph
- `scripts/build_summaries.py` — le aggregazioni sono nei marts
- `dashboard/sources.py:load_edges()` — la dashboard non usa edges
- `data/derived/senato_edges.parquet` — non più necessario

### CELEX / urn:nir:eu (chiave direttive UE)

```
celex:32019L1937
```

- **italia-corpus** (`direttive_ue`): `celex` (una riga per direttiva) e
  `urn_varianti` — le due grafie Normattiva `direttivaue` e `direttiva.ue`,
  separate da **`|`** (gli URN contengono `;`).
- **legal-graph**: nodo `celex:{celex}`; gli edge `riferimento` con
  `bersaglio_urn` UE vengono mappati sul nodo via `urn_aliases`.
- Le due grafie non creano due nodi; il testo resta su EUR-Lex (`legal_text`
  restituisce `note` + `eurlex_url` + `eli_url`, senza `error`).
- **`stato` dei nodi UE**: `vigente`/`abrogato` da `in_vigore` di Cellar,
  `vigenza_fonte='cellar'`. Non è la vigenza italiana del corpus: chi filtra
  `stato='vigente'` trova solo le direttive ancora in vigore (757 su 2.343).

## Prossimi passi

- [x] Estendere coverage di `urn_normattiva` — ~100% sui promulgati; 845 leggi ordinarie mancanti (IC #68, dato 2026-10-17)
- [x] Materializzare nodi senatore da anagrafica (PR #25, issue #24)
- [x] Bridge senatore↔deputato via ponte_persona (PR #23)
- [x] `attua_delega`: soglia `peso >= 1` + guardia temporale (2026-10-17, 14,8% → 41,0%)
- [ ] Fetch restanti 845 URN leggi ordinarie (IC #68)
- [x] Backfill leggi-delega mancanti (82 URN in `atti_singoli`, 162/174 fetchati) → title-regex
- [x] Commit/publish `atti_api.parquet` in italia-corpus — IC #70 merged (171 atti su main)
- [x] Fase 0 gap: `modifica` da AKN insertion (+12.661 edge), deputati 2.693→11.277, `testo_atto` dangling 2.990→0
- [ ] Fase 1 gap: voti individuali (Camera+Senato) + interventi Camera
- [ ] Sync vigenza da API (IC #67) — parziale: dedup VIGENZA + override AKN (IC #74, LG #29); API act-level in spike IC #75
- [ ] Article-level edges Corte
