# Validation — milestone 1, 2026-10-28

## Observations before implementation

The project contained empty read-only scaffold directories (`.git`, `.agents`, `.aws`, `.codex`) and no source files.
Git did not recognize a repository. The named Downloads ZIP was absent; no extracted starter was found.
`python3 -m unittest discover -v` ran **zero tests**, not the four historical starter tests.
The foundation was reconstructed; no claim is made that the original implementation was recovered.
Ubuntu tools: Python 3.12.3, Git 2.43.0, gh 2.45.0.
Sandbox network checks failed; approved network execution confirmed GitHub authentication as `ynaitali`.

## Verification performed

- Clean project virtual environment, pinned Pydantic installation and editable CLI package installation succeeded.
- `python -m unittest discover -v`: **11 passing tests** covering validation, broken references, unknown tags, owner gaps,
  unrelated-role exclusion, dependency chains/cycles, explicit hypotheses, deterministic runs, SQLite/review round trips,
  and scenario-create/analyze/review/export CLI integration. Expected missing-file input returns status 2.
- Installed CLI ran all four scenarios:

| Scenario | Selected roles | Hypotheses | Explicit unmatched tags |
| --- | ---: | ---: | --- |
| Fragrance dispenser | 4 | 4 | none |
| Control-room alerts | 2 | 2 | none |
| Passenger audio | 3 | 3 | none |
| Workshop shift | 1 | 1 | maintenance_roster |

- `python -m pip check`: no broken requirements.
- `python -m pip_audit --disable-pip --no-deps -r requirements.lock`: no known vulnerabilities reported for the complete pinned runtime dependency set.
  Development tooling/build dependencies are outside that runtime audit. Pins are version snapshots, not hash-verified artifacts.
- Local secret-pattern scan and staged whitespace check are run before commit. They do not establish absence of all possible secrets.
- Basic GitHub Actions workflow runs tests and all scenarios. Remote execution must be checked separately from local results.

The failed initial `--no-build-isolation` packaging attempt lacked setuptools; normal isolated installation succeeded.
An initial audit invocation preceded creation of the lock file; the audit was rerun successfully against the completed lock.

## Evaluation boundaries and next benchmark

These tests verify software behavior, not stakeholder-analysis accuracy. Fixture design and tests are developer-authored;
there are no real Transdev results, independent expert labels, measured coverage rates or validated forecasts.
The workshop case intentionally exposes missing maintenance-roster coverage rather than hiding it.
`evaluation_checklists.json` contains versioned **provisional assumptions**, outside the engine input path.
Review and expand these with independent domain input before scoring systems. Never load answer keys during generation.

Compare generic LLM, persona-prompted LLM, structured organizational analysis, and eventually evidence retrieval
using the same scenarios and comparable model settings. Record issue coverage, unsupported/irrelevant findings,
missed roles, dependencies, citation support, unknown handling, repeat stability, elapsed time and approximate cost.
No model baseline, cost benchmark or RAG evaluation was run in this milestone.
Use separate development and held-out cases; reserve historical outcomes for project-level evaluation and prevent leakage.

## Milestone 2 — local workbench and versioned registry

- **24 passing tests**: the original 11, eight registry tests and five Streamlit AppTest workflows.
- Registry tests verify one-time initialization, retained revisions, required audit fields, identity protection,
  stale-session rejection, no-op saves, reference-safe removals, explicit ownership gaps and unchanged historical analyses.
- UI tests create/edit/remove stakeholders, reject missing audit fields, recover after stale writes, reject referenced removals,
  add a responsibility/owner/handoff/department, review a safety hypothesis and inspect saved results and comparison previews.
- The workshop case demonstrates that adding a roster responsibility and owner removes that explicit tag gap in new analysis;
  the original saved result retains the gap. This is correct editing behavior, not measured analytical accuracy.
- All four fixture scenarios still run through the installed CLI (4/2/3/1 selected roles).
- `pip check`: no broken requirements. `pip-audit --disable-pip --no-deps -r requirements-ui.lock`: no known vulnerabilities after upgrading Streamlit/Pillow.
  The initial audit found 39 Pillow advisories; none were suppressed. Pins are not artifact hashes; advisory databases are not exhaustive.
- Streamlit server starts bound to `127.0.0.1:8501`; initial sandbox socket permission error was resolved with approved local execution.
- AppTest exercises state and output, not visual browser rendering, accessibility compliance or usability with Transdev users.
- CI tests both the lean CLI installation and the optional UI installation. Remote results are checked after push.

Evidence retrieval, model-generated reasoning, actual Transdev responsibilities and independent ground truth remain absent.
Persona remit/priorities/constraints are stored context, not a claim that the deterministic rules reason about that context.
No representative user study or competition outcome is claimed.

## Visual refinement — 2026-10-28

- **25 passing automated tests**, including all prior workflows and a regression check that untrusted stakeholder names/questions remain escaped text in consultation HTML.
- Real Chromium checks at 1440px desktop and 390px mobile: local Manrope font loads, official logo is visible on desktop,
  no page JavaScript errors or horizontal document overflow; idea analysis and safety-question access work.
- Inspected consultation results and organization editing in the browser. Narrow layouts stack the brief and guide.
- No engine, evidence or persistence semantics changed; additional scenario generation benchmarks are not implied by this visual work.
- Official brand sources, local-asset provenance and styling decisions are recorded in `DESIGN.md` and `REUSE.md`.

## Milestone 3 — reviewed scope and structured local reasoning

- **51 automated tests pass**, including 18 scope/reasoning checks, four local-adapter checks, two comparison checks and eight UI workflows in addition to prior core/registry coverage.
- Regressions cover invented IDs/quotes/evidence/confidence/owners, untrusted input boundaries, stale idea substitution,
  mandatory review, corrected scope persistence, generated knowledge gaps, retained safety rules, provider failure, local-only endpoints,
  cloud-routing rejection, oversized input and incomplete/tool-call responses. Network behavior is mocked in automated tests; no model is required by CI.
- Existing four scenarios plus spare-parts lockers run through the CLI. Offline scope/create-review CLI integration also passes.
- Real local-model tests and a 15-call comparison are described with failure history and limitations in `MODEL_VALIDATION.md`.
  Final reference/schema acceptance is not a claim of semantic quality. All human quality ratings remain unset.
- No new Python runtime dependency was introduced; `pip check` passes. Model download/license/digest and official API sources are recorded in `REUSE.md`.
- Complete JSON/Markdown records include reviewed scope and generation provenance. Existing saved runs load with new optional fields defaulted.
- Final real-browser check on port 8517: proposed an illustrative hardware/power idea, removed the suggested power topic and broad bus asset through native controls,
  confirmed the corrected scope, and verified two resulting consultation notes and complete-record download. No page JavaScript errors; no mobile horizontal overflow.
  Initial browser automation used outdated widget selectors; the successful check used the native accessible removal buttons.

## Quality-assessment increment — 2026-10-29

71 tests pass, including 17 assessment-domain checks, two assessment UI workflows and an additional provider resource-bound check.
The read-only browser check verified concealed metadata, no auto-created grades, failure visibility, export availability and mobile layout.
The larger-model experiment used a matched 4096-token context / 900-token output budget on both local models.
Its structured arm timed out; the default model was not changed. Exact outcomes and limitations are in `QUALITY_ASSESSMENT.md`.
No new Python runtime dependencies were introduced; `pip check` reports no broken requirements.

## Local evidence and design increment — 29 October 2026

- Full unittest discovery: **81 passing tests** locally, including nine evidence-domain tests
  and an AppTest import/search/finding-link workflow. Exact quotations, line offsets, long
  passage chunks, immutable versions, stale edits, duplicate imports, invalid files, scoped
  search, organization isolation, conflicts, withdrawals and pinned CLI exports are covered.
- All five fixture scenarios ran through the CLI with JSON/Markdown exports; no model needed.
  `pip check` and `git diff --check` pass. No dependency was added; existing lockfiles unchanged.
- Chromium/Playwright exercised a real UTF-8 Markdown upload and import, source search and
  a saved context judgment. Sources/import/finding review screens were captured at
  1440×1000 desktop, 1280×800 laptop and 390×844 mobile; no horizontal overflow detected.
  Screenshots in ignored `local/design/`. Reviewed typography, provenance, wrapping and
  mobile navigation; increased scoped provenance contrast and repeated the inspection.
- `docs/DESIGN.md` and its AGENTS reference now establish ongoing interface review standards.
  Existing Streamlit architecture and unrelated screens were preserved.
- These checks establish workflow behavior, not analytical accuracy, accessibility certification
  or independent expert validation. Search is literal retrieval; a human relationship judgment
  is not semantic verification. Imported text is not used by model reasoning in this slice.

## Evidence evaluation preparation — 30 October 2026

- Full unittest discovery: **87 tests pass**, including six new evidence-packet checks.
  Coverage includes unset judgments, retrieval misses retained alongside the corpus, organization
  isolation, invalid scope references, pinned historical versions, conflicts/withdrawals, unchanged
  live database bytes, no model calls, instruction text retained as data and exclusive CLI exports.
- A separate ignored illustrative database imported both fictional source drafts and exported a packet
  through the CLI. Three probes returned 2, 1 and 0 passages; all review fields remained unset.
  This is a software workflow check, not relevance/support scoring or operational validation.
- `pip check` passes; no dependencies changed. No engine or UI changes were made in this increment.
- The existing spare-parts packet was inspected without adding ratings or reveal events: six outputs,
  one failure, zero complete assessments. Independent operational evidence and review remain pending.

## Public-source development case — 30 October 2026

- **91 tests pass** in full discovery, including four public-case checks for answer-key/source
  separation from generation, unset assessments, unchanged registry responsibilities, pinned source
  representations, overwrite rejection and missing-input failure without a partial artifact directory.
- The actual offline preparation ran with two downloaded PDFs, extracted using local `pdftotext`,
  and three labeled web-source paraphrases. The isolated database contains five source entries,
  one rule output and an assessment packet with zero completed reviews and no identity reveal.
- The run leaves four explicitly selected scope tags unmatched: charging infrastructure, grid
  connection, permits and workforce. This is registry behavior, not an issue-coverage score.
- All five original illustrative scenarios also ran through CLI JSON/Markdown export successfully.
  `pip check`, whitespace check and a focused secret-pattern scan pass. No Python dependency or
  engine/UI change. Original downloads, database, extracted corpus and generated packets stay local.
- Independent reviewer judgments and operational accuracy validation remain pending. The public
  retrospective case was inspected during development and is not held out. Relevance of generic
  rule questions and applicability of cross-project references are explicitly left for assessment.

## Handoff finding scope correction — 30 October 2026

- **96 full-suite tests pass**. Five engine regressions cover the public case's narrowed operational
  question, direct tag/process matches retaining their questions, precautionary indirect safety,
  converging/transitive/cyclic handoffs with owner gaps, and separate versioned runs/review history.
- All five illustrative scenarios ran through CLI JSON/Markdown export after the engine change.
- A new public-case packet was generated with `rules-0.2.0`. Its cleaning consultation describes the
  configured handoff, without the generic replenishment question. The original `rules-0.1.0` packet
  files and normal database were compared by SHA-256 before/after preparation and were unchanged.
  All four unmatched public-case scope tags remain visible. No quality grades were filled.
- `pip check`, diff whitespace check and focused secret-pattern scan pass; dependencies unchanged.
  No frontend files changed, so no browser rendering checks are claimed for this increment.
- This is an AI-assisted developer finding-scope correction, not independently validated analytical
  accuracy. Configured dependency applicability still requires operational review.

## Provisional ownerless responsibility proposals — 30 October 2026

- **100 full-suite tests pass**, including four additional public-benchmark checks for immutable
  candidate copies, unchanged baseline findings/safety hypotheses, identical comparison inputs,
  ownerless proposals, absent evidence promotion, checklist/source-body separation and rejection
  of unknown references, replacement IDs, duplicate proposals, owner fields and approval claims.
- The actual offline comparison prepared two new runs and one unscored assessment packet in
  `local/public-benchmarks/candidate-responsibilities-01/`. Both outputs await review; zero completed
  assessments, zero reveal events and zero evidence judgments were created.
- Candidate responsibilities match the four explicitly supplied tags and remain four missing-owner
  diagnostics. The refreshed baseline's findings, operational description and impact tags were
  compared with the preserved rules-0.2.0 public-case output and match. Scenario provenance wording
  now distinguishes baseline and candidate registries; historical artifacts were not rewritten.
- `pip check`, diff whitespace check and focused secret-pattern scan pass. No Python dependency,
  rule engine or frontend change in this increment. Normal registry data is not opened or edited.
- Proposal usefulness and source applicability remain ungraded. This developer-tailored registry
  experiment establishes neither independent validation nor held-out analytical accuracy.

## Fictional demo with placeholder positions — 1 November 2026

- **106 full-suite tests pass**, including six demo checks: explicit placeholder mapping, illustrative
  source provenance, absent evidence promotion/grades, persisted custom registry without reseeding,
  rejection of invalid role mappings, preservation of edited demos and historical runs, and no model,
  network or checklist requirement. Tests are internal; no separate tester is assumed.
- Actual local demo prepared at `local/demos/electric-depot-20261101/`, with an invented electric-bus
  proposal, two fictional planning notes and four clearly labeled placeholder positions. Actual owner
  fields remain null/unconfirmed. Nothing was added to the normal registry or original public cases.
- The existing workbench ran on localhost port 8517 against the demo database. Real Chromium inspected
  saved results, placeholder roles/remits and source search at 1440×1000, 1280×800 and 390×844. Captures
  in `local/design/demo-20261101/` were visually inspected; no page errors or horizontal overflow were
  detected in the tested screens. No frontend files or rule engine changed in this increment.
- `pip check`, diff whitespace check and a focused secret-pattern scan pass. No dependency was added.
  No model, cloud service, actual Transdev example, operational outcome, pre-filled judgment or grade
  was required. These are demonstration/software checks, not independent analytical validation.

## November 1 submission demonstration increment

Tested internally: 109 full-suite tests passed, including shortest-route/cyclic-graph coverage,
fictional dependency correction, preserved snapshots and absence of fabricated source judgments.
All five original scenarios exported with rules-0.3.0. Logs and outputs are in
`local/submission-20261101/`. Dependency and whitespace checks passed; no runtime dependency added.

Actual Chromium exercised the provisional graph, explanations, evidence inspection and registry
correction on a separate preview database. Desktop/laptop/mobile captures showed no detected
horizontal overflow. The initial mobile automation was intercepted by the open navigation sidebar;
a separate corrected read-only check closed it and completed. The correction result was recaptured
with its affected role visible. Two actual silent recordings are retained, not a combined video.
The six-page A4 PDF was rendered, text-checked and visually inspected. No frontend files changed.
These checks establish workflow behavior, not operational accuracy or independent user validation.

## November 2 compact reasoning experiment

Tested internally: 118 tests passed (`local/compact-reasoning-20261102/verified-tests.log`). Nine
new checks cover unit coverage/order, bounded preflight before inference, preservation of rules
and safety, immutable inputs, local references/evidence-field rejection, unique finding IDs,
exact duplicate merging with retained provenance, missing owners, partial-failure audit and
exclusive frozen comparison output with unset grades. Pip/whitespace/secret-pattern checks pass.

Actual local inference completed six variants over three illustrative cases, with fourteen audited
calls, not mocks. Frozen-input and implementation digests, identical rule findings/selections/
handoffs/gaps and hypothesis-only outputs were checked. Compact returned no added hypotheses;
no analytical-quality gain established. No engine/frontend/dependency change; no new browser
checks or independent validation claimed. Existing normal/demo databases were not edited.

## November 3 challenge/UI alignment correction

Tested internally: 119 full-suite tests pass. A new AppTest covers example scope with an unmapped
topic, back navigation retaining the idea/example, explicit confirmation, offline saved output,
starting a new idea and preserving prior history. The untrusted-text regression now checks escaped
role-heading HTML and literal question text in native text components. Existing registry/evidence/
review workflows still pass. No engine, model, source-support or dependency behavior changed.

Actual Chromium exercised example selection → explicit scope confirmation → saved feedback on an
isolated demo copy, at1440×1000,1280×800 and390×844. Screenshots under
`local/design/alignment-20261103/` were inspected and iterated: diagnostic detail moved behind an
expander, headings reduced, caption contrast corrected, and repetitive result-page introduction
removed. Scope controls and role feedback were captured separately after scrolling. No detected
horizontal page overflow or page errors in the completed flow. A first automation pass hit a
sidebar-resize race; another used stale imported UI modules before a verified server restart.
Those failed checks were corrected and rerun, not counted as successful verification.

Public brief/Q&A and prior owner-supplied summary reviewed with distinct attribution; actual
capability gaps are in CHALLENGE_ALIGNMENT.md. No independent usability study or analytical quality
validation is implied. Previous PDF/video submissions remain drafts/historical captures.

## November 3 source-context passenger demonstration

126 full-suite tests pass (`local/passenger-demo-20261103/tests.log`); seven new domain/UI checks
cover differentiated A/B feedback, isolated single-feature changes, unknown branches, source/hash/
reference rejection, unchanged operational safety, immutable excerpt/rule snapshots, exclusive CLI
outputs and source text as inert data. The seven focused checks were rerun after the scoped heading
refinement. All five original scenarios exported to the isolated `fixtures/` subdirectory. No core
engine rule, registry, model provider or runtime dependency was changed. Pip and whitespace checks pass.

The demo does not pre-fill semantic source judgments or accuracy grades. Quote hashes establish
excerpt integrity only. Tests check authored behavior; they do not establish real passenger outcomes,
UK-to-Dutch applicability, helpfulness of the rules or independently verified source entailment.
See PASSENGER_DEMO.md for exact sources, date uncertainty and transfer limitations.

Completed Chromium checks for the passenger slice covered both designs, hearing-loss/driver
feedback, expanded source quotations/dates, saving both versions and custom unknown inputs at
1440×1000, 1280×800 and 390×844. Inspected screenshots, reduced oversized perspective headings,
and reran the flow. No detected horizontal page overflow or page errors in the completed run.
Artifacts: `local/design/passenger-20261103/browser-verified.log` and sibling screenshots.
Initial automation attempts hit selectbox opening, a non-unique hidden source locator and a native
checkbox covered by its label; keyboard selection/scoped locators/visible-label interaction fixed
those checks. These are internal workflow checks, not a user study or analytical validation.

## Fragrance example registry correction — 3 November 2026

The public brief uses the fragrance dispenser to contrast a short passenger trip with a driver's
full shift; the official Q&A asks how it would be connected and what vehicle IT thinks. The fixture
previously selected neither drivers nor onboard IT. The illustrative registry now maps `air_quality`
to driving and a new `vehicle_electrical` tag to onboard IT; the fixture adds that tag with an explicit
connection assumption. The fragrance case now selects six roles with six hypotheses; the other four
scenarios keep their selections, while the shared driver consequence wording changed. Earlier tables
and snapshots above are historical. Existing databases keep their stored registry; only new
initializations use the updated fixture. This corrects coverage of a stated example, not validated accuracy.
126 tests passed and all five scenarios exported: `local/registry-fix-20261103/`.

## Consultation guidance and local API — 3 November 2026

137 tests passed with the UI extra. A core-only run with Streamlit made unimportable (simulating the CI
`core` job) ran 137 tests with 15 UI skips and no errors; the actual remote CI result must be checked
separately. All five scenarios exported with the `engagement` record: `local/api-20261103/fixtures/`.
The real API process was exercised with curl (health, OpenAPI, create, foreign Host rejected, non-loopback
bind refused): `local/api-20261103/smoke.log`. Guidance rendering was inspected at 1440, 1280 and 390px:
`local/design/engagement-20261103/`. These are software checks, not analytical or user validation.
