# Note tecniche — legal_index

## Fonte

- Compose **mart-only** per l'indice lessicale BM25 del Legal Knowledge Graph.
  Nessun raw/clean proprio; supporti:
  - `graph` (`type: dataset`, locale): `mart_legal_search_keys` del compose
    fratello `compose/legal-graph/` — letto localmente, non dalla copia
    pubblicata;
  - `testi` (`type: external`): clean `italia-corpus/testi` (testo degli atti).
- Va costruito **dopo** `legal_graph` (`make run` esegue `run-graph` poi
  `run-index`). Snapshot locale di riferimento: build **2026-12-16**.

## Struttura

| Mart | Righe | Colonne | Chiave |
|---|---:|---:|---|
| `mart_legal_search_terms` | 8.044.152 | 3 | `id, term` |

Colonne: `id` (URN/identità atto), `term` (stem conservativo), `weight`
(peso BM25 precalcolato).

## Grano e chiave

- Una riga per `(id, term)`; PK unica verificata (8.044.152/8.044.152) e
  0 null in questo snapshot.
- `id` copre i soli tipi navigabili da `legal_search`: sono esclusi
  `EMENDAMENTO`, `SOMMARIO`, `RISOLUZIONE`, `VOTAZIONE`, `DEPUTATO`,
  `SENATORE`, `GIUDICE`, `PNRR`.
- Per ogni URN il corpo è il testo più lungo tra le espressioni disponibili
  (evita di contare due volte `ORIGINALE` + `VIGENZA`).
- Peso BM25 con `k1=1.2`, `b=0.75`, titolo pesato 2x; lo stem conservativo è
  lo stesso usato da `legal_graph.mcp.textfold`.

## Qualità

- 0 null su tutte le colonne nello snapshot.
- Link markdown e URL vengono rimossi prima del conteggio.
- Le stopword sono indicizzate (non filtrate in build): il consumer le rimuove
  dalla query. La lista canonica resta nel codice.
- Il conteggio dipende dallo snapshot dei testi e dei search_keys al momento
  del build; non usare conteggi di build precedenti come invariante.

## Cautele

- Gli atti senza testo nel corpus `italia-corpus` sono cercabili per titolo,
  non per contenuto; l'indice non copre giurisprudenza ordinaria né atti fuori
  corpus.
- `ORDER BY term` e `row_group_size: 8192` sono contratti di performance per
  il filtro `term IN (...)`: non rimuoverli senza misurare.
- Il build è il picco di memoria del compose (~3,2 GB, misurato in
  `COMPOSE.md`): in locale/CI usare `INDEX_MEMORY=3GB` e `INDEX_THREADS=3`;
  su macchine piccole usare `make run-local` (indice scaricato dal publish).
- `legal_index` è separato da `legal_graph` proprio per isolare questo budget
  di memoria e ricostruire l'indice solo quando cambia il corpus.
