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

The ModelProvider interface, scripted mock and local implementation are now available as described below; Bedrock remains planned.
Keep structured model reasoning separate from deterministic matching. Do not assume Bedrock model availability or credentials.
Simple source metadata/search precedes any vector index. No external integrations required for the PoC.

## Reviewed scope and model boundary (milestone 3)

`InnovationIdea → ScopeDraft → human ScopeReview → deterministic analysis + optional structured hypotheses → saved AnalysisRun`

`providers.py` defines a narrow ModelProvider protocol, a scripted MockProvider for tests, and a local-only OllamaProvider.
The adapter uses the published JSON API with schema-constrained output. No tools, external URLs, redirects, cloud model routing,
implicit downloads, autonomous retries or provider fallbacks are enabled. Timeout and response size are bounded.
Every completed generation records its system instructions, untrusted context, schema, output, model digest, settings, tokens and runtime.
There is no priced cost estimate for local compute. The provider interface can later be implemented with a normal Bedrock SDK.

`reasoning.py` keeps deterministic extraction separate from inference. Literal registry-term matches may be attributed to exact input quotes.
Model-inferred scope is labeled hypothesis, with registry-valued decoder schemas and independent reference validation.
Unknown concerns must become explicit knowledge gaps. A reviewer can remove or add scope; inputs and original proposals are retained.
Drafts pin the complete organization; a later registry update does not silently change an approved scope.
Review validates scenario identity and relationship references before generation. Rule safety findings cannot be removed by model output.

Generated findings link an active responsibility or identify missing knowledge; owner IDs are derived by the application.
Context references identify organizational inputs, not evidence that a consequence is true. Evidence fields, verification states,
confidence values and invented IDs are not accepted from the model. Schema validity cannot establish semantic truth or relevance.
The model can still produce generic, redundant or unsupported prose. Those limitations remain visible for review.

`store.py` adds scope_drafts, scope_reviews and generations tables without altering prior snapshots/reviews.
`guided_ui.py` implements explicit proposal/review actions; original manual scope and no-model operation remain available.
CLI commands `scope` and `analyze-scope` use the same service. Generation data and exports remain in ignored local storage.

`evaluation.py` compares generic/persona/structured methods with fixed scenario/model/settings; no answer key is imported.
It preserves failures and partial results, leaving human quality ratings unset. Richer context and rule output in the structured arm
are disclosed, so a future comparison is not misrepresented as isolating prompt wording alone.

## Human quality assessment

`comparison.json → immutable ReviewPacket + CaseRubric snapshots → Candidate (identity omitted) → Assessment → counts/history/export`

`assessment.py` validates criteria, coverage references, finding judgments and complete/draft states, with separate
SQLite packet/assessment/unblinding tables. The assessment desk never contributes criteria to provider requests.
`assessment_ui.py` provides checklist editing, packet preparation, concealed-label scoring, draft resumption,
critical unresolved issues, disagreement and audit exports. It uses native form controls; no model judge is called.

Reports expose count-based reviewer judgments only for complete assessments. Failed generation is tracked separately.
Exact repeated consequence wording is an automatic diagnostic, never an inferred semantic grade.
The latest review per reviewer/output is used for summaries; prior versions remain inspectable.
Identity reveal and assessment saving are serialized by SQLite so callers cannot falsely mark a post-reveal review as blinded.
Public candidate/export models omit source identity metadata until explicit reveal. This is not an access-control boundary:
the local administrator and preparation interface can access source files. Independence declarations remain unverified.

The evaluation CLI now records model/context/output/time limits and can bound CPU-memory experiments explicitly.
Changing those experiment flags does not change the workbench's default model or silently modify source comparisons.

## Local evidence boundary

`evidence.py` stores immutable source versions, normalized text, organization snapshots,
responsibility/asset/process links and exact-offset passages. SQLite FTS5 retrieves only
current source versions in the requested organization. Search terms are tokenized and
parameterized as literal terms, with optional organizational filters. Retrieval is not support.

Append-only `EvidenceReview` records a specific claim, exact quotation, relation, rationale,
reviewer and timestamp against a saved finding. Review exports pin old source versions and
line citations. Latest judgments are grouped by finding/passage/reviewer/claim; disagreements
between reviewers remain. Withdrawals are explicit events. Neither these judgments nor finding
acceptance changes the original hypothesis status. No semantic entailment check is implemented.
Imported references are never fetched, and source text never enters a model or tool call in
this slice. Importers must choose provenance; unknown publication dates remain unknown.
`evidence_ui.py` uses native controls and literal text rendering. No runtime dependency added.

`evidence_evaluation.py` is an assessment-only offline exporter. A read-only SQLite connection backs
up the database to a temporary local snapshot before reading the run, current organization corpus,
search probes and pinned evidence history. It exports a content digest and blank manual worksheet
with exclusive file creation. It does not write evaluation tables, call providers, import criteria
into generation, compute grades or change evidence status. See `QUALITY_ASSESSMENT.md` for the protocol.

`public_benchmark.py` prepares one explicit public development case offline. The scenario and
unchanged illustrative organization go into the rule engine first; sources and the provisional
rubric are read only afterwards. The utility produces a separate database and the existing evidence
and assessment packet formats, with judgments unset. Local PDF extraction is a developer preparation
step with a stable byte copy and fixed subprocess arguments, not automatic document execution or
product PDF-import support. Public reference roles and paraphrase limitations are recorded separately.

## Handoff finding scope — rules-0.2.0

A directly matched responsibility retains its configured consequence/question. For a non-safety
responsibility selected only through a dependency, the engine describes the consultation need and
asks about the active handoff explanation(s), rather than copying every operational topic from that
responsibility. All active inbound handoff explanations are retained, including converging paths;
transitive selection, cycle protection and owner gaps remain. Precautionary safety findings keep
their configured consequence/question even when selected indirectly. All findings remain hypotheses.

This changes finding wording, not the applicability of stored dependency links. The application
still cannot determine whether a configured link fits a particular operational case. Review that
question explicitly; a graph relationship is not evidence of a real project dependency. Version
`rules-0.2.0` gives new analyses distinct IDs while saved earlier runs/reviews stay unchanged.

The public-case utility also accepts explicit `CandidateRegistryProposal` data. Strict Pydantic
schemas admit only provisional developer assumptions with known source IDs and reject owner fields
or approved-status claims. A candidate copy appends responsibilities and user-assumption provenance;
it cannot replace existing responsibilities or assign owners. Both variants use the same scenario
and engine, with the checklist excluded from generation. Candidate artifacts include source-version
traceability, missing-owner diagnostics and an unscored two-output assessment packet. No adoption
workflow or live registry mutation is implemented by this experiment.

## Isolated fictional demo

`demo.py` prepares an invented scenario and two explicitly illustrative planning notes, reusing the
public-inspired provisional responsibilities as background inputs. Four validated placeholder
positions are added only to a new demo organization/database, whose registry is initialized before
the existing UI opens it. Setup rejects existing output directories and invalid/unlabeled mappings.
The original registry and public-case snapshots are not touched. No engine, model or UI semantics
change; imports remain data and no provider or external reference is invoked.

Demo names/remits/constraints identify placeholders as unconfirmed. Although placeholder assignment
satisfies graph ownership references, `demo-setup.json` explicitly retains actual owners as null and
ownership confirmation as false. Scenario assumptions and report labels preserve fictional status.
Evidence sources use illustrative provenance; review worksheets are blank and no ratings, acceptance
or evidence judgments are seeded. See `docs/DEMO.md` for the local startup and presentation flow.

## Traceable dependency routes (rules-0.3.0)

Indirect selections now include one shortest registry route per direct trigger and destination,
with responsibility names, trigger and handoff IDs. Breadth-first traversal is cycle-safe and
uses handoff IDs to break route ties deterministically. All immediate inbound explanations remain
visible, including alternate routes. Supplied relationships require applicability review; a route
is not causal evidence. Handoff-only non-safety findings request interface-specific information
and evidence or remaining unknowns. Direct matches and safety hypotheses retain their questions.

## Opt-in compact generation experiment

`compact_reasoning.py` builds bounded per-handoff/responsibility requests from an already reviewed
scope. It retains all rules, validates unit-specific references and rejects the entire candidate
if any unit fails. `reasoning_experiment.py` freezes development inputs and compares this workflow
with the existing baseline, keeping separate audits/errors and leaving grades unset. The normal UI
and model defaults are unchanged. See [COMPACT_REASONING.md](COMPACT_REASONING.md) for limits,
reproducibility and the distinction between structured validity and analytical usefulness.

## Curated source-context passenger demonstration

`passenger_demo.py` validates a separate catalog of short public-source excerpts, curated needs,
conditional rules and explicit design states. It produces hypothesis-only perspective feedback
plus the unchanged operational analysis. The source hash pins an excerpt, not a full document
or semantic support. There is no model, automatic retrieval, imported instruction execution or
runtime URL fetch. `passenger_demo_ui.py` presents the bounded comparison and optional unknown inputs.
A separate append-only `passenger_demo_reviews` table freezes the entire catalog, design and
operational run; it is not an EvidenceStore human judgment or quality assessment. See PASSENGER_DEMO.md.

## Consultation guidance (engagement-0.1.0)

`engagement.py` derives whom to involve first and how from a saved run, without changing the
snapshot, its identifier or the rules version. Roles owning a safety hypothesis are **Involve before
any pilot**, including when reached through a handoff. Roles whose responsibility matches the reviewed
scope directly are **Invite to help shape the idea**. Roles reached only through configured handoffs are
**Confirm the handoff first**. Responsibilities without an owner are listed as gaps to resolve.
The levels follow configured categories and selection routes; they do not predict attitude, support
or approval, and they are not scores. Reports, complete JSON exports and the **Feedback by
perspective** tab show the guidance with its version. Older snapshots receive the same derivation.

## Local JSON API (local-api-0.1.0)

`api.py` exposes the existing engine and store over HTTP with the standard library only: health and
versions, the current registry revision, saved analyses and creation of a new analysis from a validated
scenario. Responses reuse `reports.record`, so API, UI download and CLI export share one record shape.
`/openapi.json` derives the scenario schema from the enforced Pydantic model. The server refuses
non-loopback binding, checks the Host header against DNS rebinding, requires JSON, limits bodies to
64 KB and rejects unknown fields and references. An empty registry is seeded once at startup; an edited
registry is never reseeded. Request content is data only: no URL fetch, tool call or model call follows
from it. There is no authentication, so this is a local integration point that demonstrates the
interface shape, not a deployed or shared service. A future AWS deployment would add authentication,
transport security and agreed hosting around the same domain functions.
