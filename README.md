# ZenCanvas.AI v0.5 — Governed Intelligence & Operational Continuity

Experimental, not production or clinical software. Run `python3 serve_local.py --port 8000` from this repo and open http://127.0.0.1:8000/v5.html. Legacy index.html, v3.html and v4.html remain separate. Import only a disposable v1/v2 backup, checksummed v3 backup, encrypted v4 or v5 backup into a fresh v5 profile. The old database and backup are NOT encrypted or erased. No automatic data migration or sync. Explicit Save commits encrypted state, not each keystroke. Do not close until saved. Export ciphertext regularly. Passphrase loss is unrecoverable.

## ZC-25–36 scope
| ID | Candidate | Remaining limit |
|---|---|---|
| ZC-25 | Encrypted title/body/source editor, create/delete | No encrypted canvas or rich block editor |
| ZC-26 | Whole-state encrypted checkpoints, transactional restore | 30 snapshots/20 MB capacity; explicit removal; no power-loss guarantee |
| ZC-27 | Non-extractable AES session key, generation-bound AEAD, authenticated rotation | Old backups retain old key; no OS keychain or anti-rollback anchor |
| ZC-28 | Encrypted persistent attestations and fingerprint trust UI | Signing key session-only; no verified human identity or hardware keys |
| ZC-29 | Versioned contradiction rationale bound to current records | No new relation editor or adjudication role model |
| ZC-30 | Pinned MiniLM ONNX CPU embeddings, chunking and local CLI | External explicit plaintext snapshot; no browser integration |
| ZC-31 | Frozen 20-query synthetic benchmark vs overlap/BM25/RRF | No external held-out corpus or relevance adjudication |
| ZC-32 | Inherited bounded Notion ZIP/CSV/Markdown import with path hardening | No full fidelity attachments, database relations, nested archive import |
| ZC-33 | Stdio MCP session reader and actual subprocess tests | No official external client conformance |
| ZC-34 | SQLite token/TTL/revocation checked transactionally per request | Scoped plaintext snapshot, not live encrypted vault; no recall of prior disclosures |
| ZC-35 | Versioned selected-record portable contract | No live ZenOS/Zenesis integration |
| ZC-36 | Crypto, migration, recovery, stale-tab, authority tests | Manual Safari, real export and independent external audit outstanding |

## Security boundaries
AES-256-GCM with PBKDF2-SHA256 600000 iterations, random salt and nonce, generation bound to ciphertext via AAD. A generation mismatch or ciphertext mutation fails closed. An attacker with same-origin code, filesystem access or ability to replay an entire old database is outside the current threat model. Lock clears UI and drops references, not guaranteed RAM erasure. No confidential real data. Rotation changes current encrypted vault only. Trust revocation is not rolled back by historical restoration. Attestations establish possession of a key, not identity or truth. Full revision snapshots include graph data; history retention refuses rather than silently prunes.

## Genuine offline semantic retrieval
The optional model is sentence-transformers/all-MiniLM-L6-v2, Apache-2.0, pinned revision c9745ed1d9f207416be6d2e6f8de32d1f16199bf. ONNX Runtime (MIT), tokenizers (Apache-2.0) and NumPy (BSD) perform local inference. Setup downloads only tokenizer and ONNX model; inference does not call external providers. Model manifest hashes detect local alteration relative to setup, not independent supply-chain authenticity. No confidential data sent to CI. Browser retrieval remains the v4 concept method.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-semantic.txt
python semantic_retrieval.py --setup --model-dir .zen-model
python semantic_retrieval.py --model-dir .zen-model --snapshot approved.json --query "walking rehabilitation" --approve-read-only
python benchmark_semantic.py --model-dir .zen-model --output semantic-results.json
```
The benchmark stores ALL rankings and negative cases, evaluates 18 answerable and two unanswerable queries separately; no threshold or quality claim. Dense always ranks all documents, including irrelevant ones. RRF is not a truth estimator. No tuning after evaluation.

## Revocable agent session
Explicitly export selected records from the UI. The snapshot is plaintext. Issue a local grant (0600 database), then set the printed token in the MCP process environment as ZENCANVAS_SESSION_TOKEN (do not commit it).
```sh
python session_reader.py issue --db grant.db --snapshot approved.json --ttl 900 --approve-read-only
python session_reader.py serve --db grant.db
python session_reader.py revoke --db grant.db
```
The server exposes only search_approved and rechecks grant state inside a SQLite transaction on every request. Revocation blocks subsequent requests, not already returned copies or filesystem access. The grant database contains plaintext selected records; SQLite journal/free pages may retain them. Remove securely according to local policy. No external network listener, no write tool. Use a private OS account/directory. CLI and MCP processes are not sandboxed.

## Reproduce
npm run check; npm run benchmark; npm run benchmark:v4; python3 v4_python_test.py; python3 v5_python_test.py. With Playwright 1.51.0 Chromium installed and local server running: python3 browser_test.py; python3 v3_browser_test.py; python3 v4_browser_test.py; python3 v5_browser_test.py. See separate semantic CI job and artifact; actual execution status must be inspected.

## Release gate
All prior manual acceptance gates and outstanding ZC-01–24 limitations are retained in docs/AUDIT-v0.2.md, docs/AUDIT-v0.3.md, docs/AUDIT-v0.4.md. Do not merge until gates pass. Original code; no outbound project licence selected. Public repository; never commit private records, credentials, snapshots or model binaries.

## Follow-up audit
Use the allowlist-only local server, not the generic directory server, to avoid exposing backups, model caches, and session databases over HTTP. See docs/AUDIT-v0.5.md. Existing source and exports remain separate from the encrypted vault.
