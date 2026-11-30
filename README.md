# ZenCanvas.AI v0.4 — Governed Knowledge, Semantic Retrieval & Agent Interoperability

Experimental separate governed vault; open v4.html at http://127.0.0.1:8000/v4.html after running python3 -m http.server 8000 --bind 127.0.0.1. v3.html and index.html remain available. Export a disposable legacy backup first, then import it into the v4 page. v4 stores AES-GCM ciphertext in its own IndexedDB database; it does NOT encrypt or delete legacy plaintext databases. Vault is a read-only inspection and export prototype, not yet an encrypted editing environment. Use fictional data only. No external network calls by the vault; host page has restrictive CSP. Browser memory, OS swap, extensions and plaintext source/export files are not protected. Passphrase loss is unrecoverable. No paid service or third-party runtime dependencies.

## ZC-13–24 implementation boundaries
| ID | Candidate | Outstanding |
|---|---|---|
| ZC-13 | v3 deleted-record recovery and atomic writes; legacy backup import | Complete graph, canvas and provenance restoration; older partial revisions; retention |
| ZC-14 | AES-256-GCM, PBKDF2-SHA256 600000 iterations, random salt/nonce; encrypted vault UI | Editing in encrypted vault, key lifecycle review, independent security audit |
| ZC-15 | ECDSA P-256 evidence statement signing and explicit fingerprint trust check | Identity verification, persistent signing key management, UI |
| ZC-16 | Unresolved typed contradiction register | Adjudication workflow and versioned resolution |
| ZC-17 | Bounded offline ZIP Markdown/CSV import and SHA-256 asset manifest | Attachments not ingested, database semantics, link reconstruction and nested exports |
| ZC-18 | Lexical + small transparent domain synonym/concept expansion | Genuine embedding-based semantic retrieval and relevance evaluation |
| ZC-19 | Injectable local retrieval adapter contract | No actual LLM/provider connection, no arbitrary execution |
| ZC-20 | Python stdlib MCP stdio reader, one read-only tool | Full client conformance testing and live vault connection |
| ZC-21 | Explicit record selection and phrase confirmation; no write tools | Roles, revocation of previously exported copies, independent policy engine |
| ZC-22 | Portable scoped snapshot with typed relationships and provenance | No live ZenOS or Zenesis integration |
| ZC-23 | Adversarial model, archive, authority and real browser tests | Independent third-party security review |
| ZC-24 | 20 timed retrieval trials after 5 warmups at 100/500/2000 records | Browser rendering, storage I/O, memory and representative real data |

## Agent interoperability
Select records in the vault, type EXPORT READ ONLY, and download the plaintext snapshot. Only selected records and edges with both endpoints selected are exported. The snapshot is not encrypted, signed or revocable; keep it private. The MCP reader loads only that file at process startup, no write tools and no network listener. Treat retrieved content as untrusted. Configure a compatible MCP stdio client with command python3 and args [absolute path to mcp_reader.py, --snapshot, absolute path to selected snapshot, --approve-read-only]. Client configuration and actual client integration are not verified. Stop the process and remove the file when access is no longer needed; copies already made cannot be revoked.

## Offline Notion import
python3 notion_import.py exported.zip workspace.json
Produces a v1 workspace and separate asset hash manifest; no archive extraction. Keep original archive. Import workspace.json into vault. Import is not full fidelity; CSV is raw text.

## Tests
npm run check
npm run benchmark
npm run benchmark:v4
python3 v4_python_test.py
python3 -m pip install playwright==1.51.0
python3 -m playwright install chromium
# with loopback server running:
python3 browser_test.py
python3 v3_browser_test.py
python3 v4_browser_test.py

## Release gates
See docs/AUDIT-v0.2.md and docs/AUDIT-v0.3.md. Manual macOS Safari and actual user workspace migration remain unmet. Do not merge v0.3 or v0.4 before prior gates and new acceptance requirements pass. Public repository: never commit private snapshots or keys. Original code; no AFFiNE code incorporated; outbound license not selected.
