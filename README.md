# ZenCanvas.AI v0.6 — Evidential Intelligence & Controlled Agent Execution

Experimental, synthetic data only. Run `python3 serve_local.py --port 8000`, open http://127.0.0.1:8000/v6.html. Allowlisted loopback server, no directory listing. Existing v0.2–v0.5 entry points and databases remain separate. Import a disposable backup into a fresh profile. Retain originals, passphrases and independent ledger anchors. No production or clinical use.

## Workstreams
| ID | Candidate | Remaining limitation |
|---|---|---|
| ZC-37 | Encrypted document/title/body, stable line-block editor, visual cards with coordinate positioning and typed edges | Not full AFFiNE rich editing, drag/zoom or collaboration |
| ZC-38 | Encrypted full-state checkpoints and hash-linked state ledger | 30 revisions and 200 ledger entries, whole-state cost; no external immutable log |
| ZC-39 | Encrypted persistent P-256 key, explicit trust and permanent fingerprint revocation within ledger | No verified human identity, hardware key, signer rotation or cross-device trust |
| ZC-40 | Independent exported sequence/hash anchor verifies ancestry, rejects older ciphertext | Optional in browser; anchor must be stored independently and refreshed; complete vault+anchor rollback not detectable |
| ZC-41 | Frozen synthetic corpus, separate calibration and held-out queries, overlap/BM25/dense/RRF | Shared documents, hand-authored, not a representative external dataset |
| ZC-42 | Threshold and margin calibrated on separate queries for <=20% empirical selective risk | No distribution-free guarantee, no automatic safety/quality claim |
| ZC-43 | Candidate retrieval with typed contradiction expansion | Only known edges; unknown contradictions not detected |
| ZC-44 | Exact source spans, content hashes, explicit human claim review | No entailment, evidence truth or automatic sufficiency proof |
| ZC-45 | Fresh encrypted-file retrieval on each scoped MCP request with independent anchor | Not live browser IndexedDB; initial v5 grant contains plaintext selected records; process needs vault passphrase |
| ZC-46 | Transactional one-shot local review receipt, digest/scope/expiry/revocation checks | No external action, no atomic coupling to actual vault; caller-supplied current records are a trusted boundary |
| ZC-47 | Local interoperable snapshot and receipt sandbox APIs | No live ZenOS/Zenesis integration or external MCP client conformance |
| ZC-48 | Adversarial model/Python/Chromium tests and reproducible neural benchmarks | Manual Safari, real workspace migration, independent security and operational validation remain open |

## Evidence and authority
`evidence_v6.retrieve` returns ranked candidates, exact matching passage spans and known contradiction edges. A retrieval score is not evidence sufficiency. `review` requires explicit human confirmation and valid current source spans; refuses a retrieval abstention or any known contradiction. This is a conservative review workflow, not a proof. `authority_v6` issues and consumes a one-shot approval for a LOCAL receipt only; no external execution tools. Never expose issue/revoke as agent tools. Review objects and current rows must originate from the trusted human-controlled workflow; the Python API is not a security boundary against arbitrary local code.

`live_reader.py` uses the prior session grant and reads the current encrypted v6 export per request, checking an independently retained anchor. Browser edits must be exported explicitly to update that file. It cannot access browser IndexedDB. Set the session token and vault passphrase in the local process environment, not Git; keep exports and grant DB private. Environment secrets, memory, OS and filesystem attackers remain outside the prototype threat model. Revocation denies later transactions, not prior disclosures or in-flight transport. No network listener.

## Benchmarks and reproduction
Install optional dependencies using requirements-semantic.txt. Download pinned public MiniLM model: `python semantic_retrieval.py --setup --model-dir .zen-model`. Offline inference:
```sh
python benchmark_semantic.py --model-dir .zen-model --output semantic-results.json
python benchmark_evidential.py --model-dir .zen-model --output evidential-results.json
npm run check
python v4_python_test.py
python v5_python_test.py
python v6_python_test.py
```
With Playwright Chromium installed, run browser_test.py and v3_browser_test.py through v6_browser_test.py against the allowlisted server. CI saves complete rankings and selective decisions, including negative cases. Calibration uses fixed grid and empirical risk target; heldout is not used for threshold selection. Prior benchmarks preserved unchanged. See docs/AUDIT-v0.5.md and earlier audit records. All historical manual release gates remain unmet. No external repository changes. Public source, no outbound licence selected.
