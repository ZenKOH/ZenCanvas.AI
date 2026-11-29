# ZenCanvas.AI

**Write. Think. Connect. Verify. Execute.**

An independent, local-first knowledge workspace inspired by [AFFiNE](https://github.com/toeverything/AFFiNE). Version 0.1.0 is an experimental single-user browser application, not a fork or a drop-in replacement. No AFFiNE source code or assets were copied.

## Run locally

Clone the repository or download its ZIP from GitHub. From the project folder:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open http://127.0.0.1:8000 in your browser. No API key, npm installation, database or paid account is needed. Keep the same browser profile, host and port to access the same local workspace. Stop the server with Ctrl+C.

## What works in the initial implementation

- Plain-text/Markdown-source documents, title and source fields, editable records and local autosave.
- A spatial canvas with draggable cards, keyboard movement, persistent positions and visual connections.
- Task board with To do, In progress and Done status transitions.
- Evidence and decision registers with manually assigned statuses and basic input checks.
- Workspace search, directed record links and backlinks.
- JSON export and validated replacement import. Deleting an item clears its references and canvas nodes.
- Fictional initial records only; no real business or scientific data.

## Data and security limitations

The app stores workspace records in browser localStorage, not in GitHub. This is not an encrypted vault, authentication service, audit-grade record system, or verified evidence engine. Clearing browser data or changing origin/profile may make stored records unavailable. Browser quota limits apply; export backups regularly and store them securely. The import replaces rather than merges the workspace. The application pauses writes on external tab changes; it is not a concurrent editing system. Manually assigned verification or approval labels do not constitute independently verified evidence or enforceable authorisation. Do not use this prototype for regulated, sensitive or irreplaceable records.

The app makes no intentional external API requests and has no third-party runtime dependencies. A public GitHub repository is not an appropriate place for private workspace exports or secrets. The Git repository itself is public.

## Development

Node.js 18+ (development checks only):

```sh
npm run check
```

This checks JavaScript syntax and runs the model unit test suite. Browser interaction tests and security review are still required. Nine model assertions were executed during initial development; the full repository test command has not yet been executed in a cloned checkout.

| File | Purpose |
| --- | --- |
| index.html | Application shell |
| styles.css | Responsive interface |
| core.js | Versioned workspace data model, validation and relationships |
| app.js | UI, editing, canvas, persistence, import/export |
| test.js | Model regression tests |
| package.json | Development scripts |

## Roadmap (not implemented)

- v0.2: rich block editing, Markdown rendering, canvas zoom/pan, undo/redo and browser integration tests.
- v0.3: IndexedDB persistence, revision history, evidence provenance, robust backup and recovery.
- v0.4: optional self-hosted API, authenticated collaboration and permissions.
- v0.5: opt-in AI assistance and scoped agent interfaces; no autonomous execution without explicit authority.
- Future: integrations with ZenOS, ZenForge.AI and Zenesis Continuity, subject to separately defined contracts.

## Licensing

Original implementation. No outbound open-source licence has been selected yet; public visibility does not by itself grant redistribution rights. AFFiNE is a separate project with mixed licensing. This project uses its product concept as inspiration, not its protected implementation.
