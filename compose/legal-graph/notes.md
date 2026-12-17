# Note tecniche — legal_graph

## Fonte

- Compose **mart-only**: nessun raw/clean proprio. I mart leggono supporti
  `external` da cinque produttori tramite il registry/GCS:
  - **italia-corpus**: `mart_lg_atti`, `mart_lg_relazioni`,
    `mart_lg_catalogo`, `mart_lg_direttive`, `mart_revisioni_costituzionali`
    (slug canonico `revisioni_costituzionali`);
  - **gu-monitor**: `mart_normativi_urn` (2024-2026) e `mart_conversioni_dl`;
  - **costituzione-italiana**: clean `articoli_costituzione`,
    `giudici_corte_costituzionale`, `atti_promovimento_corte_costituzionale`;
    mart `mart_pronunce`,
    `mart_massime_parametri`, `mart_massime_norme`, `mart_iter_ddl`;
  - **senato-akn**: `mart_documenti`, `mart_emendamenti`, `mart_interventi`;
  - **open-politica**: `mart_atti`, `mart_dl`, `mart_fasi_ddl`,
    `mart_relazioni_parlamentari`, `mart_votazioni_senato`, `mart_persone`;
    clean `camera_deputati_legislature` e `ponte_persona`.
- Snapshot locale di riferimento: build **2026-12-16** (`out/` non
  versionato). `support_cache: true` abilita la cache locale dei supporti.

## Struttura

10 mart pubblici nel compose (+ 2 staging `internal: true`):

| Mart | Righe | Colonne | Chiave |
|---|---:|---:|---|
| `mart_legal_nodes` | 931.348 | 29 | `id` |
| `mart_legal_edges` | 1.535.621 | 27 | `source_id, relation, target_id` |
| `mart_legal_edges_in` | 1.535.621 | 27 | `source_id, relation, target_id` |
| `mart_legal_entity_alias` | 3.656 | 5 | `alias_id` |
| `mart_legal_relation_type` | 24 | 14 | `relation` |
| `mart_legal_coverage` | 24 | 19 | `relation` |
| `mart_legal_node_metrics` | 931.348 | 24 | `id` |
| `mart_legal_search_keys` | 931.348 | 10 | `id` |
| `mart_legal_node_rel` | 925.955 | 6 | `id, relation` |
| `mart_legal_emend_leg` | 1.817 | 4 | `target_id, legislatura` |

- `stg_riferimenti` (una lettura di `mart_lg_relazioni`) e `stg_emendamenti`
  restano in `out/` ma sono esclusi dai contratti pubblici/registry.
- `mart_legal_freshness` è prodotta da `python -m legal_graph.freshness`
  (target `make freshness`), non dal compose SQL, e non è nel registry.

## Grano e chiave

- `mart_legal_nodes`: un nodo per `id` (URN o namespace canonico);
  `mart_legal_node_metrics` e `mart_legal_search_keys` hanno lo stesso grano.
- `mart_legal_edges`: una riga per terna `(source_id, relation, target_id)`;
  `weight` e le tre colonne della chiave sono non nulle.
- `mart_legal_edges_in`: stesse righe e colonne di `mart_legal_edges`,
  ordinate per `target_id` (stessa PK, layout fisico per query in entrata).
- `mart_legal_node_rel`: conteggi e pesi in/out per `(id, relation)`.
- `mart_legal_emend_leg`: un aggregato per `(target_id, legislatura)` sugli
  archi `relation='emendamento'`, con `n_emend` e `sample_emend_id`.

## Qualità

- PK verificate nello snapshot: 0 duplicati e 0 null sulle chiavi di
  `mart_legal_edges`, `edges_in`, `node_rel` e `emend_leg`.
- Null principali in `mart_legal_nodes`: `title` 1, `data` 33.513,
  `numero` 65.467, `source_filename` 9.723, `stato` 831.557, `celex` 928.225;
  `snapshot_id` è NULL su tutte le 931.348 righe.
- Null principali in `mart_legal_edges`: `evidence` 779, `source_year`
  512.156, `target_year` 1.241.657, `esito` 1.534.685, `esito_gu` 1.535.512;
  `snapshot_id` NULL su tutte le righe. `edges_in` ha gli stessi null.
- `mart_legal_coverage`: `upstream`/`upstream_rows`/`natural_pairs`/`edge_pct`
  sono NULL su 19 relazioni su 24 (solo 5 hanno un funnel valorizzato);
  `lost_*` sono NULL su 23 su 24.
- `mart_legal_entity_alias`: `valid_from`/`valid_to` NULL su tutte le righe.
- `mart_legal_node_rel` e `mart_legal_emend_leg`: nessun valore NULL.

## Cautele

- **Non sommare `edges` e `edges_in`**: sono la stessa tabella in due ordini
  fisici (test di integrità dedicato); `edges_in` serve solo alle query in
  entrata.
- I documenti mancanti/`esito_gu` valorizzati solo sugli archi di conversione:
  le relazioni hanno semantica e copertura in `mart_legal_relation_type` e
  `docs/COVERAGE.md`.
- `mart_legal_texts` e `mart_legal_massime` vivono nel dataset fratello
  `legal_texts`; l'indice BM25 vive in `legal_index`.
- I dati vengono dai mart dei produttori: eventuali mancanze di copertura
  vanno lette come tali, non corrette in silenzio qui.
