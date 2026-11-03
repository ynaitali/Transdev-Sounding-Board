"""Local self-service organization editor and operational review workbench."""
import json
import os
import re
from uuid import uuid4
from pathlib import Path
import sqlite3
import streamlit as st
from pydantic import ValidationError
from .engine import analyze
from .models import Organization, Scenario, ReviewDecision
from .registry import Registry, Revision, changes, coverage, edit_entity
from .reports import markdown, record
from .engagement import guidance
from .store import Store
from .evidence import EvidenceStore
from .evidence_ui import library as evidence_library, finding_evidence
from .guided_ui import guided_review
from .passenger_demo_ui import main as passenger_demo
from .assessment_ui import main as assessment_desk
from .presentation import markdown_literal, apply_style, brand, page_header, section_heading, field_guide, consultation_note, sidebar_context

ROOT = Path(__file__).resolve().parents[1]


def lines(value: str) -> list[str]:
    return [line.strip() for line in value.splitlines() if line.strip()]


def label(entities, key):
    if key is None:
        return 'Responsibility not documented'
    return next((entity.name for entity in entities if entity.id == key), key)


def options(entities):
    return [entity.id for entity in entities]


def identifier(name: str) -> str:
    stem = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:48] or 'item'
    return f'{stem}-{uuid4().hex[:8]}'


def handoff_dot(org: Organization, dependencies) -> str:
    """Quoted DOT labels keep user text as graph data, never graph attributes."""
    diagram = ['digraph handoffs {', 'rankdir=LR;', 'bgcolor="transparent";', 'edge [color="#920024", arrowsize=0.65];',
               'node [shape=box, style="rounded,filled", fontname="Arial", color="#D6CDCA"];']
    reached = {rid for d in dependencies for rid in (d.from_responsibility, d.to_responsibility)}
    for rid in sorted(reached):
        owners = [p for p in org.personas if rid in p.responsibility_ids]
        title = label(org.responsibilities, rid) + '\n' + (' / '.join(p.name for p in owners) or 'OWNER MISSING')
        color = '#F7F5F2' if owners else '#F8E5D9'
        diagram.append(f'{json.dumps(rid)} [label={json.dumps(title)}, fillcolor="{color}"];')
    for dependency in dependencies:
        diagram.append(f'{json.dumps(dependency.from_responsibility)} -> {json.dumps(dependency.to_responsibility)};')
    return '\n'.join(diagram + ['}'])


def display_error(error: ValueError):
    if isinstance(error, ValidationError):
        messages = []
        for detail in error.errors(include_url=False, include_input=False):
            field = ' → '.join(str(part).replace('_', ' ') for part in detail['loc'])
            messages.append(f"{field + ': ' if field else ''}{detail['msg'].removeprefix('Value error, ')}")
        st.error('Please check the following: ' + '; '.join(messages))
    else:
        st.error(str(error))


def notify(message):
    st.session_state['notice'] = message


def commit(registry: Registry, base: Revision, collection, entity_id, payload, create, editor, reason):
    try:
        candidate = edit_entity(base.organization, collection, entity_id, payload, create=create)
        updated = registry.save(candidate, expected_revision=base.revision, editor=editor, reason=reason)
    except ValueError as error:
        display_error(error)
        return
    st.session_state['registry_base'] = updated.model_dump()
    notify(f'Saved knowledge revision {updated.revision}. Previous analyses keep their original knowledge.')
    st.rerun()


def audit_fields():
    editor = st.text_input('Your name')
    reason = st.text_input('Why are you changing this?', placeholder='For example: clarify who owns replenishment')
    return editor, reason


def edit_registry(registry: Registry, base: Revision):
    org = base.organization
    page_header('THE ORGANIZATION', 'Put a name to the responsibility.',
                'Keep the people, practical constraints and handoffs behind each review up to date.')
    diagnostics = coverage(org)
    missing = sum(issue['kind'] == 'Missing owner' for issue in diagnostics)
    cols = st.columns(3)
    cols[0].metric('Stakeholders', len(org.personas))
    cols[1].metric('Responsibilities', len(org.responsibilities))
    cols[2].metric('Responsibilities without an owner', missing)
    if diagnostics:
        with st.expander('Ownership questions to resolve', expanded=bool(missing)):
            st.dataframe(diagnostics, hide_index=True, width='stretch')
    persona_tab, responsibility_tab, handoff_tab, directory_tab = st.tabs(
        ['People & perspectives', 'Responsibilities', 'Handoffs', 'Departments & assets'])
    for key, entities in [('persona_selection', org.personas), ('responsibility_selection', org.responsibilities), ('handoff_selection', org.dependencies)]:
        if st.session_state.get(key) not in options(entities):
            st.session_state[key] = None
    with persona_tab:
        st.caption('Remit, priorities and constraints provide organizational context. They remain unverified input; this rules engine selects by assigned responsibilities.')
        selected = st.selectbox('Stakeholder to edit', [None] + options(org.personas),
                                format_func=lambda key: '＋ Create stakeholder' if key is None else label(org.personas, key),
                                placeholder='Create a stakeholder, or choose an existing one', key='persona_selection')
        item = next((p for p in org.personas if p.id == selected), None)
        with st.form(f'persona-{base.revision}-{selected}'):
            name = st.text_input('Stakeholder name', value=item.name if item else '')
            entity_id = item.id if item else identifier(name)
            department = st.selectbox('Department', options(org.departments),
                index=options(org.departments).index(item.department_id) if item else 0,
                format_func=lambda key: label(org.departments, key))
            remit = st.text_area('Remit — what does this person own?', value=item.remit if item else '')
            responsibilities = st.multiselect('Responsibilities', options(org.responsibilities),
                default=item.responsibility_ids if item else [], format_func=lambda key: label(org.responsibilities, key))
            priorities = st.text_area('Priorities — one per line', value='\n'.join(item.priorities) if item else '')
            constraints = st.text_area('Operational constraints — one per line', value='\n'.join(item.constraints) if item else '')
            editor, reason = audit_fields()
            save = st.form_submit_button('Save stakeholder', type='primary')
            remove = st.form_submit_button('Remove stakeholder', disabled=item is None)
        if save or remove:
            payload = None if remove else dict(id=entity_id.strip(), name=name.strip(), department_id=department,
                responsibility_ids=responsibilities, remit=remit.strip(), priorities=lines(priorities), constraints=lines(constraints))
            commit(registry, base, 'personas', entity_id.strip(), payload, not item, editor, reason)
    with responsibility_tab:
        selected = st.selectbox('Responsibility to edit', [None] + options(org.responsibilities),
            format_func=lambda key: '＋ Create responsibility' if key is None else label(org.responsibilities, key),
            placeholder='Create a responsibility, or choose an existing one', key='responsibility_selection')
        item = next((r for r in org.responsibilities if r.id == selected), None)
        with st.form(f'responsibility-{base.revision}-{selected}'):
            name = st.text_input('Responsibility name', value=item.name if item else '')
            entity_id = item.id if item else identifier(name)
            tags = st.text_input('Topics — separate with commas', value=', '.join(item.tags) if item else '',
                                 help='Use specific topics such as power, alerts or maintenance_roster. Matching uses these exact topic names.')
            assets = st.multiselect('Affected assets', options(org.assets), default=item.asset_ids if item else [],
                                    format_func=lambda key: label(org.assets, key))
            processes = st.multiselect('Operational processes', options(org.processes), default=item.process_ids if item else [],
                                       format_func=lambda key: label(org.processes, key))
            categories = ['operations', 'safety', 'accessibility', 'technology', 'cost']
            category = st.selectbox('Impact category', categories, index=categories.index(item.category) if item else 0)
            question = st.text_area('Question to investigate', value=item.question if item else '')
            consequence = st.text_area('Possible consequence — hypothesis', value=item.consequence if item else '')
            st.caption('A plausible consequence is not a fact. Ask for evidence during review.')
            editor, reason = audit_fields()
            save = st.form_submit_button('Save responsibility', type='primary')
            remove = st.form_submit_button('Remove responsibility', disabled=item is None,
                                           help='Reassign stakeholders and remove connected handoffs first.')
        if save or remove:
            payload = None if remove else dict(id=entity_id.strip(), name=name.strip(), tags=sorted({tag.strip() for tag in tags.split(',') if tag.strip()}),
                asset_ids=assets, process_ids=processes, category=category, question=question.strip(), consequence=consequence.strip())
            commit(registry, base, 'responsibilities', entity_id.strip(), payload, not item, editor, reason)
    with handoff_tab:
        st.subheader('Where responsibilities meet')
        st.write('When one responsibility is affected, follow its handoffs to discover who else needs to be consulted.')
        if org.dependencies:
            st.graphviz_chart(handoff_dot(org, org.dependencies))
            st.dataframe([dict(
                From=label(org.responsibilities, d.from_responsibility),
                To=label(org.responsibilities, d.to_responsibility),
                Why=d.explanation) for d in org.dependencies], hide_index=True, width='stretch')
        selected = st.selectbox('Handoff to edit', [None] + [d.id for d in org.dependencies],
            format_func=lambda key: '＋ Create handoff' if key is None else key,
            placeholder='Create a handoff, or choose an existing one', key='handoff_selection')
        item = next((d for d in org.dependencies if d.id == selected), None)
        with st.form(f'handoff-{base.revision}-{selected}'):
            entity_id = item.id if item else identifier('handoff')
            from_id = st.selectbox('From responsibility', options(org.responsibilities),
                index=options(org.responsibilities).index(item.from_responsibility) if item else 0,
                format_func=lambda key: label(org.responsibilities, key))
            to_id = st.selectbox('Requires consultation with', options(org.responsibilities),
                index=options(org.responsibilities).index(item.to_responsibility) if item else 0,
                format_func=lambda key: label(org.responsibilities, key))
            explanation = st.text_area('Why is this handoff needed?', value=item.explanation if item else '')
            editor, reason = audit_fields()
            save = st.form_submit_button('Save handoff', type='primary')
            remove = st.form_submit_button('Remove handoff', disabled=item is None)
        if save or remove:
            payload = None if remove else dict(id=entity_id.strip(), from_responsibility=from_id,
                                               to_responsibility=to_id, explanation=explanation.strip())
            commit(registry, base, 'dependencies', entity_id.strip(), payload, not item, editor, reason)
    with directory_tab:
        collection = st.selectbox('Directory', ['departments', 'assets', 'processes'], key='directory_collection')
        entities = getattr(org, collection)
        if st.session_state.get('directory_selection') not in options(entities):
            st.session_state['directory_selection'] = None
        selected = st.selectbox('Item', [None] + options(entities),
            format_func=lambda key: '＋ Create item' if key is None else label(entities, key),
            placeholder='Create an item, or choose an existing one', key='directory_selection')
        item = next((entity for entity in entities if entity.id == selected), None)
        with st.form(f'directory-{base.revision}-{collection}-{selected}'):
            name = st.text_input('Name', value=item.name if item else '')
            entity_id = item.id if item else identifier(name)
            editor, reason = audit_fields()
            save = st.form_submit_button('Save item', type='primary')
            remove = st.form_submit_button('Remove item', disabled=item is None)
        if save or remove:
            commit(registry, base, collection, entity_id.strip(), None if remove else dict(id=entity_id.strip(), name=name.strip()),
                   not item, editor, reason)


def show_run(store: Store, run):
    org = run.organization
    evidence = EvidenceStore(store).bundle(run.id)
    st.subheader(run.scenario.name)
    st.caption('Saved review · ' + run.id[:12] + ' · illustrative context; potential impacts need investigation')
    st.write(run.scenario.description)
    if run.scenario.assumptions:
        with st.expander('Assumptions supplied with this idea'):
            for assumption in run.scenario.assumptions:
                st.write(assumption)
    with st.expander('Review details and counts'):
        st.caption(f'Analysis method: {run.engine_version}. Counts describe this saved output, not its accuracy.')
        cols = st.columns(3)
        cols[0].metric('People to consult', len(run.selections))
        cols[1].metric('Questions to validate', len(run.findings))
        cols[2].metric('Safety hypotheses', sum(f.category == 'safety' for f in run.findings))
    if run.unmatched_tags:
        st.warning('No responsibility covers these topics: ' + ', '.join(run.unmatched_tags))
    if run.uncovered_responsibilities:
        st.warning('Owner missing: ' + ', '.join(label(org.responsibilities, rid) for rid in run.uncovered_responsibilities))
    if not run.selections:
        st.warning('No stakeholders matched. Review the scope and organization before drawing conclusions.')
    st.caption('All consequences below remain hypotheses. Source judgments are recorded separately in Evidence. Additional stakeholders may be missing from the supplied registry and scope.')
    consultation_tab, finding_tab, handoff_tab, evidence_tab = st.tabs(['Feedback by perspective', 'Questions & review', 'Operational handoffs', 'Evidence'], key='run-tabs-' + run.id, on_change='rerun')
    with evidence_tab:
        finding_evidence(store, run, display_error)
    with consultation_tab:
        engagement = guidance(run)
        if engagement.advice:
            st.markdown('**Who to involve and how**')
            for level in dict.fromkeys(advice.label for advice in engagement.advice):
                names = ' · '.join(advice.persona_name for advice in engagement.advice if advice.label == level)
                st.markdown(f'**{level}:** ' + markdown_literal(names))
            st.caption(engagement.note)
        selections = {selection.persona_id: selection for selection in run.selections}
        for number, advice in enumerate(engagement.advice, 1):
            selection = selections[advice.persona_id]
            persona = next(p for p in org.personas if p.id == selection.persona_id)
            with st.container():
                questions = [question for finding in run.findings if finding.responsibility_id in persona.responsibility_ids
                             for question in finding.open_questions]
                consultation_note(number, persona.name, label(org.departments, persona.department_id), [advice.label])
                impacts = [f for f in run.findings if f.responsibility_id in persona.responsibility_ids]
                st.markdown('**Potential impacts — hypotheses**')
                for finding in impacts:
                    st.text(('Safety: ' if finding.category == 'safety' else '') + finding.consequence)
                st.markdown('**Before a pilot, ask**')
                for question in dict.fromkeys(questions):
                    st.text('• ' + question)
                with st.expander(f'Why consult {persona.name}?'):
                    st.markdown(f'**{advice.label}**')
                    for reason in advice.reasons:
                        st.text(reason)
                    if persona.remit:
                        st.write(persona.remit)
                    if persona.priorities:
                        st.write('Priorities to check: ' + '; '.join(persona.priorities))
                    if persona.constraints:
                        st.write('Constraints to check: ' + '; '.join(persona.constraints))
                    for reason in selection.reasons:
                        st.write(reason)
    reviews = store.reviews(run.id)
    with finding_tab:
        # Safety questions always appear, including after a dismissal.
        for finding in sorted(run.findings, key=lambda f: (f.category != 'safety', f.id)):
            history = [r for r in reviews if r.finding_id == finding.id]
            latest = next((r.decision for r in reversed(history) if r.decision != 'comment'), 'pending')
            title = f'{finding.category.upper()} · {label(org.responsibilities, finding.responsibility_id)} · {latest}'
            with st.expander(title, expanded=finding.category == 'safety'):
                st.write(finding.consequence)
                st.caption('HYPOTHESIS · see Evidence for human source judgments' if evidence.current_reviews(finding.id) else 'HYPOTHESIS · no supporting evidence attached')
                st.caption('Source: local model reasoning' if finding.origin == 'model' else 'Source: responsibility rule')
                if finding.knowledge_gap:
                    st.warning('Organizational knowledge missing: ' + finding.knowledge_gap)
                if finding.context_refs:
                    st.caption('Context references (not evidence): ' + ', '.join(finding.context_refs))
                for question in finding.open_questions:
                    st.write('Question: ' + question)
                st.write('Next step: ' + finding.validation_action)
                with st.form(f'review-{run.id}-{finding.id}'):
                    decision = st.selectbox('Decision', ['comment', 'accept', 'dismiss'])
                    comment = st.text_area('Review note')
                    reviewer = st.text_input('Your name')
                    submitted = st.form_submit_button('Save review')
                if submitted:
                    try:
                        store.review(run.id, ReviewDecision(finding_id=finding.id, decision=decision,
                                     comment=comment, reviewer=reviewer))
                    except ValueError as error:
                        display_error(error)
                    else:
                        notify('Review saved. Acceptance does not verify a hypothesis.')
                        st.rerun()
                for review in history:
                    st.text(f'{review.reviewer} · {review.decision}: {review.comment}')
    with handoff_tab:
        if run.dependencies:
            st.graphviz_chart(handoff_dot(org, run.dependencies))
        if not run.dependencies:
            st.info('No recorded handoffs were reached. Check whether the organization is missing relationships.')
        for dependency in run.dependencies:
            st.write(f'{label(org.responsibilities, dependency.from_responsibility)} → {label(org.responsibilities, dependency.to_responsibility)}')
            st.caption(dependency.explanation)
    if run.scope_review:
        with st.expander('Reviewed scope & generation record'):
            st.write(f'Scope reviewed by {run.scope_review.reviewer}: {run.scope_review.comment}')
            st.write('Reviewed topics: ' + ', '.join(run.scenario.impact_tags))
            st.caption('The complete download contains the original proposal, corrections, organization snapshot, prompts, outputs and model settings.')
            for generation in ([run.scope_review.draft.generation] if run.scope_review.draft.generation else []) + run.generations:
                st.write(f'{generation.purpose}: {generation.model} · {generation.elapsed_seconds:.1f}s')
                st.caption(f'Model revision: {generation.model_revision}')
    first, second = st.columns(2)
    first.download_button('Download readable report', markdown(run, reviews, evidence), file_name=f'{run.id[:12]}.md', mime='text/markdown')
    second.download_button('Download complete record', json.dumps(record(run, reviews, evidence), indent=2),
                           file_name=f'{run.id[:12]}.json', mime='application/json')


def explore(store: Store, base: Revision):
    org = base.organization
    if st.session_state.get('idea_review_stage') != 'done':
        page_header('IDEA REVIEW / BEFORE THE PILOT', 'Review an idea',
                    'Describe a change, check the affected perspectives, and explore potential impacts before a pilot.')
    with st.expander('Advanced review options'):
        workflow = st.selectbox('Review workflow', ['guided', 'manual'],
            format_func=lambda value: 'Step-by-step idea review' if value == 'guided' else 'Set scope manually')
    if workflow == 'guided':
        guided_review(store, base, display_error)
        if 'active_run' in st.session_state:
            st.divider()
            show_run(store, store.load(st.session_state['active_run']))
        return
    workspace, guide = st.columns([2.1, 1], gap='large')
    with guide:
        field_guide()
    with workspace:
        examples = sorted((ROOT / 'data/scenarios').glob('*.json'))
        scenarios = [Scenario.model_validate_json(path.read_text()) for path in examples]
        example = st.selectbox('Start with', ['custom'] + [scenario.id for scenario in scenarios],
            format_func=lambda key: 'Your own idea' if key == 'custom' else next(s.name for s in scenarios if s.id == key))
        template = next((s for s in scenarios if s.id == example), None)
        topic_options = sorted({tag for r in org.responsibilities for tag in r.tags} | (set(template.impact_tags) if template else set()))
        with st.form(f'scenario-{base.revision}-{example}'):
            section_heading('01', 'The idea')
            name = st.text_input('Idea title', value=template.name if template else '',
                                 placeholder='A short, practical name for the proposal')
            description = st.text_area('What would change?', value=template.description if template else '', height=135,
                placeholder='Describe what you want to introduce or do differently, and where it would happen.')
            section_heading('02', 'Where it touches the operation')
            tags = st.multiselect('Affected topics', topic_options, default=template.impact_tags if template else [],
                                  format_func=lambda topic: topic.replace('_', ' ').capitalize())
            st.caption('Choose at least one topic. This first version uses your selections to find responsibilities; the description is kept for the review.')
            with st.expander('Assets, processes & other topics'):
                assets = st.multiselect('Affected assets', options(org.assets), default=template.asset_ids if template else [],
                                       format_func=lambda key: label(org.assets, key))
                processes = st.multiselect('Affected processes', options(org.processes), default=template.process_ids if template else [],
                                          format_func=lambda key: label(org.processes, key))
                extra = st.text_input('Other topics — separate with commas', help='Topics with no matching responsibility will be shown as gaps.')
            with st.expander('Assumptions to carry into the review', expanded=bool(template and template.assumptions)):
                assumptions = st.text_area('What are we assuming? — one per line',
                    value='\n'.join(template.assumptions) if template else '', height=95,
                    placeholder='For example: installation would happen during scheduled maintenance.')
            submitted = st.form_submit_button('Map operational questions', type='primary', width='stretch')
    if submitted:
        try:
            scenario = Scenario(id=template.id if template else 'user-idea', name=name.strip(), description=description.strip(),
                impact_tags=sorted(set(tags) | {tag.strip() for tag in extra.split(',') if tag.strip()}),
                asset_ids=assets, process_ids=processes, assumptions=lines(assumptions))
            run = analyze(org, scenario)
            store.save(run)
        except ValueError as error:
            display_error(error)
        else:
            st.session_state['active_run'] = run.id
    if 'active_run' in st.session_state:
        st.divider()
        section_heading('03', 'Your consultation brief')
        st.caption('Saved result below. Edit the idea or knowledge and map again to create an updated review.')
        show_run(store, store.load(st.session_state['active_run']))


def change_history(registry: Registry, store: Store):
    page_header('KNOWLEDGE HISTORY', 'A record of what changed.',
                'Follow the decisions behind the organization, then see what they mean for an earlier idea.')
    history = registry.history()
    st.dataframe(history, hide_index=True, width='stretch')
    revision = st.selectbox('Inspect revision', [row['revision'] for row in history])
    selected = registry.load(revision)
    if revision > 1:
        st.dataframe(changes(registry.load(revision - 1).organization, selected.organization), hide_index=True, width='stretch')
    else:
        st.info('Initial illustrative knowledge. Later changes appear here with their author and reason.')
    st.download_button('Download this organization snapshot', selected.organization.model_dump_json(indent=2),
                       file_name=f'organization-revision-{revision}.json', mime='application/json')
    runs = store.list_runs()
    if runs:
        st.subheader('What would this knowledge change?')
        st.write('Replay a saved idea against this revision to see how the consultation map changes. The original review stays intact.')
        run_id = st.selectbox('Idea to compare', [row['id'] for row in runs],
            format_func=lambda key: next(f"{row['name']} · {key[:12]}" for row in runs if row['id'] == key))
        if st.button('Preview consultation changes'):
            original = store.load(run_id)
            try:
                preview = analyze(selected.organization, original.scenario)
            except ValueError as error:
                st.warning(f'This idea references assets or processes no longer in this revision: {error}')
            else:
                old_roles = {s.persona_id for s in original.selections}
                new_roles = {s.persona_id for s in preview.selections}
                left, right = st.columns(2)
                left.write('Additional people to consult')
                left.write(', '.join(label(selected.organization.personas, key) for key in sorted(new_roles - old_roles)) or 'None')
                right.write('No longer selected')
                right.write(', '.join(label(original.organization.personas, key) for key in sorted(old_roles - new_roles)) or 'None')
                st.write('Previously uncovered topics: ' + (', '.join(original.unmatched_tags) or 'none'))
                st.write('Topics still uncovered: ' + (', '.join(preview.unmatched_tags) or 'none'))
                st.caption('This shows the effect of knowledge edits, not a measured improvement in accuracy. Preview does not save or replace an analysis.')


def main():
    st.set_page_config(page_title='Transdev · Sounding board', page_icon=str(ROOT / 'transdev/assets/transdev-logo.svg'), layout='wide')
    apply_style()
    try:
        store = Store(os.environ.get('TRANSDEV_DB', 'local/analyses.sqlite3'))
        registry = Registry(store)
        if not registry.history():
            registry.initialize(Organization.model_validate_json((ROOT / 'data/personas/roles.json').read_text()))
        if 'registry_base' not in st.session_state:
            st.session_state['registry_base'] = registry.load().model_dump()
        base = Revision.model_validate(st.session_state['registry_base'])
        with st.sidebar:
            brand()
            page = st.radio('Workspace', ['Explore an idea', 'Passenger demo', 'Organization', 'Saved reviews', 'Evidence library', 'Change history', 'Assess quality'],
                format_func=lambda value: {'Explore an idea': 'Idea workspace', 'Passenger demo': 'Passenger demo', 'Organization': 'People & responsibilities',
                    'Saved reviews': 'Saved reviews', 'Evidence library': 'Evidence library', 'Change history': 'Knowledge history', 'Assess quality': 'Assess quality'}[value], label_visibility='collapsed')
            sidebar_context(base.revision)
            if st.button('Refresh knowledge'):
                st.session_state['registry_base'] = registry.load().model_dump()
                st.rerun()
            st.caption('Developed by Youssef Naitali · Challenge prototype')
        if 'notice' in st.session_state:
            st.success(st.session_state.pop('notice'))
        if page == 'Passenger demo':
            passenger_demo(store, base.organization, display_error)
        elif page == 'Assess quality':
            assessment_desk(store, display_error)
        elif page == 'Evidence library':
            evidence_library(store, base.organization, display_error)
        elif page == 'Organization':
            edit_registry(registry, base)
        elif page == 'Change history':
            change_history(registry, store)
        elif page == 'Saved reviews':
            page_header('SAVED REVIEWS', 'Pick up the conversation.',
                        'Return to a proposal, review its open questions or take a report to the people involved.')
            runs = store.list_runs()
            if runs:
                run_id = st.selectbox('Saved analysis', [row['id'] for row in runs],
                                       format_func=lambda key: next(f"{row['name']} · {key[:12]}" for row in runs if row['id'] == key))
                show_run(store, store.load(run_id))
            else:
                st.info('Map an idea first. Its questions and reviews will be saved here.')
        else:
            with st.container(key='idea-workspace'):
                explore(store, base)
    except (OSError, sqlite3.Error) as error:
        st.error(f'Local data could not be accessed: {error}')
        st.stop()
