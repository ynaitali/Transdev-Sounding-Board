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
