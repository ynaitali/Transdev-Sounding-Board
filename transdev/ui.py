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
from .reports import markdown
from .store import Store

ROOT = Path(__file__).resolve().parents[1]


def lines(value: str) -> list[str]:
    return [line.strip() for line in value.splitlines() if line.strip()]


def label(entities, key):
    return next((entity.name for entity in entities if entity.id == key), key)


def options(entities):
    return [entity.id for entity in entities]


def identifier(name: str) -> str:
    stem = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:48] or 'item'
    return f'{stem}-{uuid4().hex[:8]}'


def handoff_dot(org: Organization, dependencies) -> str:
    """Quoted DOT labels keep user text as graph data, never graph attributes."""
    diagram = ['digraph handoffs {', 'rankdir=LR;', 'bgcolor="transparent";',
               'node [shape=box, style="rounded,filled", fontname="sans-serif", color="#DCE1E8"];']
    reached = {rid for d in dependencies for rid in (d.from_responsibility, d.to_responsibility)}
    for rid in sorted(reached):
        owners = [p for p in org.personas if rid in p.responsibility_ids]
        title = label(org.responsibilities, rid) + '\n' + (' / '.join(p.name for p in owners) or 'OWNER MISSING')
        color = '#FFFFFF' if owners else '#FFF0CF'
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
    st.title('Know who to consult')
    st.write('Maintain responsibilities and handoffs so operational questions reach the right people.')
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
                                format_func=lambda key: '＋ Create stakeholder' if key is None else label(org.personas, key), key='persona_selection')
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
            format_func=lambda key: '＋ Create responsibility' if key is None else label(org.responsibilities, key), key='responsibility_selection')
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
            format_func=lambda key: '＋ Create handoff' if key is None else key, key='handoff_selection')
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
            format_func=lambda key: '＋ Create item' if key is None else label(entities, key), key='directory_selection')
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
    st.subheader(run.scenario.name)
    st.caption(f'Saved analysis {run.id[:12]} · {run.engine_version} · knowledge captured at analysis time')
    st.write(run.scenario.description)
    if run.scenario.assumptions:
        with st.expander('Assumptions supplied with this idea'):
            for assumption in run.scenario.assumptions:
                st.write(assumption)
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
    st.caption('All consequences below are hypotheses without supporting evidence. Additional stakeholders may be missing from the supplied registry and scope.')
    consultation_tab, finding_tab, handoff_tab = st.tabs(['Who to consult', 'Questions & review', 'Operational handoffs'])
    with consultation_tab:
        for selection in run.selections:
            persona = next(p for p in org.personas if p.id == selection.persona_id)
            with st.container(border=True):
                st.subheader(persona.name)
                st.caption(label(org.departments, persona.department_id))
                if persona.remit:
                    st.write(persona.remit)
                if persona.priorities:
                    st.write('Priorities to check: ' + '; '.join(persona.priorities))
                for reason in selection.reasons:
                    st.write('↳ ' + reason)
                if persona.constraints:
                    st.write('Constraints to check: ' + '; '.join(persona.constraints))
    reviews = store.reviews(run.id)
    with finding_tab:
        # Safety questions always appear, including after a dismissal.
        for finding in sorted(run.findings, key=lambda f: (f.category != 'safety', f.id)):
            history = [r for r in reviews if r.finding_id == finding.id]
            latest = next((r.decision for r in reversed(history) if r.decision != 'comment'), 'pending')
            title = f'{finding.category.upper()} · {label(org.responsibilities, finding.responsibility_id)} · {latest}'
            with st.expander(title, expanded=finding.category == 'safety'):
                st.write(finding.consequence)
                st.caption('HYPOTHESIS · no supporting evidence attached')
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
    first, second = st.columns(2)
    first.download_button('Download readable report', markdown(run, reviews), file_name=f'{run.id[:12]}.md', mime='text/markdown')
    second.download_button('Download complete record', json.dumps(dict(analysis=run.model_dump(), reviews=[r.model_dump() for r in reviews]), indent=2),
                           file_name=f'{run.id[:12]}.json', mime='application/json')


def explore(store: Store, base: Revision):
    org = base.organization
    st.title('Explore an idea before the pilot')
    st.write('Find the operational questions, people and handoffs worth investigating next.')
    examples = sorted((ROOT / 'data/scenarios').glob('*.json'))
    scenarios = [Scenario.model_validate_json(path.read_text()) for path in examples]
    example = st.selectbox('Start with', ['custom'] + [scenario.id for scenario in scenarios],
                           format_func=lambda key: 'Your own idea' if key == 'custom' else next(s.name for s in scenarios if s.id == key))
    template = next((s for s in scenarios if s.id == example), None)
    topic_options = sorted({tag for r in org.responsibilities for tag in r.tags} | (set(template.impact_tags) if template else set()))
    with st.form(f'scenario-{base.revision}-{example}'):
        name = st.text_input('Idea title', value=template.name if template else '')
        description = st.text_area('What would change?', value=template.description if template else '')
        st.caption('Choose the scope explicitly. Free-text descriptions are recorded but not interpreted by this offline engine.')
        tags = st.multiselect('Affected topics', topic_options, default=template.impact_tags if template else [])
        extra = st.text_input('Other topics — separate with commas', help='Unknown topics will appear as gaps rather than disappear.')
        assets = st.multiselect('Affected assets', options(org.assets), default=template.asset_ids if template else [],
                               format_func=lambda key: label(org.assets, key))
        processes = st.multiselect('Affected processes', options(org.processes), default=template.process_ids if template else [],
                                  format_func=lambda key: label(org.processes, key))
        assumptions = st.text_area('What are we assuming? — one per line', value='\n'.join(template.assumptions) if template else '')
        submitted = st.form_submit_button('Map operational questions', type='primary')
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
        st.caption('Saved result below. Changes to the idea or knowledge take effect when you map again.')
        show_run(store, store.load(st.session_state['active_run']))


def change_history(registry: Registry, store: Store):
    st.title('How organizational knowledge changed')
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
    st.set_page_config(page_title='Transdev · Operational Sounding Board', page_icon='↗', layout='wide')
    try:
        store = Store(os.environ.get('TRANSDEV_DB', 'local/analyses.sqlite3'))
        registry = Registry(store)
        if not registry.history():
            registry.initialize(Organization.model_validate_json((ROOT / 'data/personas/roles.json').read_text()))
        if 'registry_base' not in st.session_state:
            st.session_state['registry_base'] = registry.load().model_dump()
        base = Revision.model_validate(st.session_state['registry_base'])
        with st.sidebar:
            st.title('Transdev')
            st.caption('DIGITAL SOUNDING BOARD')
            page = st.radio('Workspace', ['Explore an idea', 'Organization', 'Saved reviews', 'Change history'])
            st.divider()
            st.caption(f'Knowledge revision {base.revision} · offline rules')
            if st.button('Refresh knowledge'):
                st.session_state['registry_base'] = registry.load().model_dump()
                st.rerun()
            st.info('Illustrative organization. User edits are unverified inputs. No real Transdev evidence is included.')
        if 'notice' in st.session_state:
            st.success(st.session_state.pop('notice'))
        if page == 'Organization':
            edit_registry(registry, base)
        elif page == 'Change history':
            change_history(registry, store)
        elif page == 'Saved reviews':
            st.title('Return to an operational review')
            runs = store.list_runs()
            if runs:
                run_id = st.selectbox('Saved analysis', [row['id'] for row in runs],
                                       format_func=lambda key: next(f"{row['name']} · {key[:12]}" for row in runs if row['id'] == key))
                show_run(store, store.load(run_id))
            else:
                st.info('Map an idea first. Its questions and reviews will be saved here.')
        else:
            explore(store, base)
    except (OSError, sqlite3.Error) as error:
        st.error(f'Local data could not be accessed: {error}')
        st.stop()
