# Transdev Digital Sounding Board

An offline first CLI for exploring operational consequences of innovations. Built by Youssef Naitali.
**Milestone 1:** illustrative role matching, responsibility dependencies, explicit hypothesis reports and persistent human review.
No real Transdev organizational or personal data, model calls, outcome predictions, or claims of prior deployments.

## Ubuntu setup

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
Default knowledge is inspectable in `data/personas/roles.json`. JSON editing is supported; self-service persona management is planned.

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

## Limits

Selection depends on explicit input tags/assets/processes and the supplied organization; free text is not semantically interpreted.
Consequences are reusable responsibility prompts, not AI-generated predictions. All are hypotheses with no supporting evidence yet.
Selecting no matching roles or reporting no tag gaps does not establish complete coverage.
There is no UI, authentication, evidence retrieval, self-service persona editor, model provider, or production deployment.
Local SQLite and exports rely on workstation filesystem permissions; do not expose this CLI as a service.

See [architecture](docs/ARCHITECTURE.md), [validation](docs/VALIDATION.md),
[reuse decisions](docs/REUSE.md), [research](docs/RESEARCH.md) and [roadmap](docs/ROADMAP.md).
