# Architecture

`Scenario + Organization → engine.analyze → AnalysisRun → SQLite + JSON/Markdown → ReviewDecision`

- `models.py`: strict Pydantic schemas reject unknown fields, broken references and duplicate entity IDs.
  Organization contains departments, personas, responsibilities, assets, processes, dependencies and source metadata.
  Potential impact is represented by a finding's category and consequence; scenarios and run snapshots are explicit.
- `engine.py`: intersects scenario tags/assets/processes with responsibility scopes, then follows directed responsibility handoffs transitively.
  Cycle protection guarantees termination. Every selected role includes an explanation. Ownerless affected responsibilities and unmatched tags remain visible.
- `reports.py`: renders hypotheses, user assumptions, operational dependencies, coverage gaps and review history.
- `store.py`: SQLite immutable run snapshots and append-only decisions with database timestamps and sequence order.
- `cli.py`: scenario creation, analysis, review and export. No external tools, network calls or interpretation of instructions in input text.

A SHA-256 identifier covers complete scenario/organization snapshots and the rule version; repeated identical inputs yield identical reports before reviews.
Role/source snapshots record provenance, but illustrative source metadata is **not evidence supporting consequences**.
Rule IDs are responsibility IDs; dependency IDs and selection reasons explain traversal. No model is involved.
Findings are currently hypothesis-only. Future verified findings need supporting claims and explicit human evidence assessment, not merely acceptance.

SQLite is local, unencrypted, and has no user authentication; reviewer names are self-reported.
Human edits to database files are outside the application's audit guarantee. No network service is deployed.
Rule version must change whenever generation semantics change. Existing run snapshots stay reproducible and reviewable.

## Versioned knowledge and local interface

`registry.py` stores append-only organization revisions in the same SQLite database as runs.
Each revision records the complete validated graph, author, reason and database timestamp.
The registry is seeded once, not reloaded from fixtures on each visit. Edits validate every graph reference.
`BEGIN IMMEDIATE` plus expected revision comparison atomically rejects stale writes. No-op saves create no extra revision.
Removed stakeholders can expose ownerless responsibilities; these are visible administrative questions, not silently repaired.
Shared ownership is a prompt to clarify handoffs, not an automatically inferred conflict.
Historical run payloads remain unchanged. New optional persona remit/priorities/constraints fields default to empty when loading older snapshots.

`app.py` launches `ui.py`: native Streamlit forms, consultation cards, directed handoff diagrams, knowledge history,
comparison previews, human review and downloads. Graph labels are JSON-quoted strings; imported text is never evaluated as code or HTML.
Comparison previews rerun the same saved idea against a selected revision, without saving/replacing its original analysis.
They show selection and tag-gap changes, not an accuracy score. The CLI can opt into saved knowledge with `--registry`.
The core remains installable without UI dependencies; AppTest verifies real form and session behavior without a browser.

UI settings bind localhost and disable usage telemetry. `.streamlit/secrets.toml`, databases and generated reports are ignored.
`TRANSDEV_DB` can select a different local database for testing or isolated workspaces. No authorization layer or encrypted storage is claimed.
Reviewer/editor names are audit annotations, not authenticated identities. The organization and user edits remain unverified illustrative inputs.

Next: a narrow ModelProvider interface with deterministic mock and optional Bedrock implementation.
Keep structured model reasoning separate from deterministic matching. Do not assume Bedrock model availability or credentials.
Simple source metadata/search precedes any vector index. No external integrations required for the PoC.
