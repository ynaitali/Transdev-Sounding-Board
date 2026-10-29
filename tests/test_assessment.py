from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from transdev.assessment import (CaseRubric, RubricIssue, Assessment, CoverageJudgment,
    FindingJudgment, AssessmentStore, prepare_packet, assessment_counts)
from transdev.store import Store


def sample_comparison(model='small-test-model'):
    finding=dict(consequence='Parts may be inaccessible during a night shift.', explanation='Access arrangements are unspecified.',
        open_questions=['Who can release a critical part at night?'],validation_action='Ask the workshop owner to test access.')
    return dict(protocol_version='comparison-0.1',cases=[dict(scenario=dict(id='parts',name='Parts access',
        description='Introduce unattended parts lockers.',impact_tags=['hardware']),methods={
        method:dict(status='completed',findings=[finding,dict(finding,consequence='Returns could be counted incorrectly.')],
            generations=[dict(model=model,model_revision='test-digest',settings=dict(temperature=0,seed=42),prompt_version='test-v1')])
        for method in ['generic','structured']})])


def sample_rubric():
    return CaseRubric(scenario_id='parts',authored_by='Test preparer',issues=[
        RubricIssue(id='access',description='Night-shift access'),
        RubricIssue(id='critical',description='Critical-part availability',critical=True)])


def sample_assessment(packet,reviewer='Test reviewer',status='complete'):
    candidate=packet.candidates[0]
    return Assessment(packet_id=packet.id,candidate_id=candidate.id,rubric_version=packet.rubric_version,
        reviewer=reviewer,status=status,
        coverage=[CoverageJudgment(issue_id='access',judgment='covered',finding_ids=['Q01'],rationale='The first question asks about access.'),
                  CoverageJudgment(issue_id='critical',judgment='missing',rationale='No question addresses critical-part availability.')],
        findings=[FindingJudgment(finding_id='Q01',relevance='useful',qualification='appropriately_qualified',contribution='adds_actionable_question',rationale='A concrete owner can test this.'),
                  FindingJudgment(finding_id='Q02',relevance='unclear',qualification='asserted_without_support',contribution='repeats_other_finding',duplicate_of='Q01',rationale='Reviewer flags a repeated concern for this test.')])

class AssessmentTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.store=Store(f'{self.temp.name}/assessments.sqlite3');self.lab=AssessmentStore(self.store)
        self.packet=prepare_packet('Fixture assessment',[sample_comparison()],[sample_rubric()],seed=3)
        self.lab.save_packet(self.packet)

    def test_presentation_hides_identity_and_keeps_frozen_candidates_stable(self):
        payload=json.dumps([c.model_dump() for c in self.lab.candidates(self.packet.id)])
        for value in ['small-test-model','test-digest','generic','structured','origin','settings']:
            self.assertNotIn(value,payload)
        self.assertEqual(AssessmentStore(Store(self.store.path)).load(self.packet.id),self.packet)
        altered=deepcopy(self.packet);altered.rubrics[0].issues[0].description='Changed later'
        self.assertNotEqual(self.lab.load(self.packet.id),altered)

    def test_incomplete_reviews_do_not_produce_zero_or_quality_scores(self):
        assessment=Assessment(packet_id=self.packet.id,candidate_id=self.packet.candidates[0].id,
            rubric_version=self.packet.rubric_version,reviewer='Tester',coverage=[],findings=[])
        self.lab.save_assessment(assessment)
        report=self.lab.report(self.packet.id)
        self.assertIsNone(report['rows'][0]['counts']);self.assertEqual(report['completed_assessments'],0)
        self.assertEqual(report['candidates_without_complete_review'],2)
        self.assertIsNone(assessment_counts(self.packet,assessment))
        raw=assessment.model_dump()|dict(status='complete')
        with self.assertRaises(ValueError):self.lab.save_assessment(Assessment.model_validate(raw))

    def test_complete_counts_explain_misses_repeats_and_unsupported_assertions(self):
        assessment=sample_assessment(self.packet);self.lab.save_assessment(assessment)
        counts=self.lab.report(self.packet.id)['rows'][0]['counts']
        self.assertEqual(counts['covered'],1);self.assertEqual(counts['missing'],1)
        self.assertEqual(counts['critical_unresolved'],['Critical-part availability'])
        self.assertEqual(counts['unsupported_assertions'],1);self.assertEqual(counts['repeated_findings'],1)
        self.assertNotIn('accuracy',counts)

    def test_covered_issues_require_real_output_references_and_rationale(self):
        for field,value in [('finding_ids',[]),('finding_ids',['invented']),('rationale','')]:
            assessment=sample_assessment(self.packet)
            setattr(assessment.coverage[0],field,value)
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):self.lab.save_assessment(assessment)
        assessment=sample_assessment(self.packet);assessment.coverage[1].finding_ids=['Q01']
        with self.assertRaises(ValueError):self.lab.save_assessment(assessment)

    def test_duplicate_and_unknown_judgments_are_rejected(self):
        for kind in ['coverage','findings']:
            assessment=sample_assessment(self.packet)
            getattr(assessment,kind).append(getattr(assessment,kind)[0])
            with self.subTest(kind=kind),self.assertRaises(ValueError):self.lab.save_assessment(assessment)
        assessment=sample_assessment(self.packet);assessment.findings[0].finding_id='outside'
        with self.assertRaises(ValueError):self.lab.save_assessment(assessment)

    def test_duplicate_chains_cannot_reference_self_or_form_cycles(self):
        assessment=sample_assessment(self.packet);assessment.findings[1].duplicate_of='Q02'
        with self.assertRaises(ValueError):self.lab.save_assessment(assessment)
        assessment=sample_assessment(self.packet)
        assessment.findings[0].contribution='repeats_other_finding';assessment.findings[0].duplicate_of='Q02'
        with self.assertRaises(ValueError):self.lab.save_assessment(assessment)

    def test_reveal_is_logged_and_cannot_be_hidden_by_caller(self):
        before=sample_assessment(self.packet);before.was_unblinded=True
        self.lab.save_assessment(before)
        self.assertFalse(self.lab.latest(self.packet.id)[0].was_unblinded)
        self.assertNotIn('identity',self.lab.report(self.packet.id)['rows'][0])
        with self.assertRaises(ValueError):self.lab.reveal(self.packet.id,' ')
        self.lab.reveal(self.packet.id,'Test revealer')
        after=sample_assessment(self.packet);self.lab.save_assessment(after)
        self.assertTrue(self.lab.latest(self.packet.id)[0].was_unblinded)
        self.assertEqual(len(self.lab.history(self.packet.id)),2)
        self.assertIn('identity',self.lab.report(self.packet.id)['rows'][0])
        self.assertFalse(self.lab.history(self.packet.id)[0]['assessment'].was_unblinded)
        self.lab.reveal(self.packet.id,'Someone else')
        self.assertEqual(self.lab.unblinding(self.packet.id)['actor'],'Test revealer')

    def test_developer_review_cannot_claim_independence(self):
        assessment=sample_assessment(self.packet).model_dump()|dict(independence='not_involved_declared')
        with self.assertRaises(ValueError):Assessment.model_validate(assessment)
        assessment['reviewer_role']='domain_reviewer'
        accepted=Assessment.model_validate(assessment);self.lab.save_assessment(accepted)
        self.assertIn('self-declared',' '.join(self.packet.comparability_notes))

    def test_review_revisions_and_disagreement_remain_visible(self):
        first=sample_assessment(self.packet,reviewer='First reviewer');self.lab.save_assessment(first)
        second=sample_assessment(self.packet,reviewer='Second reviewer')
        second.coverage[0].judgment='partial';self.lab.save_assessment(second)
        self.assertEqual(len(self.lab.report(self.packet.id)['disagreements']),1)
        second.status='draft';self.lab.save_assessment(second)
        self.assertEqual(self.lab.report(self.packet.id)['completed_assessments'],1)
        self.assertEqual(len(self.lab.history(self.packet.id)),3)
        self.assertEqual(self.lab.report(self.packet.id)['disagreements'],[])

    def test_rubric_version_and_case_identity_must_match(self):
        assessment=sample_assessment(self.packet);assessment.rubric_version='different'
        with self.assertRaises(ValueError):self.lab.save_assessment(assessment)
        other=sample_comparison('larger-test-model');other['cases'][0]['scenario']['description']='Different input'
        with self.assertRaises(ValueError):prepare_packet('Bad match',[sample_comparison(),other],[sample_rubric()])

    def test_different_settings_are_flagged_not_treated_as_a_clean_model_comparison(self):
        other=sample_comparison('larger-test-model')
        other['cases'][0]['methods']['generic']['generations'][0]['settings']['seed']=99
        packet=prepare_packet('Different conditions',[sample_comparison(),other],[sample_rubric()])
        self.assertTrue(any('settings differ' in note for note in packet.comparability_notes))

    def test_failed_generation_is_not_scored_as_zero_quality(self):
        source=sample_comparison();source['cases'][0]['methods']['generic'].update(status='rejected_or_failed',findings=[])
        packet=prepare_packet('Failed example',[source],[sample_rubric()]);self.lab.save_packet(packet)
        failed=next(c for c in packet.candidates if c.status=='rejected_or_failed')
        assessment=Assessment(packet_id=packet.id,candidate_id=failed.id,rubric_version=packet.rubric_version,reviewer='Test',coverage=[],findings=[])
        with self.assertRaises(ValueError):self.lab.save_assessment(assessment)
        self.assertEqual(self.lab.report(packet.id)['failed_outputs'],1)
        self.assertEqual(self.lab.report(packet.id)['completed_assessments'],0)

    def test_malformed_pending_and_duplicate_sources_are_rejected(self):
        invalids=[{},dict(cases=[]),dict(cases=[{}])]
        pending=sample_comparison();pending['cases'][0]['methods']['generic']['status']='pending';invalids.append(pending)
        malformed=sample_comparison();malformed['cases'][0]['methods']['generic']['findings']=[{}];invalids.append(malformed)
        for value in invalids:
            with self.subTest(value=value),self.assertRaises(ValueError):prepare_packet('Invalid',[value],[sample_rubric()])
        with self.assertRaises(ValueError):prepare_packet('Duplicate',[sample_comparison(),sample_comparison()],[sample_rubric()])

    def test_checklist_provenance_and_critical_partial_coverage(self):
        rubric=sample_rubric().model_dump()|dict(status='reviewed')
        with self.assertRaises(ValueError):CaseRubric.model_validate(rubric)
        with self.assertRaises(ValueError):RubricIssue(id='bad',description='Unsupported source claim',basis='source_reference')
        rubric=sample_rubric();rubric.issues.append(rubric.issues[0])
        with self.assertRaises(ValueError):CaseRubric.model_validate(rubric.model_dump())
        assessment=sample_assessment(self.packet);assessment.coverage[1].judgment='partial';assessment.coverage[1].finding_ids=['Q02']
        counts=assessment_counts(self.packet,assessment)
        self.assertEqual(counts['critical_misses'],[]);self.assertEqual(len(counts['critical_unresolved']),1)

    def test_assessment_never_mutates_comparison_or_calls_generation(self):
        source=sample_comparison();before=json.dumps(source,sort_keys=True)
        packet=prepare_packet('No generation',[source],[sample_rubric()]);self.lab.save_packet(packet)
        self.lab.save_assessment(sample_assessment(packet));self.lab.report(packet.id)
        self.assertEqual(json.dumps(source,sort_keys=True),before)
        with self.store.connect() as db:
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='generations'").fetchone())

    def test_repetition_hint_checks_wording_without_inventing_a_quality_grade(self):
        from transdev.assessment import repeated_consequence_text
        candidate=deepcopy(self.packet.candidates[0])
        candidate.findings[1].consequence=candidate.findings[0].consequence.upper()+'!'
        self.assertEqual(repeated_consequence_text(candidate),[['Q01','Q02']])
        candidate.findings[1].consequence='Parts may NOT be inaccessible during a night shift.'
        self.assertEqual(repeated_consequence_text(candidate),[])
        self.assertEqual(self.lab.report(self.packet.id)['completed_assessments'],0)

    def test_review_export_preserves_rationale_without_unrevealed_identity_metadata(self):
        self.lab.save_assessment(sample_assessment(self.packet))
        exported=self.lab.export_review(self.packet.id)
        encoded=json.dumps(exported)
        self.assertNotIn('small-test-model',encoded);self.assertNotIn('test-digest',encoded)
        self.assertIn('The first question asks about access.',encoded)
        with self.assertRaises(ValueError):self.lab.export_review(self.packet.id,include_identities=True)
        self.lab.reveal(self.packet.id,'Test revealer')
        self.assertIn('small-test-model',json.dumps(self.lab.export_review(self.packet.id,include_identities=True)))
