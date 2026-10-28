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
