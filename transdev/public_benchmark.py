"""Explicit offline preparation of the public ZHN development case.

Downloaded PDFs are supplied by the developer, never fetched from imported references.
This preparation utility is separate from the product's text-only evidence importer.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Literal
from pydantic import Field, model_validator

from .assessment import AssessmentStore, CaseRubric, prepare_packet
from .engine import analyze
from .evidence import EvidenceStore, SourceInput
from .evidence_evaluation import SearchProbe, prepare_evidence_packet
from .models import Model, Text, Organization, Scenario, Responsibility, EvidenceSource
from .registry import changes, coverage
from .reports import markdown
from .store import Store

ROOT = Path(__file__).resolve().parents[1]


class ProposalReference(Model):
    source_id: Text
    location: Text


class ResponsibilityProposal(Model):
    responsibility: Responsibility
    rationale: Text
    references: list[ProposalReference] = Field(min_length=1)


class CandidateRegistryProposal(Model):
    status: Literal['provisional']
    basis: Literal['developer_assumption']
    authored_by: Text
    responsibilities: list[ResponsibilityProposal] = Field(min_length=1)

    @model_validator(mode='after')
    def unique_responsibilities(self):
        identifiers = [p.responsibility.id for p in self.responsibilities]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError('Duplicate proposed responsibilities')
        return self


def candidate_registry(base: Organization, proposal: CandidateRegistryProposal, catalog: dict) -> Organization:
    """Append ownerless assumptions to a copy; never apply them to a live registry."""
    proposal = CandidateRegistryProposal.model_validate(proposal.model_dump())
    source_map = {s['id']: s for s in catalog['sources']}
    raw = base.model_dump()
    for item in proposal.responsibilities:
        responsibility = item.responsibility
        if responsibility.id in {r['id'] for r in raw['responsibilities']}:
            raise ValueError('Candidate proposals cannot replace an existing responsibility')
        if not responsibility.name.startswith('Provisional: '):
            raise ValueError('Candidate responsibility names must start with Provisional: ')
        if any(ref.source_id not in source_map for ref in item.references):
            raise ValueError('Unknown public source reference in candidate proposal')
        raw['responsibilities'].append(responsibility.model_dump())
        raw['sources'].append(EvidenceSource(id=f'proposal-{responsibility.id}',
            name=f'Unreviewed proposal: {responsibility.name}', provenance='user_assumption',
            description=item.rationale + ' References (not verification): ' + '; '.join(
                source_map[ref.source_id]['url'] + ' — ' + ref.location for ref in item.references)).model_dump())
    raw['name'] = base.name + ' · provisional candidate registry'
    return Organization.model_validate(raw)


def extract_pdf(path: Path) -> tuple[str, str]:
    """Extract a stable local byte copy; page labels are added, not original wording."""
    payload = path.read_bytes()
    executable = shutil.which('pdftotext')
    if executable is None:
        raise ValueError('Public case preparation requires the local pdftotext utility')
    if not payload.startswith(b'%PDF-') or len(payload) > 20_000_000:
        raise ValueError('Expected a local PDF smaller than 20 MB')
    with tempfile.TemporaryDirectory() as temporary:
        frozen = Path(temporary) / 'source.pdf'
        frozen.write_bytes(payload)
        result = subprocess.run([executable, '-layout', '-enc', 'UTF-8', str(frozen), '-'],
                                capture_output=True, check=True, timeout=30)
    pages = result.stdout.decode('utf-8').split('\f')
    if pages and not pages[-1].strip():
        pages.pop()
    body = '\n\n'.join(f'[PDF page {number}; marker added during extraction]\n{text.strip()}'
                         for number, text in enumerate(pages, 1))
    return body, hashlib.sha256(payload).hexdigest()


def build_public_case(output: Path, source_directory: Path, *, root: Path = ROOT,
                      candidate_proposal: Path | None = None) -> dict:
    """Generate with the illustrative registry and an optional explicit candidate copy.

    A new output directory is required. Earlier runs and the normal workbench database
    are never overwritten. No provider or network service is called.
    """
    if output.exists():
        raise ValueError('Choose a new output directory to preserve previous work')
    scenario = Scenario.model_validate_json((root / 'data/evaluation_cases/zhn/scenario.json').read_text())
    organization = Organization.model_validate_json((root / 'data/personas/roles.json').read_text())
    run = analyze(organization, scenario)

    # Baseline generation is complete. A candidate may use explicit proposal fields
    # and reference metadata, but neither run receives source bodies or criteria.
    catalog = json.loads((root / 'docs/public_cases/sources.json').read_text())
    proposal = None
    candidate = None
    if candidate_proposal is not None:
        proposal = CandidateRegistryProposal.model_validate_json(candidate_proposal.read_text())
        candidate = analyze(candidate_registry(organization, proposal, catalog), scenario)
    # Neither run receives the assessment checklist or source documents.
    rubric = CaseRubric.model_validate_json((root / 'docs/public_cases/zhn_rubric.json').read_text())
    inputs, provenance = [], []
    for entry in catalog['sources']:
        if 'pdf' in entry:
            body, pdf_hash = extract_pdf(source_directory / entry['pdf'])
            representation = 'Local PDF text extraction; page markers added; layout may be imperfect'
        else:
            body, pdf_hash = entry['summary'], None
            representation = 'Developer paraphrase; not original source wording or an exact quotation'
        source = SourceInput(title=f"{entry['title']} [{entry['role']}]", document_date=entry['document_date'],
            provenance='public_reference', reference=entry['url'], imported_by='AI-assisted developer preparation', body=body)
        inputs.append(source)
        provenance.append(dict(source_key=entry['id'], url=entry['url'], role=entry['role'],
            representation=representation, limitation=entry['note'], pdf_sha256=pdf_hash,
            document_date=entry['document_date']))

    # Validate extraction and checklist before creating the persistent artifact directory.
    comparison = dict(protocol_version='public-development-rules-0.1',
        caveat='One offline rule output using an unchanged illustrative registry; not a model comparison or independent validation.',
        cases=[dict(scenario=scenario.model_dump(), methods=dict(offline_rules=dict(status='completed',
                    findings=[f.model_dump() for f in run.findings], generations=[])))])
    if candidate is not None:
        comparison['cases'][0]['methods']['candidate_registry'] = dict(status='completed',
            findings=[f.model_dump() for f in candidate.findings], generations=[])
        comparison['caveat'] = ('Same scenario and engine, different registry context. Candidate responsibilities are '
            'unreviewed developer assumptions tailored during development; this is not held-out accuracy or a model comparison.')
    packet = prepare_packet('Public development case · ZHN electric depots', [comparison], [rubric], seed=42)
    if candidate is not None:
        packet.comparability_notes.append(comparison['caveat'])
    output.mkdir(parents=True, exist_ok=False)
    store = Store(str(output / 'analyses.sqlite3'))
    store.save(run)
    if candidate is not None:
        store.save(candidate)
    evidence = EvidenceStore(store)
    for source, record in zip(inputs, provenance):
        document = evidence.import_source(source, organization)
        record.update(version_id=document.id, content_sha256=document.content_sha256)
    assessments = AssessmentStore(store)
    assessments.save_packet(packet)
    frozen = prepare_evidence_packet(store, run.id, [SearchProbe(query=q) for q in
        ['stallingen netaansluiting', 'chauffeurs personeel', 'vergunning verantwoordelijkheden',
         'incident brandweer bergers', 'batterijpakketten vermogen', 'Connexxion', 'NDOV']],
        prepared_by='AI-assisted developer preparation')
    report = dict(status='development_only_ungraded', created_at=datetime.now(timezone.utc).isoformat(),
        analysis_id=run.id, assessment_packet_id=packet.id, evidence_snapshot_sha256=frozen['snapshot_sha256'],
        organization='Unchanged illustrative transport operator; not actual Qbuzz or Transdev organization',
        source_provenance=provenance, unmatched_tags=run.unmatched_tags,
        selected_stakeholders=[s.persona_id for s in run.selections],
        search_result_counts=[dict(query=s['probe']['query'], matches=len(s['matches'])) for s in frozen['snapshot']['searches']],
        quality_judgments=None, independent_validation='pending',
        limitation='Sources and retrospective issues were inspected during development. No held-out claim, inferred ownership, semantic support score or operational outcome verification.')
    records = {'analysis': run.model_dump(), 'comparison': comparison, 'evidence-review': frozen,
               'assessment-review': assessments.export_review(packet.id), 'preparation': report}
    if candidate is not None:
        pinned_sources = {p['source_key']: p for p in provenance}
        report['candidate_registry'] = dict(status=proposal.status, basis=proposal.basis,
            analysis_id=candidate.id, unmatched_tags=candidate.unmatched_tags,
            responsibilities_without_owners=candidate.uncovered_responsibilities,
            changes=changes(organization, candidate.organization), owner_questions=coverage(candidate.organization),
            quality_judgments=None,
            caveat='Matching the added tags is expected by construction. Missing owners remain; useful coverage is ungraded.',
            references=[dict(responsibility_id=p.responsibility.id, rationale=p.rationale,
                sources=[dict(**ref.model_dump(), version_id=pinned_sources[ref.source_id]['version_id'],
                              content_sha256=pinned_sources[ref.source_id]['content_sha256'],
                              representation=pinned_sources[ref.source_id]['representation']) for ref in p.references])
                        for p in proposal.responsibilities])
        records.update({'candidate-analysis': candidate.model_dump(),
                        'candidate-organization': candidate.organization.model_dump(),
                        'candidate-proposal': proposal.model_dump()})
        records['candidate-evidence-review'] = prepare_evidence_packet(store, candidate.id,
            [SearchProbe.model_validate(s['probe']) for s in frozen['snapshot']['searches']],
            prepared_by='AI-assisted developer preparation')
        (output / 'candidate-analysis.md').write_text(markdown(candidate, [], evidence.bundle(candidate.id)), encoding='utf-8')
        notes = ['# Provisional responsibility comparison', '',
            comparison['caveat'], '',
            'Owners remain unassigned. Questions and source applicability await human review. No quality grades are set.', '',
            'Baseline unmatched tags: ' + ', '.join(run.unmatched_tags),
            'Candidate unmatched tags: ' + (', '.join(candidate.unmatched_tags) or 'none (expected from the supplied tags)'),
            'Candidate responsibilities without owners: ' + ', '.join(candidate.uncovered_responsibilities), '']
        for item in proposal.responsibilities:
            notes += ['## ' + item.responsibility.name, '', item.responsibility.question, '',
                      'Owner: unassigned. Basis: unreviewed developer assumption.', '', item.rationale, '']
            notes += [f'- Reference: {ref.source_id}, {ref.location}' for ref in item.references]
            notes += ['']
        (output / 'registry-comparison.md').write_text('\n'.join(notes), encoding='utf-8')
    for name, value in records.items():
        with (output / f'{name}.json').open('x', encoding='utf-8') as file:
            file.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    (output / 'analysis.md').write_text(markdown(run, [], evidence.bundle(run.id)), encoding='utf-8')
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description='Prepare the public ZHN development case offline; no scoring or model calls')
    parser.add_argument('--source-dir', required=True, type=Path, help='Local zhn-evaluation.pdf and nipv-incidentmanagement.pdf')
    parser.add_argument('--out', type=Path, default=None)
    parser.add_argument('--candidate-proposal', type=Path, help='Explicit unreviewed ownerless responsibility proposals; never applied to the live registry')
    args = parser.parse_args(argv)
    try:
        output = args.out or Path('local/public-benchmarks') / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        result = build_public_case(output, args.source_dir, candidate_proposal=args.candidate_proposal)
        print(f'Public development case saved to {output}; analysis {result["analysis_id"]}; quality judgments unset.')
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f'Error: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
