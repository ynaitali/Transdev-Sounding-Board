"""Concealed-label human assessment of frozen comparison results."""
import json
from pathlib import Path
import streamlit as st
from .assessment import (AssessmentStore, CaseRubric, RubricIssue, Assessment,
    CoverageJudgment, FindingJudgment, load_comparison, prepare_packet, repeated_consequence_text)
from .presentation import page_header, section_heading

ROOT = Path(__file__).resolve().parents[1]


def comparison_files() -> list[Path]:
    return sorted(Path('local/evaluations').glob('*/comparison.json'))


def prepare(lab: AssessmentStore, show_error):
    st.subheader('Prepare a frozen review')
    st.caption('Preparation exposes comparison identities. Reviewers can then score concealed labels; wording and length may still reveal a method.')
    files=comparison_files()
    if not files:
        st.info('Run a local comparison first. Its comparison.json file will appear here; no model is called by the assessment desk.')
        return
    selected=st.multiselect('Comparison results to assess',files,format_func=lambda p:p.parent.name)
    if not selected:
        return
    try:
        sources=[load_comparison(path) for path in selected]
        scenarios={case['scenario']['id']:case['scenario'] for source in sources for case in source['cases']}
        defaults=json.loads((ROOT/'docs/evaluation_checklists.json').read_text())['scenarios']
        rows=[]
        for key,scenario in scenarios.items():
            for issue in defaults.get(key,['Define an important operational issue before scoring this case.']):
                rows.append(dict(case_id=key,issue=issue,critical=False,basis='provisional_assumption',reference=''))
        with st.form('prepare-assessment'):
            name=st.text_input('Review packet name',placeholder='For example: first operational-depth comparison')
            author=st.text_input('Checklist author / preparer')
            st.write('Refine the checklist before freezing the outputs and criteria together.')
            edited=st.data_editor(rows,num_rows='dynamic',hide_index=True,width='stretch',
                column_config={
                    'case_id':st.column_config.SelectboxColumn('Case',options=list(scenarios),required=True),
                    'issue':st.column_config.TextColumn('Important issue',required=True),
                    'critical':st.column_config.CheckboxColumn('Critical'),
                    'basis':st.column_config.SelectboxColumn('Basis',options=['provisional_assumption','source_reference','reviewer_input'],required=True),
                    'reference':st.column_config.TextColumn('Source / explanation')})
            status=st.selectbox('Checklist status',['provisional','reviewed'])
            reviewed_by=st.text_input('Checklist reviewed by',help='Required only for reviewed status. This is a declaration, not authenticated independent validation.')
            note=st.text_input('Checklist review note')
            submitted=st.form_submit_button('Freeze review packet',type='primary')
        if submitted:
            if any(row.get('case_id') not in scenarios for row in edited):
                raise ValueError('Every checklist row must belong to a selected case')
            rubrics=[]
            for case_id in scenarios:
                issues=[RubricIssue(id=f'I{index:02}',description=row['issue'],critical=row.get('critical') if row.get('critical') is not None else False,
                    basis=row.get('basis','provisional_assumption'),reference=row.get('reference') or '')
                    for index,row in enumerate([r for r in edited if r['case_id']==case_id],1)]
                rubrics.append(CaseRubric(scenario_id=case_id,issues=issues,authored_by=author,status=status,
                    reviewed_by=reviewed_by,review_note=note))
            packet=prepare_packet(name,sources,rubrics)
            lab.save_packet(packet)
            st.session_state['pending_assessment_packet']=packet.id
            st.session_state['notice']='Packet frozen. Outputs and checklist remain unchanged; score them in the next tab.'
            st.rerun()
    except (ValueError,OSError,KeyError,TypeError) as error:
        show_error(ValueError(str(error)))


def score(lab: AssessmentStore,packet,show_error):
    section_heading('01','Read the output, then judge it')
    revealed=lab.unblinding(packet.id)
    if revealed:
        st.warning(f'Identities were revealed by {revealed["actor"]}. Further reviews are recorded as unblinded.')
    else:
        st.caption('Model and method labels are concealed. Contents may still suggest a method; this is not guaranteed double-blind evaluation.')
    case_ids=list(dict.fromkeys(c.scenario.id for c in packet.candidates))
    case_id=st.selectbox('Case to review',case_ids,
        format_func=lambda key:next(c.scenario.name for c in packet.candidates if c.scenario.id==key))
    choices=[c for c in packet.candidates if c.scenario.id==case_id]
    candidate_id=st.selectbox('Output to review',[c.id for c in choices],
        format_func=lambda key:next(c.label for c in choices if c.id==key))
    candidate=next(c for c in choices if c.id==candidate_id)
    st.write(candidate.scenario.description)
    for assumption in candidate.scenario.assumptions:
        st.caption('Supplied assumption: '+assumption)
    if revealed:
        identity=packet.identities[candidate.id]
        st.caption(f'{identity.model} · {identity.method} · {identity.model_revision}')
    if candidate.status!='completed':
        st.warning('This generation failed or was rejected. No accepted output is available to score; the failure is retained separately.')
        return
    rubric=next(r for r in packet.rubrics if r.scenario_id==case_id)
    st.caption(f'Checklist: {rubric.status} · {len(rubric.issues)} issues · version {packet.rubric_version[:10]}')
    for finding in candidate.findings:
        with st.expander(f'{finding.id} · {finding.consequence}',expanded=True):
            st.text(finding.explanation)
            for question in finding.open_questions:
                st.text('Question: '+question)
            st.text('Validation: '+finding.validation_action)
    if not candidate.findings:
        st.info('The accepted response contains no findings. Coverage still requires explicit reviewer judgments.')
    for group in repeated_consequence_text(candidate):
        st.info('Identical consequence wording: '+', '.join(group)+'. This is a text check, not a judgment about semantic usefulness.')
    st.caption('Assess usefulness and claim framing. These ratings never verify an original finding or turn a hypothesis into evidence.')
    reviewer=st.text_input('Review as',key='assessment_reviewer')
    previous=next((a for a in lab.latest(packet.id) if a.candidate_id==candidate_id and a.reviewer.strip().casefold()==reviewer.strip().casefold()),None)
    old_coverage={row.issue_id:row for row in previous.coverage} if previous else {}
    old_findings={row.finding_id:row for row in previous.findings} if previous else {}
    with st.form(f'assess-{packet.id}-{candidate_id}-{reviewer}'):
        role=st.selectbox('Reviewer role',['developer','domain_reviewer','other'],index=['developer','domain_reviewer','other'].index(previous.reviewer_role) if previous else 0)
        declarations=['involved_in_development','not_involved_declared','unspecified']
        independence=st.selectbox('Relationship to development',declarations,index=declarations.index(previous.independence) if previous else 0,
            format_func=lambda value:{'involved_in_development':'Involved in development','not_involved_declared':'Not involved (self-declared)','unspecified':'Not specified'}[value])
        section_heading('02','Coverage of the important issues')
        coverage=[]
        for issue in rubric.issues:
            st.write(('Critical · ' if issue.critical else '')+issue.description)
            if issue.reference:
                st.caption(f'{issue.basis}: {issue.reference}')
            old=old_coverage.get(issue.id)
            values=['not_reviewed','covered','partial','missing']
            judgment=st.selectbox(f'Coverage — {issue.id}',values,index=values.index(old.judgment) if old else 0)
            refs=st.multiselect(f'Supporting findings — {issue.id}',[f.id for f in candidate.findings],default=old.finding_ids if old else [])
            rationale=st.text_input(f'Coverage explanation — {issue.id}',value=old.rationale if old else '')
            coverage.append(CoverageJudgment(issue_id=issue.id,judgment=judgment,finding_ids=refs,rationale=rationale))
        section_heading('03','Usefulness, qualification and repetition')
        findings=[]
        for finding in candidate.findings:
            old=old_findings.get(finding.id)
            with st.expander(f'Judge {finding.id}',expanded=False):
                relevance_values=['not_reviewed','useful','irrelevant','unclear']
                qualification_values=['not_reviewed','appropriately_qualified','asserted_without_support','unclear']
                contribution_values=['not_reviewed','adds_actionable_question','repeats_other_finding','not_actionable','unclear']
                relevance=st.selectbox(f'Relevance — {finding.id}',relevance_values,index=relevance_values.index(old.relevance) if old else 0)
                qualification=st.selectbox(f'Claim framing — {finding.id}',qualification_values,index=qualification_values.index(old.qualification) if old else 0)
                contribution=st.selectbox(f'Contribution — {finding.id}',contribution_values,index=contribution_values.index(old.contribution) if old else 0)
                duplicates=[None]+[f.id for f in candidate.findings if f.id!=finding.id]
                duplicate=st.selectbox(f'Repeats which finding? — {finding.id}',duplicates,index=duplicates.index(old.duplicate_of) if old and old.duplicate_of in duplicates else 0)
                rationale=st.text_input(f'Finding explanation — {finding.id}',value=old.rationale if old else '')
                findings.append(FindingJudgment(finding_id=finding.id,relevance=relevance,qualification=qualification,
                    contribution=contribution,duplicate_of=duplicate,rationale=rationale))
        notes=st.text_area('Overall review note',value=previous.notes if previous else '')
        draft=st.form_submit_button('Save assessment draft')
        complete=st.form_submit_button('Complete assessment',type='primary')
    if draft or complete:
        try:
            assessment=Assessment(packet_id=packet.id,candidate_id=candidate_id,rubric_version=packet.rubric_version,
                reviewer=reviewer,reviewer_role=role,independence=independence,status='complete' if complete else 'draft',
                coverage=coverage,findings=findings,notes=notes)
            lab.save_assessment(assessment)
            st.success('Assessment saved. Earlier judgments remain in the audit history.')
        except ValueError as error:
            show_error(error)


def results(lab: AssessmentStore,packet,show_error):
    report=lab.report(packet.id)
    st.subheader('What has actually been reviewed')
    cols=st.columns(3)
    cols[0].metric('Completed assessments',report['completed_assessments'])
    cols[1].metric('Outputs awaiting a complete review',report['candidates_without_complete_review'])
    cols[2].metric('Failed outputs',report['failed_outputs'])
    st.caption(report['caveat'])
    for note in report['comparability_notes']:
        st.caption(note)
    if report['rows']:
        table=[]
        for row in report['rows']:
            counts=row['counts']
            table.append(dict(case=row['scenario'],output=row['label'],reviewer=row['reviewer'],status=row['status'],
                independence=row['independence'],unblinded=row['was_unblinded'],
                covered=counts['covered'] if counts else None,partial=counts['partial'] if counts else None,
                missing=counts['missing'] if counts else None,repeats=counts['repeated_findings'] if counts else None,
                unsupported=counts['unsupported_assertions'] if counts else None))
            if counts and counts['critical_unresolved']:
                st.warning(f'{row["label"]}: critical issues not fully covered: '+ '; '.join(counts['critical_unresolved']))
        st.dataframe(table,hide_index=True,width='stretch')
    else:
        st.info('No assessments yet. Scores remain unset until someone reviews the outputs.')
    history=lab.history(packet.id)
    if history:
        with st.expander('Assessment history'):
            st.dataframe([dict(sequence=r['sequence'],created_at=r['created_at'],reviewer=r['assessment'].reviewer,
                candidate=r['assessment'].candidate_id,status=r['assessment'].status,unblinded=r['assessment'].was_unblinded) for r in history],hide_index=True)
    for disagreement in report['disagreements']:
        st.warning(f'Reviewers disagree: {disagreement["candidate_id"]} · {disagreement["issue"]}')
        st.dataframe(disagreement['judgments'],hide_index=True)
    st.download_button('Download assessment summary',json.dumps(report,indent=2),file_name=f'assessment-{packet.id[:10]}.json',mime='application/json')
    st.download_button('Download concealed-label review',json.dumps(lab.export_review(packet.id),indent=2),
        file_name=f'review-{packet.id[:10]}.json',mime='application/json')
    if not report['identities_revealed']:
        st.divider()
        st.write('Reveal model and method identities only when ready. This is recorded permanently for this packet; subsequent reviews are marked unblinded.')
        actor=st.text_input('Identity reveal recorded by')
        if st.button('Reveal model & method identities'):
            try:
                lab.reveal(packet.id,actor)
            except ValueError as error:
                show_error(error)
            else:
                st.rerun()
    else:
        st.dataframe([dict(output=c.label,case=c.scenario.name,model=packet.identities[c.id].model,
            method=packet.identities[c.id].method) for c in packet.candidates],hide_index=True,width='stretch')
        bundle=lab.export_review(packet.id,include_identities=True)
        st.download_button('Download full evaluation audit',json.dumps(bundle,indent=2),file_name=f'audit-{packet.id[:10]}.json',mime='application/json')


def main(store,show_error):
    page_header('ANALYTICAL QUALITY','Judge the questions, not the polish.',
        'Review important-issue coverage, useful questions and unsupported assertions before making a model-quality claim.')
    lab=AssessmentStore(store)
    packets=lab.list_packets()
    packet=None
    if packets:
        if 'pending_assessment_packet' in st.session_state:
            st.session_state['assessment_packet_selector']=st.session_state.pop('pending_assessment_packet')
        selected=st.selectbox('Frozen review packet',[p['id'] for p in packets],key='assessment_packet_selector',
            format_func=lambda key:next(p['name'] for p in packets if p['id']==key))
        packet=lab.load(selected)
    prepare_tab,score_tab,result_tab=st.tabs(['Prepare review','Score outputs','Results & history'])
    with prepare_tab:
        prepare(lab,show_error)
    if packet is None:
        with score_tab:
            st.info('Freeze a packet in Prepare review first. No quality scores are created automatically.')
        with result_tab:
            st.info('Assessment results will appear after a packet is prepared and outputs are reviewed.')
        return
    with score_tab:
        score(lab,packet,show_error)
    with result_tab:
        results(lab,packet,show_error)
