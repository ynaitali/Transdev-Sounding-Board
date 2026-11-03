# Quality-assessment increment — 29 October 2026

## What is implemented

The **Assess quality** workspace freezes comparison results and a versioned case checklist before scoring.
Outputs are shuffled per case and displayed through a presentation model that omits method/model names,
original finding IDs, origin labels, prompts and runtime. Wording and output length can still reveal a method:
this is label concealment, not a guarantee of double-blind evaluation. Preparation exposes the source comparisons.

Criteria can be edited without changing code. Each criterion records an assumption/source/reviewer-input basis,
optional source details and whether the issue is critical. A source reference is not automatically verified.
A reviewed checklist requires a named reviewer and explanation; it is still a self-declaration.
The existing five-case checklist remains provisional and the cases remain development fixtures.

Reviewers explicitly judge:
- Important-issue coverage: covered, partial or missing, with finding references and explanations.
- Finding relevance, claim qualification and whether it adds an actionable question or repeats another finding.
- Critical issues that remain partially covered or missing.

Draft judgments can be saved/resumed. They produce **no quality counts**, rather than misleading zero scores.
Complete assessments require every issue/finding to be judged with a rationale. References must belong to the
output; duplicate-finding references cannot point to themselves or form cycles. Failed/rejected generation stays
visible as an availability failure and is not silently assigned zero analytical quality.
An exact-text repetition hint checks wording only; it does not infer semantic equivalence or grade novelty.

SQLite retains packet snapshots and append-only review history. Reports use the latest assessment per
reviewer/output, preserve disagreement, and do not pool multiple reviewers into an invented accuracy percentage.
Review ratings never verify a source or promote an analysis hypothesis to fact.

Identity reveal is explicitly recorded, and subsequent assessments are marked unblinded by storage-side logic.
A concealed-label export includes the checklist, outputs, references and reviewer rationales. The full source audit
becomes available after reveal. Names and reviewer independence are not authenticated; developer reviews cannot
be declared independent of development. There is no claim that an independent domain review has happened.
No extra developer or evaluation staff is required; Youssef can self-review with the developer label, and Transdev
participants can review actual cases when those materials and participants are available.

## Actual larger-model experiment

The first qwen3:1.7b download failed with a registry DNS error. Retrying completed successfully.
The Apache-2.0 model was downloaded locally; no model weights or generated comparison artifacts are committed.

- Case: illustrative unattended workshop spare-parts lockers, including night-shift access and returns.
- Models: `qwen3:0.6b` and `qwen3:1.7b` through local Ollama 0.40.11.
- Both: context 4096 tokens, maximum 900 output tokens, temperature 0, seed 42, thinking disabled,
  180-second request timeout. The same scenario and method-specific prompts/schemas were used.
- Structured analysis has richer organizational context and deterministic questions; it is not a prompt-only ablation.
- This is one development case on a busy CPU laptop, not a controlled latency benchmark or a general model ranking.

| Model | Method | Outcome | Findings | Runtime |
| --- | --- | --- | ---: | ---: |
| 0.6B | Generic | Completed | 1 | 12.5s |
| 0.6B | Persona | Completed | 1 | 11.9s |
| 0.6B | Structured | Completed | 6 | 83.7s |
| 1.7B | Generic | Completed | 4 | 59.8s |
| 1.7B | Persona | Completed | 4 | 66.7s |
| 1.7B | Structured | Request timed out | No accepted output | 185.3s |

The last duration includes local API/processing overhead; the configured request timeout was 180 seconds.
Finding counts do not establish useful coverage or an accuracy advantage. No human quality ratings were filled in.
The application default remains `qwen3:0.6b`. The larger candidate is not promoted on output count alone and its
structured timeout means it is not demonstrated to be a practical improvement on this laptop.
The full larger-model digest is `8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7`.

Artifacts stay under ignored directories:
- `local/evaluations/quality-desk-small/`
- `local/evaluations/quality-desk-larger/`

An unscored packet, **Local model check · spare-parts case**, was prepared from those artifacts using the provisional
AI-assisted project checklist: six outputs, one failure, five outputs awaiting review, and zero completed assessments.
It can be scored in the workbench; criteria or content must not be mistaken for independent reference material.

## Verification and remaining limits

- 71 automated tests passed, including 17 assessment-domain checks and two assessment interface workflows.
- Tests cover snapshot retention, concealed presentation/export, incomplete grades, citation/reference checks,
  critical partial coverage, duplicate cycles, self-declaration boundaries, review revisions, disagreement,
  storage-controlled identity reveal and resource settings applied to local model calls.
- A real-browser read-only check verified six-output packet navigation, concealed identities, the separate failed
  output, zero auto-created quality ratings, review export availability, no page JavaScript errors and no mobile
  horizontal overflow. It created no live ratings or reveal events. Initial browser automation targeted the native
  radio input; the successful run used the visible navigation label.
- Local filesystem/SQLite access is trusted. Concealment is a review aid, not an authorization or encryption boundary.
- Independent operational case material and actual independent judgments are still absent. For a future held-out
  validation, define the reference set before generation and retain cases not used for debugging or prompt development.
- Context/output bounds are explicit and recorded; they do not guarantee model quality or sufficient context for arbitrary
  larger registries. No cloud credentials, public hosting, automatic model switching or external messaging were introduced.

## Evidence-workflow review preparation — 30 October 2026

Independent operational case material and judgments remain unavailable. The existing spare-parts
packet remains unscored: six outputs, one failure, five outputs awaiting review. No model comparison
was rerun and no quality advantage is claimed.

A separate offline preparation command now freezes a saved analysis and the evidence needed to
inspect its workflow. It complements the comparison assessment desk; it does not create a second
scoring system or fill in existing assessments.

```bash
.venv/bin/python -m transdev.evidence_evaluation RUN_ID \
  --db local/analyses.sqlite3 --prepared-by 'Youssef Naitali' \
  --query 'consumable refill' --query 'electrical mounting' \
  --out local/evidence-evaluations/case-before-review.json
```

Choose probes deliberately and record their limitations. The Python API accepts `SearchProbe`
objects with optional responsibility/asset/process bindings and a result limit of 1–40; CLI probes
use unfiltered searches with a limit of 12. Scope references are checked against the saved run.
A probe with no matches is retained. No new model request, URL fetch or source import is triggered.

The exporter reads a consistent SQLite backup without changing the live database. The packet pins:

- The complete analysis, scope/generation provenance when present, and finding review decisions.
- All current sources for the run's organization, including passages not returned by search.
- Each selected query/filter/limit and ordered matches, with source versions, hashes and offsets.
- All evidence review events, including disagreements and withdrawals, with original cited versions.

A SHA-256 digest covers the frozen `snapshot` object using `transdev.evidence.digest`. This detects
accidental snapshot changes when recomputed; it is not a signature or authenticated provenance.
The output file is created exclusively; an existing packet is never overwritten. Keep this original
and save reviewer work as a separate copy. Source contents and model provenance can be confidential;
use ignored local outputs and supply only authorized material.

The worksheet starts **not_started**, with reviewer and judgments unset. It is a manual review aid,
not a validated assessment import format. No counts, percentages or independent-validation status
are inferred from it. For each review:

1. Record reviewer role, involvement in development and the actual reference basis. Self-declared
   independence is not authenticated. Developer review of fictional sources remains developmental.
2. For each search, inspect relevance of returned passages and identify missed passages from the
   pinned current corpus, using passage IDs and a rationale. The corpus itself may be incomplete;
   do not interpret these selected probes as an unbiased recall benchmark.
3. For each finding, populate `claim_reviews` with specific claim text, passage ID, exact quotation,
   support/contradiction/context/not-relevant relationship and rationale. Distinguish absent evidence
   from a contradiction. Literal quotation agreement alone does not establish semantic support.
4. Record unresolved conflicts, missing responsibilities and the usefulness of proposed validation
   actions. Use an explicit empty list only after judging that there are none; leave unfinished fields
   null. Keep plausible safety concerns visible even when source support is absent.
5. Keep the snapshot unchanged. These manual notes do not modify live evidence judgments or promote
   hypotheses to verified findings. Use the existing evidence workflow for explicit operational reviews.

This preparation occurs after analysis and never supplies assessment criteria to generation.
For a future held-out evaluation, independently establish and freeze case/reference material before
running models; this exporter does not establish that temporal separation or authenticate reviewers.

## Public-source development case — 30 October 2026

The public ZHN electric-depot development case is now prepared using the unchanged illustrative
registry, with two original PDF extractions and three explicitly labeled source paraphrases.
The reference corpus is attached only after offline analysis. A provisional source-located checklist
and existing concealed-label assessment packet are frozen separately, with zero completed reviews.
See [public case protocol](public_cases/README.md) and [source catalog](public_cases/sources.json).
No model experiment, independent reviewer judgment or analytical quality score was introduced.

## First public-case developer correction — 30 October 2026

Inspection of the offline output found a specific scope mismatch: a dependency to depot cleaning
caused the full consumables/replenishment question to appear without consumables scope. Rules-0.2.0
now generates handoff-specific questions for indirectly selected non-safety responsibilities.
Direct matches and precautionary safety hypotheses retain their configured questions. Converging
handoffs retain all inbound explanations. The original public case stays frozen; a separate new
packet captures the revision. No human quality ratings or evidence judgments were auto-created.
Whether the underlying dependency applies still requires review. See the public-case protocol.

## Provisional responsibility comparison — 30 October 2026

The public-case preparation command can explicitly compare the unchanged baseline registry against
an ownerless candidate copy. Four append-only responsibility proposals have source-location metadata
and provisional labels; their basis stays `developer_assumption`. Existing roles and handoffs are not
changed. The source-located assessment checklist is read after both analyses, and neither engine call
receives the original source bodies or assessment criteria. The proposal questions themselves are
explicit development generation inputs, not an independent reference set.

The actual candidate matches four previously unmatched tags but exposes four missing owners. This is
expected registry behavior, not a quality score. Both outputs are in a new unscored packet; the original
public packets and normal registry are preserved. Details and reproduction: [public-case protocol](public_cases/README.md).

## November 1 fictional dependency demonstration: developmental inspection

Artifacts: `local/submission-20261101/MODEL_CHECK_REVIEW.md` and the two model-check folders.
With the same linked fictional case, local qwen3:0.6b completed but offered generic charging
recommendations rather than useful movement-time/dispatch/staffing reasoning. qwen3:1.7b timed
out at its configured 120-second limit; the failure is retained separately. Neither result justifies
promoting a model or claiming an accuracy improvement. Default provider settings are unchanged.
This is AI-assisted development inspection, not a human assessment or independent validation;
no grades were filled. Assessment criteria and source documents were not generation inputs.

## November 2 compact-workflow development comparison

Implemented the opt-in experiment described in [COMPACT_REASONING.md](COMPACT_REASONING.md).
Three explicit fixture configurations (charging relocation, workshop shifts, spare-parts lockers)
were frozen before running baseline then compact with the same installed qwen3:0.6b revision.
All six variants completed: baseline added one finding per case; compact returned no finding in
all eleven unit calls. Rule findings, safety, selections, handoffs and gaps were preserved.

Observed seconds, baseline/compact: charging 47.0/104.3, workshop 46.1/17.5, spare parts 64.9/58.5.
These are single development passes with unequal total budgets and concurrent internal testing
for part of the run, not controlled latency benchmarks. The baseline outputs included generic
charging recommendations, timetable restatement and repeated cleaning/scheduling questions.
Abstention avoids these additions but does not establish useful inference or improved accuracy.
No quality grades were filled; no independent human assessment occurred. Default unchanged.

Actual results and integrity inspection: `local/compact-reasoning-20261102/RESULTS.md`;
raw/frozen records: sibling `comparison/`. Fourteen completed generation records share one model
digest. Source snapshots match the frozen implementation hashes. No documents or assessment
criteria entered generation. The final runner's reporting/metadata refinements did not change
inference or prompts. No larger model was downloaded or silently substituted.

## Source-context comparison, November 3

The passenger-information slice provides a small deterministic comparison over curated public
source context, without further model inference or new hardware. It checks that adding a visual
channel or automating a trigger changes the relevant authored feedback, while an unchanged audio
channel does not imply improved audibility. Unknown features remain unknown. Catalog/rules/design
snapshots and unchanged operational findings are retained. See PASSENGER_DEMO.md.

This demonstrates traceable conditional behavior for one configured case. It is not a held-out
accuracy benchmark, independent semantic source verification or prediction of Transdev passenger
responses. All quality grades remain unset; no source-support judgments are fabricated. Existing
small-model failures/abstentions are preserved and do not become successes through this demo.
