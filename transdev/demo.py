"""Prepare an isolated, fictional offline demonstration with placeholder positions."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shlex
import sqlite3
import sys

from pydantic import Field, model_validator
from .engine import analyze
from .evidence import EvidenceStore, SourceInput
from .evidence_evaluation import SearchProbe, prepare_evidence_packet
from .models import Model, Entity, Persona, Organization, Scenario, EvidenceSource, Dependency, Text
from .public_benchmark import ROOT, CandidateRegistryProposal, candidate_registry
from .registry import Registry
from .reports import markdown
from .store import Store


class PlaceholderPositions(Model):
    department: Entity
    positions: list[Persona] = Field(min_length=1)

    @model_validator(mode='after')
    def explicit_placeholders(self):
        if len({p.id for p in self.positions}) != len(self.positions):
            raise ValueError('Duplicate placeholder positions')
        if any(not p.name.startswith('[Placeholder] ') for p in self.positions):
            raise ValueError('Demo positions must be explicitly labeled [Placeholder]')
        if any(p.department_id != self.department.id for p in self.positions):
            raise ValueError('Demo positions must use the placeholder department')
        return self


def demo_organization(root: Path = ROOT) -> tuple[Organization, PlaceholderPositions]:
    base = Organization.model_validate_json((root / 'data/personas/roles.json').read_text())
    proposal = CandidateRegistryProposal.model_validate_json(
        (root / 'data/evaluation_cases/zhn/candidate_responsibilities.json').read_text())
    catalog = json.loads((root / 'docs/public_cases/sources.json').read_text())
    candidate = candidate_registry(base, proposal, catalog)
    setup = PlaceholderPositions.model_validate_json((root / 'data/demos/electric_depot/placeholders.json').read_text())
    proposed_ids = {p.responsibility.id for p in proposal.responsibilities}
    assigned = [rid for position in setup.positions for rid in position.responsibility_ids]
    if set(assigned) != proposed_ids or len(assigned) != len(set(assigned)):
        raise ValueError('Each proposed responsibility must have exactly one demo placeholder; existing roles cannot be reassigned')
    raw = candidate.model_dump()
    raw['id'] = 'fictional-electric-depot-demo'
    raw['name'] = 'DEMO ONLY — fictional operator with placeholder positions'
    raw['departments'].append(setup.department.model_dump())
    raw['personas'] += [p.model_dump() for p in setup.positions]
    raw['sources'].append(EvidenceSource(id='fictional-demo-setup', name='Fictional demo and placeholder positions',
        description='Invented demonstration only. All four added positions are placeholders; actual owners and organisational placement are unconfirmed.',
        provenance='illustrative').model_dump())
    return Organization.model_validate(raw), setup


def build_demo(output: Path, *, root: Path = ROOT) -> dict:
    if output.exists():
        raise ValueError('Choose a new demo directory; existing runs and edits will not be overwritten')
    folder = root / 'data/demos/electric_depot'
    scenario = Scenario.model_validate_json((folder / 'scenario.json').read_text())
    organization, placeholders = demo_organization(root)
    run = analyze(organization, scenario)
    sources = [SourceInput(title='DEMO ONLY — ' + title, provenance='illustrative', document_date=None,
        reference=f'Fictional demo fixture: data/demos/electric_depot/{filename}',
        imported_by='Fictional demo setup (AI-assisted)', body=(folder / filename).read_text())
        for filename, title in [('planning_note.md', 'unconfirmed planning note'), ('launch_draft.md', 'launch discussion draft')]]
    output.mkdir(parents=True, exist_ok=False)
    store = Store(str(output / 'analyses.sqlite3'))
    Registry(store).initialize(organization, editor='Fictional demo setup')
    store.save(run)
    evidence = EvidenceStore(store)
    documents = [evidence.import_source(source, organization) for source in sources]
    packet = prepare_evidence_packet(store, run.id,
        [SearchProbe(query=q) for q in ['Power supply', 'Permits', 'Staffing']],
        prepared_by='Fictional demo setup (AI-assisted)')
    setup = dict(demo_only=True, case_provenance='fictional', run_id=run.id,
        created_at=datetime.now(timezone.utc).isoformat(), independent_validation='not_established', quality_judgments=None,
        positions=[dict(position_id=p.id, label=p.name, responsibility_ids=p.responsibility_ids,
                        actual_owner=None, ownership_confirmed=False) for p in placeholders.positions],
        sources=[dict(version_id=d.id, provenance=d.provenance, content_sha256=d.content_sha256) for d in documents],
        caveat='Assigned demo placeholders satisfy registry references only. They do not resolve actual ownership or verify any finding.')
    for name, value in {'analysis': run.model_dump(), 'organization': organization.model_dump(),
                        'scenario': scenario.model_dump(), 'demo-setup': setup, 'evidence-review': packet}.items():
        with (output / f'{name}.json').open('x', encoding='utf-8') as file:
            file.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    preface = ('> DEMO ONLY — invented case and documents. The four added positions are placeholders. '
               'Actual ownership is unconfirmed; an empty missing-owner list below only means demo placeholder links exist.\n\n')
    (output / 'analysis.md').write_text(preface + markdown(run, [], evidence.bundle(run.id)), encoding='utf-8')
    command = f'TRANSDEV_DB={shlex.quote(str((output / "analyses.sqlite3").resolve()))} .venv/bin/streamlit run app.py --server.address 127.0.0.1 --server.port 8517'
    walkthrough = f'''# Fictional demo for Camiel

This project, depot and both planning documents are invented. They are not Transdev records,
previous customer work, or evidence of a successful pilot. All new positions are placeholders.
The underlying public-inspired responsibility proposals remain unreviewed developer assumptions.

## Start the existing workbench

From the repository root, use this separate demo database:

```bash
{command}
```

Open http://127.0.0.1:8517. Use port 8517 only; check any existing project server before
restarting it. The normal database and original public-case packets are not changed.

## Five-minute walkthrough

1. Say: “This is a made-up example to demonstrate the workflow. These are placeholder positions,
   not confirmed Transdev people or owners.”
2. Open **Saved reviews** and select **{scenario.name}**. Expand **Assumptions supplied with this idea**.
3. In **Who to consult**, inspect the four **[Placeholder]** positions for charging, power supply,
   permits and workforce. Read their questions; their descriptions say actual ownership is unconfirmed.
   Existing example roles and safety hypotheses remain available.
4. Open **Questions & review**. Show a practical question and a safety hypothesis. Do not claim
   the questions are accurate or complete because the application produced them.
5. Open **Evidence library**, search **Power supply**, and inspect both fictional drafts. One
   leaves capacity unconfirmed; the other assumes availability without an agreement. Retrieval is
   literal text matching. A person must judge how a passage relates to a specific claim.
6. Return to the saved review's **Evidence** tab to demonstrate where a judgment could be recorded.
   No judgments, acceptances or grades were pre-filled; any demonstration review stays illustrative.
7. Download the readable report or complete record. Explain that saved versions preserve what was
   shown and that placeholders can be replaced later after responsibility ownership is confirmed.

The consultation count includes illustrative roles and placeholders, not confirmed employees.
Assigned placeholders remove technical missing-owner diagnostics in this isolated fixture;
`demo-setup.json` explicitly leaves every actual owner null and ownership confirmation false.
The standard UI report download retains the fictional scenario assumptions and placeholder labels.
This demo does not establish independent analytical validation. No model or network service is required.
'''
    (output / 'WALKTHROUGH.md').write_text(walkthrough, encoding='utf-8')
    return setup


class ScriptedCorrection(Model):
    remove_dependency_id: Text
    reason: Text


class DiscoveryExample(Model):
    scenario: Scenario
    dependencies: list[Dependency] = Field(min_length=1)
    review_correction: ScriptedCorrection


def build_discovery_demo(output: Path, *, root: Path = ROOT) -> dict:
    """Show a narrow-scope traversal and a scripted correction in a new demo only."""
    example = DiscoveryExample.model_validate_json(
        (root / 'data/demos/electric_depot/dependency_discovery.json').read_text())
    organization, _ = demo_organization(root)
    proposed = organization.model_dump()
    proposed['dependencies'] += [d.model_dump() for d in example.dependencies]
    linked = Organization.model_validate(proposed)
    if example.review_correction.remove_dependency_id not in {d.id for d in example.dependencies}:
        raise ValueError('The scripted correction must identify one of the demo handoffs')
    corrected = linked.model_dump()
    corrected['dependencies'] = [d for d in corrected['dependencies']
                                  if d['id'] != example.review_correction.remove_dependency_id]
    corrected = Organization.model_validate(corrected)
    # Validate the complete experiment before creating a directory.
    before = analyze(organization, example.scenario)
    discovery = analyze(linked, example.scenario)
    after = analyze(corrected, example.scenario)
    result = build_demo(output, root=root)
    store = Store(str(output / 'analyses.sqlite3'))
    registry = Registry(store)
    registry.save(linked, expected_revision=1, editor='Scripted fictional demo setup',
                  reason='Add explicitly provisional handoffs for a narrow-scope discovery demonstration; not human approval.')
    for run in [before, discovery]:
        store.save(run)
    registry.save(corrected, expected_revision=2, editor='Scripted fictional demo correction',
                  reason=example.review_correction.reason)
    store.save(after)
    records = dict(before=before, discovery=discovery, corrected=after)
    for name, run in records.items():
        (output / f'discovery-{name}.json').write_text(run.model_dump_json(indent=2) + '\n', encoding='utf-8')
        (output / f'discovery-{name}.md').write_text(markdown(run), encoding='utf-8')
    evidence = EvidenceStore(store)
    source_matches = evidence.search(organization.id, 'capacity')
    summary = dict(demo_only=True, setup='Scripted development example, not a human assessment',
        runs={name: run.id for name, run in records.items()}, scope=example.scenario.impact_tags,
        consultations={name: [s.persona_id for s in run.selections] for name, run in records.items()},
        configured_handoffs=[d.model_dump() for d in example.dependencies],
        scripted_correction=example.review_correction.model_dump(),
        evidence_candidates=[m.model_dump() for m in source_matches],
        diagnostic='A power-connection scope reaches charging, dispatch planning and workforce through supplied provisional handoffs. Removing the staffing handoff changes selection; it does not prove staffing is irrelevant.',
        quality_judgments=None, independent_validation='not_established',
        limitations=['Relationships and case are developer-authored and fictional.',
                    'Traversal explains configured relationships; it does not infer unknown dependencies.',
                    'Search returns candidates, not verified claim support.',
                    'No model was called and no human review or ownership confirmation was fabricated.'])
    (output / 'discovery-summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    explanation = f'''

## Focused dependency demonstration

Use the **DEMO ONLY — Change the charging location** analyses in **Saved reviews**:

- Before handoffs: `{before.id[:12]}` — only the directly scoped power and safety positions.
- With provisional handoffs: `{discovery.id[:12]}` — charging, service planning and workforce also appear.
- After the scripted correction: `{after.id[:12]}` — the workforce consultation is no longer selected.

The same idea and narrow scope are used throughout. Open **Operational handoffs** to show the
supplied relationship chain. In a consultation's **Why consult...?** expander, the **Registry path**
records the direct trigger, intermediate responsibilities and handoff identifiers.

Read the fictional planning documents by searching **capacity** in **Evidence library**. Explain
that unknown connection capacity and missing movement times prevent a readiness conclusion.
Do not invent a travel-time penalty or claim the source text automatically changed the analysis.

The correction is a pre-scripted demonstration of registry editing, not a real human review.
Use **Knowledge history** to inspect revisions 1–3. A live user can edit the same relationships,
preview the effect and save a new run; old analyses are retained. The initial full-scope demo and
all three narrow-scope snapshots remain available. The missing staffing link remains a question
for an actual operational review, rather than evidence that staffing has no impact.

This demonstrates explainable traversal and revision handling, not independent issue discovery.
All analytical grades remain unset. See `discovery-summary.json` for complete input and result IDs.
'''
    with (output / 'WALKTHROUGH.md').open('a', encoding='utf-8') as file:
        file.write(explanation)
    return result | dict(discovery=summary)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Prepare a fictional offline demo with explicitly unconfirmed placeholder positions')
    parser.add_argument('--out', type=Path, default=None)
    parser.add_argument('--discovery', action='store_true', help='Add a narrow-scope handoff demonstration and scripted correction')
    args = parser.parse_args(argv)
    try:
        output = args.out or Path('local/demos') / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        result = build_discovery_demo(output) if args.discovery else build_demo(output)
        print(f'Fictional demo saved to {output}; run {result["run_id"]}. See WALKTHROUGH.md for startup and presentation steps.')
        return 0
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f'Error: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
