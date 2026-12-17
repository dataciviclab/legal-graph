# Changelog — Legal Graph

Storia delle modifiche del grafo. I numeri sono quelli del build indicato.

## 2026-12-17

- **`revisioni_costituzionali` dal mart IC**: il support passa da clean di
  `costituzione-italiana` a `italia-corpus/revisioni_costituzionali`
  `mart_revisioni_costituzionali` (stesse 7 colonne, grana legge). Risolve la
  collisione di slug di `agent-context-builder#118`; supporti 25 = 20 mart +
  5 clean.

## 2026-12-16

- **Cutover ai mart consumer dei produttori** — `legal-graph` e `legal-texts`
  leggono i contratti mart di italia-corpus, senato-akn, open-politica,
  costituzione-italiana e gu-monitor; rimossi i clean pesanti (normativa,
  riferimenti, akn_relations, senato_corpus/dibattito/emendamenti, pronunce e
  massime clean). Supporti: 25 esterni (19 mart + 6 clean) + 3 in legal-texts.
- **Dati del build locale**: 931.348 nodi, 1.535.621 archi, 22.592 testi +
  46.728 massime, 8.044.152 termini d'indice. Coperture: `riferimento`
  185.413 (93,1%), `abroga` 67.856 (97,8%), `emendamento` 497.184 (88,1%),
  `diventa_legge` 4.193 (95,3%).
- **Semantica a monte**: `in_nota` escluso da `riferimento`/`abroga`/
  `cita_costituzione`; `aggiornamento` separato dalle citation; `esito_gu_data`
  aggiunto su `converte_decreto_legge` (109 archi con data Gazzetta).
- **GU storico**: `gu_normativi` legge 2024-2026 (non solo 2026): nodi GU
  presenti in tutte le annualità, rimossi i fallback `dl:2025-*` duplicati.
- **`cited` include i target di `diventa_legge`** (`mart_atti.urn_normattiva`):
  recuperati i nodi catalogo e gli archi `diventa_legge` che sparivano
  (3.604 → 4.193).
- **Regressione testata**: nuovo `TestCutoverMarts` in
  `tests/test_graph_integrity.py` (GU per anno, fallback DL, target
  diventa_legge); suite locale 427 passed.

## 2026-11-18

- **`attua_delega`: `evidence_locator` su entrambi i rami** — la relazione
  diceva *quale* legge ha delegato, non *quale articolo*; su 2.247 edge il
  campo era `NULL` in tutti. Ora:
  - ramo `title` (472): **471** con locator, **1** `NULL` (nessun articolo nel
    titolo). **242** portano anche il comma. L'articolo è quello **più vicino alla citazione
    della legge bersaglio**, non il primo della stringa: senza l'ancoraggio
    usciva un locator impossibile (`art_55` per la L. 124/2015, che un
    articolo 55 non ce l'ha) quando il titolo cita prima l'articolo di un
    altro atto. Se il titolo nomina più deleghe si tiene la più vicina;
  - ramo `regex` (1.775): il locator è quello della citazione AKN sulla
    **stessa coppia** (`rel_type='citation'`), presente per **1.235** archi
    (69,6%). Il CTE della delega non inventa un locator: se la citazione
    non ha articolo, resta `NULL`. Attenzione: è un **insieme** di citazioni
    — **437** edge (35,4%) ne elencano 2 o più, massimo 25 — non «l'articolo
    che delega».
  Totale: **1.706 edge (75,9%) dichiarano l'articolo**. Nessun cambio di
  semantica: `method`, `assertion_type`, `prov_evidence_kind` e il numero di
  edge restano identici; cambia solo la provenienza.
  Perché non basta il peso: `weight` è il conteggio delle citazioni, non la
  confidenza — una legge delega citata 94 volte non è 94 volte più delegante.
- **`attua_delega`: nuova colonna `conf_evidence`** (additiva, in coda). Dice
  **quanto il quote sostiene la relazione**, non come è stato estratto:
  `strong` = citazione completa + marker (1.336), `medium` = citazione completa
  senza marker (857), `weak` = solo numero/anno (0), `review` = nessuna
  citazione (54). Popolata solo su `attua_delega`, NULL altrove.
  `conf_extraction` **non cambia** e resta il flag di metodo: riscriverlo
  cambierebbe il significato di una colonna già consumata. La differenza è il
  punto: 884 archi con `conf_extraction='weak'` hanno una citazione completa con
  marker, quindi il metodo non era una misura di forza.

## 2026-11-24

- **`attua_delega`: terzo metodo, `preambolo`** — la base della delega è dichiarata nel preambolo
  del D.Lgs («Vista la legge … e, in particolare, l'articolo …»). Il dato arriva da `italia-corpus`
  (`rel_type='delega'`, #174). **Non aggiunge archi**: conferma le coppie esistenti, che passano a
  `assertion_type='extracted'` con `method='preambolo'`. `conf_evidence='strong'` resta solo sulle
  coppie confermate; le altre scendono al massimo a `medium`. Con un mart IC senza `rel_type='delega'`
  il comportamento è invariato (guardia `delega_disponibile`).

## 2026-11-15

- **`granularita` + `n_locator` dell'abroga** — due colonne additive in coda a
  `edges` (solo `abroga`): `granularita` ∈ `parziale` (ha locator) / `totale`
  (AKN senza locator) / `ignota` (regex senza locator), e `n_locator` = quanti
  articoli elenca il locator. Sul build 2026-11-14: **64.544 parziali, 697
  totali, 2.636 ignote**; quota parziale **95,1%** sul totale abroga e
  **98,9%** sui soli AKN.
  Perché due campi: `parziale` descrive la **presenza** di un locator, non la
  copertura. **1.230 archi elencano ≥50 articoli** (massimo 2.209) — cioè
  abrogazioni dell'atto intero enumerate articolo per articolo. Senza
  `n_locator`, `parziale` verrebbe letto come "un articolo modificato",
  l'errore simmetrico a quello del Codice privacy (che risultava abrogato 98
  volte: 5 liste di articoli AKN + 93 regex).
  Contraddizioni con lo stato ufficiale, **con il filtro**:
  `granularita='totale' AND nodes.source='normativa' AND nodes.stato='vigente'`
  → **64 atti / 138 archi** (leggi finanziarie in testa: L. 296/2006 con 9
  abroganti). Senza `source='normativa'` si contano anche i 58k nodi catalogo e
  il numero non è comparabile.

## 2026-11-14 (parte 2)

- **guardia temporale sull'anno dell'espressione** — `edges_riferimenti` (e la
  replica in `mart_legal_coverage`) confrontava `fonte_anno` (emanazione) col
  bersaglio. Il testo letto è però l'espressione **consolidata**: un atto del
  1874 con snapshot 2025 cita legittimamente atti del 2010. Ora usa
  `fonte_anno_espressione` (pubblicata da italia-corpus): recupera **6.379
  coppie** e i **704** nodi catalogo che la stessa guardia impediva di creare.
- **abroga dal solo mart URN** — italia-corpus pubblica i `repeal` AKN come
  `rel_type='abroga'` con `origine='akn'`: la CTE `edges_akn_abroga` (che
  leggeva `akn_relations` e richiedeva entrambi i nodi) è rimossa, e `cited`
  include i bersagli di abrogazione così i nodi catalogo esistono (60.774 su
  64.215 erano già in `atti_index`). Atteso: `abroga` 10.169 → **~68k**.
- **coverage: funnel abroga semplificato** — regex + AKN dalla stessa sorgente
  (mart), deduplicati: `upstream_rows` 70.190 → 69.385, baseline del test
  aggiornata.

## 2026-11-14

- **recompose dopo il cleanup di italia-corpus** — `riferimento` 222.079 → **195.813** edge (−26.266) ma resa **81,8% → 89,8%**: delle 53.179 coppie upstream sparite a monte, solo 26.266 erano edge. `missing_evidence` **19% → 0**: erano le righe senza contesto (`akn:ref`), cioè proprio quelle fantasma. Nodi 859.990 → **858.357**; nodi `catalogo` → **9.207**. `abroga` invariata (14,8% → 14,5%): la resa bassa è **strutturale**, non un artefatto del doppione.
- **perdite di `riferimento` per causa** — sette colonne additive su `coverage` al posto del numero unico `100 − edge_pct`: `lost_temporal` 6.410, `lost_fuori_perimetro` **13.775**, `lost_in_catalogo` 704, `lost_dominio_ue` 527, `lost_in_corpus` **0** (sensore di drift degli alias), `collapsed` 929 (due URN sullo stesso nodo: non è una perdita). Invariante testato: `edges + collapsed + Σ lost = coppie`.
  Lettura: il 62% della perdita è **fuori perimetro**, non un nodo mancante. Solo 1.231 coppie (704 + 527) sono recuperabili creando un nodo.
- **URN→CELEX non più rimappato in LG** — `mart_legal_edges` legge `bersaglio_celex` dal mart URN (risolto a monte su `direttive_ue.urn_varianti`, dove le due grafie collassano). La `unnest(urn_varianti)` duplicata è rimossa: una sola fonte di verità. Effetto: **+68** edge `riferimento`.
- **baseline di test aggiornate** — 4 test erano già rossi con l'SQL di `main` dopo il rebuild (verificato con stash): `abroga` 4.198 → 70.190 (il funnel include i `repeal` AKN dal #3.2), `evidence_kind` (`missing` può essere 0), `impact_level` del DPR 1092 (critical → important), soglia nodi catalogo 10k → 9k.

## 2026-11-13

- **`legal_text`: risoluzione del nodo sulla connessione condivisa** — `resolve_node` apriva una connessione DuckDB per chiamata come `fetch_mart_text` (stessa cache esterna azzerata). Da GCS la sola risoluzione costava **2,07 s**; ora ~0,1 s a cache calda. Effetto su `legal_text` con `LEGAL_GRAPH_SOURCE=gcs`: chiamate ripetute **2,31 s → 0,52 s**; prima chiamata su un id nuovo ~3 s (resta il costo di leggere due row group da GCS: `nodes` e `texts`).
- **`legal_text` da 77 MB a 6 MB** — `mart_legal_texts` era un unico row group (22.567 righe, 80 MB): qualunque lookup per `id` leggeva il file intero. Ora è `ORDER BY id` con `row_group_size: 2048` (12 gruppi): da GCS un `legal_text` legge 6,3 MB invece di 77,4 (misurato con range HTTP), 6,5 s → ~0,5 s. Contenuto invariato (22.567 id, 0 testi diversi). In più `fetch_mart_text` usa la connessione del server invece di una nuova per chiamata (cache esterna riusata: chiamate ripetute 7,3 s → 2,5 s anche prima di questo cambio). Test: `tests/test_build_cost.py`.
- **costo di build — anteprima del testo** — il compose legge `text_preview` (clean `senato-akn` #51) invece di `text_integrale`/`text_intervento` per i titoli dei nodi di processo e per l'evidenza degli archi: colonna 158,0 → **35,0 MB** (emendamenti) e 82,2 → **10,9 MB** (dibattito); lettura 7,66 s → **2,45 s** in A/B sulla stessa sessione fredda. `emend_target` non usa più `e.*`: colonne esplicite, così la lettura è quella dichiarata. Output verificato identico al build precedente: 495.357 edge `emendamento` e 687.714 titoli con **0 differenze** di valore. Test: `tests/test_build_cost.py` (guardia sul testo del SQL — la regressione non lascia segnale nell'output, solo nel tempo — più il contratto "evidenza e titoli ≤100 char").

- **H2 — `source_year` non è la legislatura** — le CTE Camera (`firmatario`, `vota`, `proposta_cost`, `diventa_revisione`) mettevano `legislatura` in `source_year`: **344.316 edge** con anni 1..30. Ora `source_year` è NULL per quelle relazioni procedurali (il Senato lo faceva già); `conf_temporal` passa da `weak` a `unknown` su quegli archi. Edge modificati nel valore, non nel conteggio.
- **C3 — esito della conversione** — nuova colonna additiva **`esito`** su `edges` per `converte_decreto_legge` (933): `convertito` 693, `decaduto` 194, `in_esame` 28, `restituito` 18. I **240/933** edge che non erano conversioni ora sono distinguibili senza leggere l'evidenza. Test: `tests/test_data_quality.py`.

## 2026-11-10

- **P1.1 — ranking "appalti pubblici"** — il peso del titolo nell'indice scende da 3x a 2x: la legge 1909/422 (titolo corto, poche citazioni) non batte più il Codice dei contratti pubblici 36/2023. Eval temi invariata (21/24), "appalti pubblici" → 36/2023 primo.
- **P4 — firmatari Senato e `abroga` onesto** — `senato_firmatari` ha due namespace di identità: oltre a `senatore_id` (11.855 edge) ci sono **20.470 edge `deputato:*`** ricavati da `deputato_url` (25.630 righe prima scartate). Effetto: **−1.409 atti Senato isolati** (22.340 → 20.931). `abroga`: 3.733/3.733 `assertion_type='extracted'` (prima 3.364 `inferred` pur avendo la quote); `method` segue la fonte — **3.364 `regex`** (mart URN IC, quote) e **369 `akn_lifecycle`** (lifecycle AKN, label) — non più uniforme. Il buco dei 7.668 abrogati senza arco resta di fonte (AKN non emette lifecycle).
- **P2 — catene `attua_delega` oneste** — l'evidenza dell'edge non è più il titolo della legge bersaglio ma lo **snippet citante**; `method='title'` (471 edge: 290 dal corpus normativa + 181 da `atti_api`) è `assertion_type='extracted'` con `prov_evidence_kind='locator'`, `method='regex'` (2.221) resta `inferred`. Il metodo arriva dal flag `from_title` dei due CTE, non dal peso (il peso regex è il numero di citazioni e può essere ≥5). La vista `chain` espone `method`/`assertion_type`/`prov_evidence_kind`/`evidence`, mette davanti le deleghe lette dal titolo e chiude con le dedotte da citazione. Nessun edge rimosso: 2.692 → 2.692.
- **P1 — ricerca per tema con indice full-text** — nuovo mart **`mart_legal_search_terms`** (13°): una riga per (atto, stem) con peso BM25 precalcolato (titolo 2x) su `italia-corpus/testi` e sui titoli di tutti gli atti navigabili. `legal_search` per tema legge l'indice invece di fare `LIKE` sul titolo; il ranking somma il punteggio testuale a `2·ln(1+citazioni in ingresso)`, mantenendo tipo e vigenza come primi criteri. Copertura minima: 1 termine per query di una parola, 2 per query più lunghe (le parole generiche non fanno tornare mezzo corpus). Senza l'indice (mart legacy) la search ricade sul titolo.
  **Misurato sull'eval temi 2026-11** (24 casi, 4 known-gap esclusi dal rate): 16/24 → **20/24** (MRR 0,708 → 0,875). Restano scoperti L. 241/1990 (senza testo nel corpus), DPR 380/2001 ("permesso di costruire"), e i temi dove più atti sono ugualmente canonici.

## 2026-11-09

- **M0 — contratto e provenance** — `legal_query` read-only (una istruzione, no scritture/file); colonne `assertion_type`, `method`, `prov_evidence_kind`, 4 confidenze, `review_status`, `snapshot_id` su `nodes`/`edges`; view `act`, `relation_type`, `entity_alias`, `coverage_level` L1-L2. `source_snapshot` sospeso (toolkit `metadata.inputs=[]`): nessun hash/URI inventato.
- **M1 — identità Camera** — −**2.590** nodi duplicati `camera:atto:{leg}_{id}` (stesso numero di `camera:{leg}:{num}` al 100%); 4.028 edge `relatore` riagganciati, 0 dangling; **2.593** alias in `mart_legal_entity_alias` (2.590 Camera + 3 `norma:*`; `dl:*` = 0 finché manca l'URN). I vecchi id risolvono con `matched_by="alias"`.
- **M1 — vocabolario** — `mart_legal_relation_type` (25 relazioni, mappatura canonica 25→15, flag `in_chain`/`in_impact`/`in_chain_view`); `mart_legal_node_metrics` e `view=chain` leggono la tabella. Parità metriche: 0 differenze su 857.879 nodi. Nuova view `conversione` (933 `dl_to_law` + 3.574 `ddl_to_law`).
- **M1 — tool MCP** — `legal_neighbors` (out/in/both, relazione o canonica) e `legal_coverage` (funnel per relazione + livelli L1-L2). Il compose passa a **12 tabelle**.
- **persone da `open-politica/persone`** — identità unica Camera+Senato; −8.445 nodi (deputati del Regno e della Costituente); restano i 100 che il ponte `collega` usa come bersaglio.
- **`proposta_cost` +1.276** — l'iter Costituzionale Camera puntava a `camera:{num}`, chiave senza legislatura: 0 edge Camera su 1.276 atti.
- **624 nodi catalogo fantoccio rimossi** — le citazioni erano lette dal clean senza edge nel mart; ora i citati vengono dal mart URN.
- **nodi Camera +26.701** — la chiave dell'atto Camera ora include la legislatura: `id_ddl` riparte ogni legislatura (l'atto n. 1 esiste in tutte e 7) e i 34.315 atti Camera collassavano su 7.614 nodi; 0 dangling, 316.406 archi `firmatario` coerenti con la legislatura del firmatario.
- **citation fuori corpus recuperate** — le citazioni ad atti senza testo hanno un nodo `source='catalogo'` dal catalogo Normattiva: **10.852 nodi** (10.629 con almeno un edge; 223 orfani, 2,1%). **10.724** bersagli agganciati (10.594 catalogo + 130 `atti_api`). La Costituzione come atto intero ha il nodo `costituzione:atto` (**4.966** citazioni); L. 241/1990 passa da 0 a **1.156** citazioni in ingresso.
- **canonicalizzazione URN nel build** (#121) — gli URN con chiave concatenata vengono risolti sul clean pubblicato prima di creare i nodi: target concatenati 5.879 → **1.771**, nodi catalogo orfani 763 → **223**. Restano fuori 5.144 direttive UE (issue #124).
- **emendamenti collegati all'atto +54%** — il target è il nodo atto, non solo `senato_ddl`: 103.829 orfani → 22.377, +238.363 archi.
- **`legal_search` ordina per vigenza prima dell'impatto** — la norma in vigore batte l'abrogata più citata.
- **`invoca_parametro` solo su parametri costituzionali** (`parametro_codice=25`) — −13.649 edge che mappavano statuti regionali/codici/CEDU sulla Costituzione.
- **0 target dangling**, un solo nodo per atto Senato (i 2.990 documenti AKN senza omologo open-politica diventano il nodo canonico).

## 2026-10

- evidence sugli edge `riferimento`, +3.666 `impugna` collegati a URN reali, +396 bridge senatore↔deputato, +35.911 `riferimento` dagli AKN, −1.013 autoanelli, nuovo mart `coverage`.
