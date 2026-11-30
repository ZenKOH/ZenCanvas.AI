# ZenCanvas.AI v0.3 — Persistent Knowledge Graph, Evidence Provenance & Transactional Storage

Experimental local-first workspace. Open the existing v0.2 interface at index.html and v0.3 at v3.html. Both remain available. v0.3 migrates once from the unchanged v2 or v1 localStorage data into a separate IndexedDB database. They do not synchronize. Export legacy data first; use the same origin and browser profile. No sensitive data, authentication, encryption, concurrent collaborative editing or independent evidence verification.

## Run
```sh
git clone -b feat/v0.3-transactional-knowledge https://github.com/ZenKOH/ZenCanvas.AI.git
cd ZenCanvas.AI
python3 -m http.server 8000 --bind 127.0.0.1
```
Open http://127.0.0.1:8000/v3.html. No runtime dependencies. See docs/AUDIT-v0.2.md for inherited findings.

## ZC scope and acceptance boundaries
| ID | Implemented candidate | Limit |
|---|---|---|
| ZC-01 | IndexedDB single-record readwrite transaction + generation CAS | Not distributed sync; entire workspace per commit |
| ZC-02 | Persistent line-block IDs, explicit structured edit/reorder | Raw Markdown reconciliation heuristic, ambiguous duplicate lines |
| ZC-03 | Directed typed relationships with endpoint validation | Separate from legacy links and canvas edges |
| ZC-04 | Clickable SVG graph and relationship list | Diagram first 60 records, list full; no force layout |
| ZC-05 | Source, observation date, provenance note; source changes invalidate | Manually recorded, no authenticated source acquisition |
| ZC-06 | Prior document text/title on changes/deletion; restore | Bounded 200 revisions / 2M serialized characters, oldest pruned; not immutable |
| ZC-07 | SHA-256 backup envelope, schema validation, legacy import | Integrity not authenticity; unsigned legacy allowed; no overwrite of corrupt DB |
| ZC-08 | Multi-file Markdown import, including Notion exported Markdown | No ZIP, CSV, assets, links rewrite or live Notion API |
| ZC-09 | Token index and deterministic overlap ranking | Rebuilt per query, no semantic retrieval |
| ZC-10 | Model-independent pure retrieval function G.retrieve(raw,query,limit) | Read-only module contract, no external agent integration or auth |
| ZC-11 | Concurrent CAS, injected rollback, invalid DB preservation, stale tab test | No power-loss or cross-device tests |
| ZC-12 | Deterministic synthetic 100/500/2000-record model benchmark | No browser rendering latency, memory or disk I/O benchmark |

Legacy workspace undo/redo and named checkpoints cover legacy state, not new typed relationships/provenance. v3 uses session undo and persistent bounded document history; deleted records' revisions remain until retention pruning, but no deleted-record recovery UI. Recovery from a corrupt database is intentionally blocked: preserve the database, export available data, and use a fresh browser profile to import a verified backup. Writes are asynchronous; wait for Saved locally before closing. Stale writers are paused rather than silently rebased. Unsaved drafts are exportable when valid. SHA-256 detects alteration but an attacker can recompute it.

## Tests
```sh
npm run check
npm run benchmark
python3 -m pip install playwright==1.51.0
python3 -m playwright install chromium
# server running:
python3 browser_test.py
python3 v3_browser_test.py
```
GitHub Actions executes both model and browser suites plus synthetic benchmark. See exact PR CI logs; do not infer passing status from test existence.

## Release controls
v0.2 manual Safari and real export migration remain unmet; do not merge either release until the respective acceptance gates pass. No outbound license selected; no AFFiNE implementation copied. Repository public, use fictional test data only.
