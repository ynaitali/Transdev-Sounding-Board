"""Assessment-only models and storage. This module never supplies input to generation."""
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import re
import secrets
from typing import Literal
from pydantic import Field, model_validator
from .models import Model, Text, Scenario
from .reasoning import fingerprint
from .store import Store

class RubricIssue(Model):
    id: Text
    description: Text
    critical: bool = False
    basis: Literal['provisional_assumption', 'source_reference', 'reviewer_input'] = 'provisional_assumption'
    reference: str = ''

    @model_validator(mode='after')
    def source_details(self):
        if self.basis == 'source_reference' and not self.reference.strip():
            raise ValueError('Source-based criteria require a reference; the application does not verify that reference')
        return self

class CaseRubric(Model):
    scenario_id: Text
    issues: list[RubricIssue] = Field(min_length=1)
    authored_by: Text
    status: Literal['provisional', 'reviewed'] = 'provisional'
    reviewed_by: str = ''
    review_note: str = ''

    @model_validator(mode='after')
    def valid_rubric(self):
        if len({issue.id for issue in self.issues}) != len(self.issues):
            raise ValueError('Checklist issue identifiers must be unique within a case')
        if len({issue.description.strip().casefold() for issue in self.issues}) != len(self.issues):
            raise ValueError('Duplicate checklist issues would inflate coverage counts')
        if self.status == 'reviewed' and (not self.reviewed_by.strip() or not self.review_note.strip()):
            raise ValueError('A reviewed checklist needs a reviewer name and review note')
        return self

class ReviewFinding(Model):
    id: Text
    consequence: Text
    explanation: Text
    open_questions: list[Text] = Field(min_length=1)
    validation_action: Text

class Candidate(Model):
    """Safe presentation object: no model, method, origin, prompt or runtime fields."""
    id: Text
    label: Text
    scenario: Scenario
    status: Literal['completed', 'rejected_or_failed', 'pending']
    findings: list[ReviewFinding]

class CandidateIdentity(Model):
    source_id: Text
    method: Text
    model: Text
    model_revision: Text
    settings: dict
    prompt_version: Text

class ReviewPacket(Model):
    id: Text
    name: Text
    created_at: Text
    rubric_version: Text
    rubrics: list[CaseRubric]
    candidates: list[Candidate]
    identities: dict[str, CandidateIdentity]
    sources: dict[str, dict]
    comparability_notes: list[Text]

class CoverageJudgment(Model):
    issue_id: Text
    judgment: Literal['not_reviewed', 'covered', 'partial', 'missing'] = 'not_reviewed'
    finding_ids: list[Text] = []
    rationale: str = ''

class FindingJudgment(Model):
    finding_id: Text
    relevance: Literal['not_reviewed', 'useful', 'irrelevant', 'unclear'] = 'not_reviewed'
    qualification: Literal['not_reviewed', 'appropriately_qualified', 'asserted_without_support', 'unclear'] = 'not_reviewed'
    contribution: Literal['not_reviewed', 'adds_actionable_question', 'repeats_other_finding', 'not_actionable', 'unclear'] = 'not_reviewed'
    duplicate_of: Text | None = None
    rationale: str = ''

class Assessment(Model):
    packet_id: Text
    candidate_id: Text
    rubric_version: Text
    reviewer: Text
    reviewer_role: Literal['developer', 'domain_reviewer', 'other'] = 'developer'
    independence: Literal['involved_in_development', 'not_involved_declared', 'unspecified'] = 'involved_in_development'
    status: Literal['draft', 'complete'] = 'draft'
    coverage: list[CoverageJudgment]
    findings: list[FindingJudgment]
    notes: str = ''
    was_unblinded: bool = False

    @model_validator(mode='after')
    def independence_declaration(self):
        if self.reviewer_role == 'developer' and self.independence == 'not_involved_declared':
            raise ValueError('A developer review cannot be declared independent of development')
        return self


def repeated_consequence_text(candidate: Candidate) -> list[list[str]]:
    """Wording diagnostic only; never a substitute for semantic judgments."""
    groups={}
    for finding in candidate.findings:
        normalized=' '.join(re.findall(r'\w+',finding.consequence.casefold()))
        if normalized:
            groups.setdefault(normalized,[]).append(finding.id)
    return [keys for keys in groups.values() if len(keys)>1]


def load_comparison(path: Path) -> dict:
    if path.stat().st_size > 12_000_000:
        raise ValueError('Comparison file exceeds the 12 MB import limit')
    value = json.loads(path.read_text())
    if not isinstance(value, dict) or not isinstance(value.get('cases'), list):
        raise ValueError('Expected a comparison JSON object with cases')
    return value


def prepare_packet(name: str, comparisons: list[dict], rubrics: list[CaseRubric], *, seed: int | None = None) -> ReviewPacket:
    """Freeze results and assessment criteria after generation; labels are shuffled per case."""
    if not comparisons:
        raise ValueError('Select at least one completed comparison file')
    rubrics = [CaseRubric.model_validate(r.model_dump()) for r in rubrics]
    if len({r.scenario_id for r in rubrics}) != len(rubrics):
        raise ValueError('Duplicate case checklists')
    rubric_map = {r.scenario_id: r for r in rubrics}
    sources, cases = {}, {}
    for comparison in comparisons:
        if not isinstance(comparison, dict) or not isinstance(comparison.get('cases'), list) or not comparison['cases']:
            raise ValueError('Comparison input must contain a cases list')
        source_id = fingerprint(comparison)
        if source_id in sources:
            raise ValueError('The same comparison was selected twice')
        sources[source_id] = comparison
        seen = set()
        for case in comparison['cases']:
            if not isinstance(case, dict):
                raise ValueError('Each comparison case must be an object')
            scenario = Scenario.model_validate(case.get('scenario'))
            if scenario.id in seen:
                raise ValueError('A comparison contains duplicate scenario identifiers')
            seen.add(scenario.id)
            if scenario.id not in rubric_map:
                raise ValueError(f'No checklist supplied for {scenario.id}')
            if scenario.id in cases and cases[scenario.id][0] != scenario:
                raise ValueError(f'Inputs differ for {scenario.id}; do not present them as the same case')
            if not isinstance(case.get('methods'), dict) or not case['methods']:
                raise ValueError('Each case must contain method results')
            scenario_cases = cases.setdefault(scenario.id, (scenario, []))[1]
            for method, result in case['methods'].items():
                if not isinstance(result, dict):
                    raise ValueError('Each method result must be an object')
                if result.get('status') not in {'completed', 'rejected_or_failed'}:
                    raise ValueError('Wait for the comparison to finish before preparing a frozen review')
                findings = []
                if result['status'] == 'completed':
                    if not isinstance(result.get('findings'), list):
                        raise ValueError('Completed results must include a findings list, even when empty')
                    for index, item in enumerate(result['findings'], 1):
                        if not isinstance(item, dict):
                            raise ValueError('A finding must be an object')
                        findings.append(ReviewFinding(id=f'Q{index:02}', consequence=item.get('consequence'),
                            explanation=item.get('explanation'), open_questions=item.get('open_questions'), validation_action=item.get('validation_action')))
                generations = result.get('generations', [])
                if not isinstance(generations, list) or any(not isinstance(g, dict) for g in generations):
                    raise ValueError('Generation records must be a list of objects')
                generation = generations[0] if generations else {}
                conditions = comparison.get('conditions', {})
                if not isinstance(conditions, dict):
                    raise ValueError('Comparison conditions must be an object')
                identity = CandidateIdentity(source_id=source_id, method=method, model=generation.get('model') or conditions.get('model') or 'unreported',
                    model_revision=generation.get('model_revision') or 'unreported', settings=generation.get('settings', {}),
                    prompt_version=generation.get('prompt_version') or 'unreported')
                scenario_cases.append((findings, result['status'], identity))
    if set(rubric_map) != set(cases):
        raise ValueError('Provide checklists for exactly the cases in the selected comparison files')
    rng = random.Random(seed if seed is not None else secrets.randbits(64))
    candidates, identities, notes = [], {}, []
    for case_index, (case_id, (scenario, rows)) in enumerate(cases.items(), 1):
        rng.shuffle(rows)
        signatures = set()
        for index, (findings, status, identity) in enumerate(rows, 1):
            key = f'C{case_index:02}-R{index:02}'
            candidates.append(Candidate(id=key, label=f'Review {index:02}', scenario=scenario, status=status, findings=findings))
            identities[key] = identity
            comparable = {k: v for k, v in identity.settings.items() if k != 'keep_alive'}
            signatures.add(json.dumps(dict(settings=comparable, prompt=identity.prompt_version), sort_keys=True))
        if len(signatures) > 1:
            notes.append(f'{scenario.name}: recorded prompt versions/settings differ or are missing. Treat quality comparisons as exploratory.')
    notes += ['Method labels are concealed, but wording and output length may reveal methodology; this is not guaranteed double-blind evaluation.',
              'Checklist review and assessor independence are self-declared, not authenticated or independently verified.']
    payload = dict(name=name, created_at=datetime.now(timezone.utc).isoformat(),
        rubric_version=fingerprint(dict(rubrics=[r.model_dump() for r in rubrics])), rubrics=rubrics, candidates=candidates,
        identities=identities, sources=sources, comparability_notes=notes)
    packet=ReviewPacket(id='pending', **payload)
    packet.id=fingerprint(packet.model_dump(exclude={'id'}))
    return packet


def validate_assessment(packet: ReviewPacket, assessment: Assessment):
    if assessment.packet_id != packet.id or assessment.rubric_version != packet.rubric_version:
        raise ValueError('Assessment does not match the frozen packet/checklist version')
    candidate = next((c for c in packet.candidates if c.id == assessment.candidate_id), None)
    if candidate is None:
        raise ValueError('Unknown review candidate')
    if candidate.status != 'completed':
        raise ValueError('A failed generation has no accepted output to score; it remains a separate availability failure')
    rubric = next(r for r in packet.rubrics if r.scenario_id == candidate.scenario.id)
    issue_ids, finding_ids = {i.id for i in rubric.issues}, {f.id for f in candidate.findings}
    for values, expected, field in [(assessment.coverage, issue_ids, 'issue_id'), (assessment.findings, finding_ids, 'finding_id')]:
        keys = [getattr(value, field) for value in values]
        if len(keys) != len(set(keys)) or set(keys) - expected:
            raise ValueError('Duplicate or unknown assessment references')
        if assessment.status == 'complete' and set(keys) != expected:
            raise ValueError('Complete the checklist and judge every finding before completing this assessment')
    for row in assessment.coverage:
        if len(row.finding_ids) != len(set(row.finding_ids)) or set(row.finding_ids) - finding_ids:
            raise ValueError('Coverage references must identify findings in this output')
        if row.judgment in {'missing', 'not_reviewed'} and row.finding_ids:
            raise ValueError('A missing/unreviewed issue cannot cite supporting findings')
        if assessment.status == 'complete':
            if row.judgment == 'not_reviewed' or not row.rationale.strip():
                raise ValueError('Every completed coverage judgment needs a decision and explanation')
            if row.judgment in {'covered', 'partial'} and not row.finding_ids:
                raise ValueError('Covered/partial issues require a finding reference')
    duplicates = {}
    for row in assessment.findings:
        if row.duplicate_of is not None:
            if row.contribution != 'repeats_other_finding' or row.duplicate_of not in finding_ids or row.duplicate_of == row.finding_id:
                raise ValueError('A repeated finding must reference another finding in this output')
            duplicates[row.finding_id] = row.duplicate_of
        if assessment.status == 'complete':
            if 'not_reviewed' in {row.relevance, row.qualification, row.contribution} or not row.rationale.strip():
                raise ValueError('Every completed finding judgment needs all decisions and an explanation')
            if row.contribution == 'repeats_other_finding' and row.duplicate_of is None:
                raise ValueError('Identify the earlier finding that is repeated')
    for key in duplicates:
        visited = {key}
        following = duplicates[key]
        while following in duplicates:
            if following in visited:
                raise ValueError('Duplicate-finding references cannot form a cycle')
            visited.add(following)
            following = duplicates[following]


def assessment_counts(packet: ReviewPacket, assessment: Assessment) -> dict | None:
    validate_assessment(packet, assessment)
    if assessment.status != 'complete':
        return None
    candidate = next(c for c in packet.candidates if c.id == assessment.candidate_id)
    rubric = next(r for r in packet.rubrics if r.scenario_id == candidate.scenario.id)
    missing = {row.issue_id for row in assessment.coverage if row.judgment == 'missing'}
    unresolved = {row.issue_id for row in assessment.coverage if row.judgment != 'covered'}
    return dict(covered=sum(row.judgment == 'covered' for row in assessment.coverage),
        partial=sum(row.judgment == 'partial' for row in assessment.coverage), missing=len(missing),
        critical_misses=[i.description for i in rubric.issues if i.critical and i.id in missing],
        critical_unresolved=[i.description for i in rubric.issues if i.critical and i.id in unresolved],
        useful=sum(row.relevance == 'useful' for row in assessment.findings),
        irrelevant=sum(row.relevance == 'irrelevant' for row in assessment.findings),
        unsupported_assertions=sum(row.qualification == 'asserted_without_support' for row in assessment.findings),
        repeated_findings=sum(row.contribution == 'repeats_other_finding' for row in assessment.findings),
        unclear_findings=sum('unclear' in {row.relevance, row.qualification, row.contribution} for row in assessment.findings))

class AssessmentStore:
    def __init__(self, store: Store):
        self.store = store
        with store.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS evaluation_packets (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
            db.execute('''CREATE TABLE IF NOT EXISTS evaluation_assessments (
                sequence INTEGER PRIMARY KEY, packet_id TEXT NOT NULL REFERENCES evaluation_packets(id),
                candidate_id TEXT NOT NULL, reviewer TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, payload TEXT NOT NULL)''')
            db.execute('''CREATE TABLE IF NOT EXISTS evaluation_unblinding (
                packet_id TEXT PRIMARY KEY REFERENCES evaluation_packets(id), actor TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')

    def save_packet(self, packet: ReviewPacket):
        with self.store.connect() as db:
            db.execute('INSERT OR IGNORE INTO evaluation_packets VALUES (?,?)', (packet.id, packet.model_dump_json()))

    def load(self, packet_id: str) -> ReviewPacket:
        with self.store.connect() as db:
            row = db.execute('SELECT payload FROM evaluation_packets WHERE id=?', (packet_id,)).fetchone()
        if row is None:
            raise ValueError('Evaluation packet not found')
        return ReviewPacket.model_validate_json(row[0])

    def list_packets(self) -> list[dict]:
        with self.store.connect() as db:
            rows = db.execute('SELECT id,payload FROM evaluation_packets ORDER BY rowid DESC').fetchall()
        return [dict(id=key, name=ReviewPacket.model_validate_json(payload).name) for key,payload in rows]

    def candidates(self, packet_id: str) -> list[Candidate]:
        return self.load(packet_id).candidates

    def unblinding(self, packet_id: str) -> dict | None:
        self.load(packet_id)
        with self.store.connect() as db:
            row = db.execute('SELECT actor,created_at FROM evaluation_unblinding WHERE packet_id=?', (packet_id,)).fetchone()
        return dict(actor=row[0], created_at=row[1]) if row else None

    def reveal(self, packet_id: str, actor: str):
        if not actor.strip():
            raise ValueError('Record your name before revealing identities')
        self.load(packet_id)
        with self.store.connect() as db:
            db.execute('INSERT OR IGNORE INTO evaluation_unblinding(packet_id,actor) VALUES (?,?)', (packet_id,actor.strip()))

    def save_assessment(self, assessment: Assessment) -> int:
        assessment = Assessment.model_validate(assessment.model_dump())
        packet = self.load(assessment.packet_id)
        validate_assessment(packet, assessment)
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            assessment.was_unblinded = db.execute('SELECT 1 FROM evaluation_unblinding WHERE packet_id=?', (packet.id,)).fetchone() is not None
            cursor = db.execute('INSERT INTO evaluation_assessments(packet_id,candidate_id,reviewer,payload) VALUES (?,?,?,?)',
                (packet.id, assessment.candidate_id, assessment.reviewer.strip(), assessment.model_dump_json()))
            return cursor.lastrowid

    def history(self, packet_id: str) -> list[dict]:
        self.load(packet_id)
        with self.store.connect() as db:
            rows=db.execute('SELECT sequence,created_at,payload FROM evaluation_assessments WHERE packet_id=? ORDER BY sequence', (packet_id,)).fetchall()
        return [dict(sequence=row[0],created_at=row[1],assessment=Assessment.model_validate_json(row[2])) for row in rows]

    def latest(self, packet_id: str) -> list[Assessment]:
        result={}
        for row in self.history(packet_id):
            assessment=row['assessment']
            result[(assessment.candidate_id,assessment.reviewer.strip().casefold())]=assessment
        return list(result.values())

    def export_review(self, packet_id: str, *, include_identities: bool = False) -> dict:
        packet=self.load(packet_id)
        if include_identities and self.unblinding(packet_id) is None:
            raise ValueError('Reveal identities explicitly before exporting the source audit')
        public=dict(id=packet.id,name=packet.name,rubric_version=packet.rubric_version,
            rubrics=[r.model_dump() for r in packet.rubrics],candidates=[c.model_dump() for c in packet.candidates],
            comparability_notes=packet.comparability_notes)
        return dict(packet=packet.model_dump() if include_identities else public,
            identities_revealed=self.unblinding(packet_id),
            history=[dict(sequence=row['sequence'],created_at=row['created_at'],assessment=row['assessment'].model_dump())
                     for row in self.history(packet_id)])

    def report(self, packet_id: str) -> dict:
        packet=self.load(packet_id)
        revealed=self.unblinding(packet_id)
        rows=[]
        for assessment in self.latest(packet_id):
            candidate=next(c for c in packet.candidates if c.id==assessment.candidate_id)
            row=dict(candidate_id=candidate.id,label=candidate.label,scenario=candidate.scenario.name,
                reviewer=assessment.reviewer,reviewer_role=assessment.reviewer_role,independence=assessment.independence,
                status=assessment.status,was_unblinded=assessment.was_unblinded,
                counts=assessment_counts(packet,assessment))
            if revealed:
                row['identity']=packet.identities[candidate.id].model_dump()
            rows.append(row)
        disagreements=[]
        complete=[a for a in self.latest(packet_id) if a.status=='complete']
        for candidate in packet.candidates:
            rubric=next(r for r in packet.rubrics if r.scenario_id==candidate.scenario.id)
            for issue in rubric.issues:
                judgments=[dict(reviewer=a.reviewer,judgment=next(v.judgment for v in a.coverage if v.issue_id==issue.id))
                           for a in complete if a.candidate_id==candidate.id]
                if len({j['judgment'] for j in judgments})>1:
                    disagreements.append(dict(candidate_id=candidate.id,issue=issue.description,judgments=judgments))
        return dict(packet_id=packet.id,name=packet.name,rubric_version=packet.rubric_version,
            caveat='Reviewer judgments against a frozen checklist, not independently verified accuracy or outcome predictions.',
            comparability_notes=packet.comparability_notes,identities_revealed=revealed,
            candidates=len(packet.candidates),failed_outputs=sum(c.status!='completed' for c in packet.candidates),
            exact_text_repeats=[dict(candidate_id=c.id,finding_groups=repeated_consequence_text(c))
                                for c in packet.candidates if repeated_consequence_text(c)],
            completed_assessments=sum(row['status']=='complete' for row in rows),
            candidates_without_complete_review=sum(not any(row['candidate_id']==c.id and row['status']=='complete' for row in rows) for c in packet.candidates if c.status=='completed'),
            rubric_statuses=[dict(scenario_id=r.scenario_id,status=r.status,authored_by=r.authored_by,reviewed_by=r.reviewed_by) for r in packet.rubrics],
            disagreements=disagreements,rows=rows)
