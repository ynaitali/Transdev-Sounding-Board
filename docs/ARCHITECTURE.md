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

Next: persisted editable organizational knowledge, then a narrow ModelProvider interface with deterministic mock and optional Bedrock implementation.
Keep structured model reasoning separate from deterministic matching. Do not assume Bedrock model availability or credentials.
Simple source metadata/search precedes any vector index. No external integrations required for the PoC.
