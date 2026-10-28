# Model integration observations — 2026-10-28

These are local integration smoke tests, not an independently scored accuracy benchmark.
All inputs are illustrative. No real Transdev outcomes or persona-level ground truth were used.

## Reproducible configuration

- Ollama server 0.40.11; qwen3:0.6b Q4_K_M, Apache-2.0.
- Full model digest: `7df6b6e09427a769808717c0a93cadc4ae99ed4eb8bf5ca557c90846becea435`.
- Temperature 0, seed 42, context 8192, maximum 2000 generated tokens for each comparison arm; thinking disabled.
- Protocol `comparison-0.1`, prompt `operational-review-0.2` for the final comparison.
- Scope was supplied by fixture tags in all comparison arms. This is an automated fixture setup, not independent human approval.
- The structured arm receives richer organization data and appends deterministic questions. Schemas differ. It does not isolate prompt wording alone.
- Runtime includes a busy development laptop, local API metadata and processing. It is not a controlled latency benchmark. Local inference cost was not priced.

## Final comparison

| Scenario | Generic findings | Persona findings | Structured findings (rules + model) | Structured runtime |
| --- | ---: | ---: | ---: | ---: |
| Bus fragrance dispenser | 1 | 1 | 4 + 4 | 119.7s |
| Control-room notifications | 1 | 1 | 2 + 4 | 78.3s |
| Passenger audio announcements | 1 | 1 | 3 + 3 | 78.6s |
| Workshop shift scheduling | 1 | 1 | 1 + 1 | 19.7s |
| Workshop spare-parts collection | 1 | 1 | 3 + 3 | 81.7s |

All 15 final generation/validation paths completed. Counts describe output volume, **not unique useful issues, accuracy or improvement**.

## Failures retained and boundaries

- The first scope response invented an unavailable tag (`planning`). Reference validation rejected it; the raw response remains in local audit storage.
- In the first four-case comparison, all four structured responses failed organizational-reference validation. Some used labels such as `dependencies` instead of a valid reference.
- The final decoder schema derives allowed IDs and reference combinations from the reviewed registry. Independent post-generation validation remains active. This is a general contract correction, not scenario-specific output hardcoding.
- A subsequent model scope response passed validation but included weakly related audio scope and an unsupported claim of air-quality benefits in its summary. Scope items remain hypotheses; the summary is an unverified note. Human correction is still essential.
- Inspection found many structured model concerns repeated registry consequences/questions. No claim is made that the small model improves operational depth over the baselines.
- The spare-parts case exposes `parts_inventory` as unmatched. The model did not resolve its missing owner; the application retains that gap rather than inventing a department.
- Human quality ratings are unset. Versioned checklists are provisional developer-authored review assumptions and never entered generation context.
- These cases were used for integration debugging. They are development cases, not a future held-out test set.

## Repeated baseline observations

Across the initial and final smoke runs, 8 generic/persona response pairs had identical requests, model digest and recorded settings. 3 of those pairs were byte-for-byte identical. This narrow observation does not establish broader model stability.

## Local artifacts and next accuracy task

- `local/model-checks/`: scope tests, including rejected output.
- `local/evaluations/milestone-3-smoke/`: original comparison with rejections.
- `local/evaluations/milestone-3-constrained/`: final five-case comparison, JSON outputs and SQLite audit.
- Local artifacts are ignored by Git; share only after checking contents.
- Next: assess a stronger model with independently reviewed operational cases and score relevance, novelty, missing stakeholders and unsupported claims. Do not tune indefinitely against these development fixtures.
