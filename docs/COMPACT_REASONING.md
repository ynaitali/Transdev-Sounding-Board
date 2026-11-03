# Bounded handoff reasoning experiment

The optional `transdev.compact_reasoning.analyze_compact_reviewed_scope` workflow decomposes a
reviewed scope into small generation units. The existing `analyze_reviewed_scope` baseline and
normal UI/provider defaults are unchanged. This is a development experiment, not a quality claim.

## Boundaries

- Validate the reviewed idea/scope with the existing offline workflow first. Keep every original
  rule finding, including safety findings, selection, ownership gap and configured handoff.
- Create one unit per active directed handoff, focused on its destination; then one per selected
  responsibility without an incoming handoff. A separate unit covers unmatched tags/owner gaps.
  Handoffs are sorted by ID; remaining responsibilities are sorted by ID. Cycles do not recurse.
- Include the unchanged scenario/assumptions, local responsibility IDs/names/categories, the
  supplied handoff, relevant owner labels, asset/process labels and existing local questions.
  These remain unverified context. No documents, evidence judgments or assessment keys are sent.
- Preflight **all** packets: at most eight calls, each at most 12,000 UTF-8 bytes including the
  system/context/schema, and at most 700 requested output tokens per call. Lower limits are allowed.
  Reject larger scopes before inference; never silently drop units, truncate input or change scope.
  Byte limits are not tokenizer-level guarantees. The provider's context limit still applies.
- Each response may contain zero or one additional hypothesis, with at most two questions and
  only its assigned responsibility/reference and local assets/processes. Missing-knowledge units
  use a null responsibility and cannot invent an owner. Validate again after decoding; a schema
  alone does not establish relevance, truth or useful reasoning.
- Keep raw completed generations before response validation. A failed unit rejects the entire
  candidate analysis; earlier generations stay in the caller's audit, never as a partial saved run.
  The runner records the error separately and retains the offline baseline. No fallback or retry.
- Merge exact duplicate additions, retaining all generation records. Semantic duplicates may
  remain. Aggregate findings get unique IDs; owners are derived from the supplied registry.

The model is asked to identify a concrete scenario-specific mechanism, missing information and a
consultation action, or return no additional finding. These are task instructions, not assessment
rubrics or case-specific expected answers. No developer's evaluation checklist enters generation.

## Explicit local comparison

Prepare `ScopeReview` JSON files from authorized development configurations. A developer-scripted
fixture setup must be labeled as such; it does not constitute a person's scope approval or evaluation.
The API accepts explicit review objects and never auto-approves a model's proposed scope.

```bash
.venv/bin/python -m transdev.reasoning_experiment \
  --review local/my-development-review.json \
  --out local/my-new-comparison \
  --model qwen3:0.6b --timeout 90 \
  --context-tokens 4096 --max-output-tokens 1400
```

Repeat `--review` for more cases. The output directory must be new. Before the first model call,
freeze review objects, compact request payloads, source-code digests and a file digest. Run baseline
then compact sequentially per case with the same provider. The baseline requests up to 2,000 tokens
(subject to the provider cap); compact requests up to 700 per unit. This tests two complete workflow
configurations, not equal total inference budgets. More calls can increase total latency/token use.
Order, caching and machine load can influence timings; one pass is not a controlled performance study.

Each variant gets an isolated SQLite audit, outcome, and successful analysis JSON/Markdown. A
failed variant retains raw completed records and its failure; it has no candidate analysis export.
The summary records completion, wall time, token telemetry (where supplied), count of additions
and **unset** quality grades. Automated checks do not grade analytical usefulness. No model is
promoted automatically, and held-out cases should remain unused until a protocol is fixed.

Primary research motivating this experiment: [simple workflow decomposition](https://www.anthropic.com/research/building-effective-agents),
[graph-local context](https://microsoft.github.io/graphrag/query/local_search/), and
[Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs).
None establishes an improvement for this application; measure actual outputs before adoption.
