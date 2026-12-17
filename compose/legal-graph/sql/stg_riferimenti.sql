-- stg_riferimenti.sql — staging interno: una lettura di `mart_lg_relazioni`
--
-- Perché esiste: lo stesso parquet (16 MB) è letto più volte in un run —
-- in `mart_legal_nodes` (`cited`), in `mart_legal_edges` (riferimenti,
-- citazioni Costituzione, abroga, AKN tipizzate, delega, clausola di
-- lettura) e in `mart_legal_coverage`. Materializzato una volta qui, le
-- altre tabelle lo leggono dalla stessa sessione DuckDB (ordine in
-- dataset.yml).
--
-- `internal: true` in dataset.yml: il parquet resta in out/ (utile a debug e
-- ai run parziali) ma non è un contratto pubblico e non va nel registry.
--
-- `da_regex` è derivato una volta dalla provenienza canonica del mart
-- (`origine='regex'`): la guardia temporale delle citation deboli resta la
-- stessa di prima.

SELECT
    *,
    (origine = 'regex') AS da_regex
FROM read_parquet('{support.riferimenti_urn.path}')
