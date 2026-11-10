# Proefballon

A digital sounding board for new ideas, built for the Transdev challenge "Digitaal klankbord voor nieuwe ideeën".

An offline first CLI for exploring operational consequences of innovations. Built by Youssef Naitali.
**Current:** reviewable scope, optional local-model hypotheses, versioned organizational knowledge a human quality-assessment desk and versioned local evidence review.
No real Transdev organizational or personal data, outcome predictions or claims of prior deployments. Model use is optional and explicit.

## Open the local workbench

```bash
cd ~/projects/transdev-sounding-board
source .venv/bin/activate
python -m pip install -r requirements-ui.lock
python -m pip install -e '.[ui]'
streamlit run app.py
```

Open **http://127.0.0.1:8517**. No account, API key or supplier subscription is needed.
The server binds to localhost; usage telemetry is disabled in `.streamlit/config.toml`.
Keep it on your workstation: there is no multi-user authentication or production hosting yet.

- **Explore an idea:** describe a proposal, review the suggested scope, correct it and confirm before analysis. Choose “Set scope manually” to retain the fixture/topic-based workflow.
- **Organization:** create or edit stakeholder remits, priorities, constraints, responsibilities, departments, assets and handoffs through forms.
- **Saved reviews:** return to findings, accept/dismiss/comment, and download Markdown or complete JSON records. Safety hypotheses remain visible after dismissal.
- **Change history:** inspect who changed what and why, download a knowledge snapshot, or preview how a revision changes consultation for a saved idea.
- **Assess quality:** freeze comparison results and checklists, judge outputs with model/method labels concealed, save draft or complete assessments, and inspect misses, repetition and disagreements.

The first visit seeds an illustrative registry once. Edits are saved as new SQLite revisions and never overwrite previous analyses.
Your name and a reason are required for knowledge changes. If another session saves first, refresh knowledge and reapply your edit.
Removing a referenced responsibility/asset/department is blocked until its relationships are reassigned.
New entity references are created automatically. The no-model path uses literal registry-term matches, then explicit responsibility rules. It does not semantically interpret free text. Local-model mode proposes additional inferred scope and stakeholder hypotheses, subject to validation and human review.

## Reviewed scope and optional local reasoning

The default guided flow has two explicit steps:

1. **Propose scope for review:** enter an idea and choose literal term matching (no model) or the local model.
2. **Confirm scope & create review:** add/remove topics, assets and processes; identify uncovered topics; record your name and corrections.
   Choose rule questions alone or add model-generated hypotheses.

Scope drafts are saved in SQLite and can be resumed. Changing the idea requires a new proposal. Each draft pins its organizational snapshot.
The final record contains the initial proposal and your corrections; confirming scope never verifies a consequence.
Model references are checked against that scope. Unknown references, fabricated evidence fields, incomplete outputs and tool calls are rejected;
there is no silent switch to rules or another provider. Rule-based safety questions are retained even if the model returns no additional findings.
Errors leave the scope draft available for correction/retry. Generation records, including schema-invalid completed responses, stay in ignored local storage.

A compatible local Ollama service is optional. See the [official installation guide](https://docs.ollama.com/download/linux) if needed.
For a small integration model (approximately 523 MB; limited reasoning quality):

```bash
ollama pull qwen3:0.6b
streamlit run app.py
```

Select **Reason with the local model** in the app. No model is called just by opening a page.
To use another already-installed local model:

```bash
TRANSDEV_MODEL=your-local-model streamlit run app.py
```

Only localhost Ollama endpoints are accepted; cloud-backed models and redirects are disabled.
The small default is for integration smoke tests, not a validated model choice for the Transdev PoC.
AWS/Bedrock is a future adapter; no AWS credentials or access are assumed.

## Ubuntu CLI setup

Run from the project root (Python 3.12+; install `python3-venv` if unavailable):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip install -e .
python -m unittest discover -v
transdev analyze data/scenarios/fragrance_dispenser.json
transdev analyze data/scenarios/control_room_alerts.json
transdev analyze data/scenarios/audio_announcements.json
transdev analyze data/scenarios/workshop_shift.json
```

Initial installation needs a package index; subsequent analysis runs entirely offline. No AWS credentials needed.
`python -m transdev.cli` is equivalent to `transdev`.
The CLI prints a deterministic run ID. SQLite is saved to `local/analyses.sqlite3`; JSON and Markdown to `local/reports/`.
Default knowledge is inspectable in `data/personas/roles.json`. The workbench edits a versioned SQLite copy; it never modifies the checked-in fixture JSON.
Use `transdev analyze data/scenarios/workshop_shift.json --registry` to analyze with the current saved registry.
Without `--registry`, the CLI continues using the JSON fixture (or explicit `--organization` file).

## Create, review and export

```bash
transdev scenario local/new.json --id depot-change --name 'Depot change' \
  --description 'Change installation access at the depot' --tags hardware \
  --assumption 'No equipment specification is available'
transdev analyze local/new.json
transdev review RUN_ID F-maintenance accept --reviewer 'Youssef Naitali' --comment 'Consult workshop owner'
transdev review RUN_ID F-cleaning comment --reviewer 'Youssef Naitali' --comment 'Who owns replenishment?'
transdev review RUN_ID F-cleaning dismiss --reviewer 'Youssef Naitali' --comment 'Not in proposed scope'
transdev export RUN_ID
```

Replace `RUN_ID` with the printed ID. Review history is append-only; exporting includes all decisions.
Accept/dismiss expresses reviewer judgment and never changes a hypothesis into a verified fact.
Use `transdev --db PATH analyze SCENARIO --organization PATH --out DIRECTORY` for alternate local files.
Scenario creation refuses to overwrite an existing file. Keep private inputs and outputs under ignored `local/`.

## Local JSON API

```bash
.venv/bin/python -m transdev.api --db local/analyses.sqlite3   # http://127.0.0.1:8518
curl -s -X POST -H 'Content-Type: application/json' \
  --data @data/scenarios/fragrance_dispenser.json http://127.0.0.1:8518/v1/analyses
```

Endpoints: `GET /v1/health`, `GET /v1/organization`, `GET|POST /v1/analyses`, `GET /v1/analyses/{run_id}`
and `GET /openapi.json`. New analyses use the current edited registry and return the same complete record
as exports, including versioned guidance on whom to involve. Standard library only; loopback binding and
Host checks are enforced, unknown fields are rejected and request bodies are limited to 64 KB. It has no
authentication and must not be exposed beyond the local machine; it is not an AWS/Bedrock deployment.

## Limits

Selection depends on explicit input tags/assets/processes and the supplied organization; free text is not semantically interpreted.
Consequences are reusable responsibility prompts, not AI-generated predictions. All are hypotheses with no supporting evidence yet.
Selecting no matching roles or reporting no tag gaps does not establish complete coverage.
There is no authentication, automated claim verification, Bedrock adapter or production deployment; the API is local only. Local-model scope and reasoning are experimental, not validated predictions.
Local SQLite and exports rely on workstation filesystem permissions; do not expose the CLI or local API as a network service.

See [architecture](docs/ARCHITECTURE.md), [validation](docs/VALIDATION.md),
[reuse decisions](docs/REUSE.md), [research](docs/RESEARCH.md) and [roadmap](docs/ROADMAP.md).

The visual direction and source assets are documented in [DESIGN.md](docs/DESIGN.md). The interface uses locally bundled typography and brand assets, with no font-service requests.

## Scope CLI and comparison runs

```bash
transdev scope data/ideas/equipment_change.json
# Or explicitly call the local model:
transdev scope data/ideas/equipment_change.json --provider ollama --model qwen3:0.6b
# Replace DRAFT_ID with the printed identifier; these flags record reviewed corrections:
transdev analyze-scope DRAFT_ID --tags hardware power --assets --processes \
  --reviewer 'Youssef Naitali' --comment 'Check mounting before assuming integration'
# Add --provider ollama to append local-model hypotheses.
```

Generic, persona-prompted and structured comparison arms share the same scenario/model/settings.
The structured arm has richer organizational context and deterministic questions; output schemas differ.

```bash
python -m transdev.evaluation data/scenarios/fragrance_dispenser.json \
  data/scenarios/control_room_alerts.json data/scenarios/audio_announcements.json \
  data/scenarios/workshop_shift.json data/scenarios/depot_parts_stock.json
```

Results and raw audit data go to a new ignored `local/evaluations/` directory.
The harness records failures, runtime and tokens; quality/coverage ratings require human review and remain unset.
Checklists are never supplied to generation. Finding counts and valid JSON do not establish analytical accuracy.

## Assess analytical quality

Open **Assess quality** in the sidebar. The assessment desk never calls a model or sends checklists back to generation.

1. In **Prepare review**, select completed comparison files, edit the important-issue checklist and mark any critical issues.
   Record the checklist basis and preparer. Leave it **provisional** unless someone has actually reviewed the reference set.
2. Freeze the packet. Outputs, checklist and source records are snapshotted together; later file edits cannot change an existing review.
3. In **Score outputs**, identify which findings cover each issue, then judge relevance, claim framing and contribution.
   Covered/partial issues require finding references. Complete assessments require explanations; drafts can remain unfinished.
4. In **Results & history**, inspect counts, critical unresolved issues and reviewer disagreements. Draft scores remain unset.
   Failed generation is shown separately, not silently graded as zero quality. There is no automatic winner or accuracy percentage.
5. Download a concealed-label review with criteria and rationales. Reveal model/method identities explicitly when ready;
   the reveal is logged and later reviews are marked unblinded. A full source audit is downloadable after revealing.

Reviewer names, checklist review and independence are self-declared; there is no identity verification.
Method names are hidden during scoring, but content/length may still reveal methodology. Preparing a packet already exposes its sources.
These controls assist evaluation; they do not create independent validation or turn the development cases into a held-out benchmark.

For a memory-bounded local model comparison, apply the **same** context/output settings to each candidate:

```bash
python -m transdev.evaluation data/scenarios/depot_parts_stock.json \
  --model qwen3:0.6b --context-tokens 4096 --max-output-tokens 900 --timeout 180
python -m transdev.evaluation data/scenarios/depot_parts_stock.json \
  --model qwen3:1.7b --context-tokens 4096 --max-output-tokens 900 --timeout 180
```

Each model must be installed explicitly. Resource settings are recorded; they do not change the workbench's default model.
See [quality assessment validation](docs/QUALITY_ASSESSMENT.md) for the actual larger-model outcome and review limitations.

## Evidence workflow

Open **Evidence library → Import source**. Upload UTF-8 `.txt`/`.md` (256 KB maximum)
or paste text; record its origin, provenance, author of the import and known document date.
Link it to responsibilities, assets or processes. The two files in `data/evidence/` are
explicitly fictional examples with conflicting refill ownership proposals, not Transdev policy.

In a saved analysis, open **Evidence**, select a finding and inspect candidate passages.
Record a specific claim, exact quotation, supporting/context/contradicting judgment and rationale.
Search is literal SQLite full-text retrieval, not semantic verification. Findings remain hypotheses;
acceptance and source links do not establish truth. Repeating a judgment for the same reviewer,
claim and passage supersedes that reviewer's earlier judgment while preserving history.
“Withdraw this relationship” records withdrawal without deleting history.

Imports and source updates are versioned in the ignored local database. To revise a source,
choose “New version of …”; old reviews retain their original text, line locators and hash.
JSON exports include pinned sources and the full judgment history; readable reports include
current judgments. Imported content is displayed literally and never passed to a model in this slice.
See [design standards](docs/DESIGN.md) for future UI work.
