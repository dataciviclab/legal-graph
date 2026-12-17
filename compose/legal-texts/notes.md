# Note tecniche — legal_texts

## Fonte

- Compose **mart-only** fratello di `legal_graph`: nessun raw/clean proprio.
  Supporti `external` da **costituzione-italiana**:
  - clean `articoli_costituzione` (testo degli articoli);
  - mart `mart_pronunce_testi` (pronunce della Corte: `ecli`, `testo`,
    `dispositivo`);
  - mart `mart_massime_preview` (una riga per massima, anteprima ≤600 char,
    primo parametro/norma).
- Non dipende da nodi o archi di `legal_graph`: si costruisce in parallelo
  (`make run-texts`). Snapshot locale di riferimento: build **2026-12-16**.

## Struttura

| Mart | Righe | Colonne | Chiave |
|---|---:|---:|---|
| `mart_legal_texts` | 22.592 | 6 | `id` |
| `mart_legal_massime` | 46.728 | 16 | `sentenza_id, id_massima` |

- `mart_legal_texts`: 22.453 righe `pronuncia` + 139 righe `articolo`.
- `mart_legal_massime`: scheda massima con testi anteprima e campi del primo
  parametro/norma.

## Grano e chiave

- `mart_legal_texts`: un record per `id` (`costituzione:art:{N}` per gli
  articoli, `sentenza:{anno}-{numero:04d}` per le pronunce); PK unica
  (22.592/22.592).
- `mart_legal_massime`: una riga per `(sentenza_id, id_massima)`; PK unica
  (46.728/46.728). `ecli` è derivato da anno/numero nel produttore.

## Qualità

- `mart_legal_texts` — null: `testo` 10.236, `dispositivo` 140, `ecli` 139.
- `mart_legal_massime` — null: `parametro_codice` 6.395,
  `parametro_descrizione` 6.395, `parametro_comma` 6.395,
  `parametro_articolo` 6.827, `norma_descrizione`/`norma_numero`/`norma_data`/
  `norma_articolo`/`norma_comma` 6.739 ciascuna.

## Cautele

- `mart_legal_massime` contiene solo la **sintesi** della massima
  (`testo_preview` del produttore) e il **primo** parametro/norma come
  rappresentante: per gli archi e l'analisi completa usare i mart esplosi
  `mart_massime_parametri`/`mart_massime_norme` del produttore.
- Il testo integrale delle pronunce è in `mart_legal_texts`: i null su `testo`
  corrispondono a pronunce senza testo nella fonte.
- `mart_legal_texts` ha `row_group_size: 2048` perché il lookup MCP per `id`
  da GCS non scarichi l'intero parquet.
- Il payload testi è separato da `legal_graph` per peso e picco di memoria;
  non pubblicare duplicati di questi mart nel dataset del grafo.
