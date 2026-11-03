"""Reviewable scope assistance; no implicit acceptance of generated inferences."""
import os
import streamlit as st
from pathlib import Path
from .models import InnovationIdea, Scenario
from .providers import OllamaProvider
from .reasoning import propose_scope, review_scope, analyze_reviewed_scope
from .presentation import section_heading


def local_provider():
    return OllamaProvider(model=os.environ.get('TRANSDEV_MODEL', 'qwen3:0.6b'),
                          endpoint=os.environ.get('TRANSDEV_MODEL_URL', 'http://127.0.0.1:11434'))


def guided_review(store, base, display_error):
    stage = st.session_state.get('idea_review_stage', 'idea')
    if stage == 'done':
        st.caption('Review saved. Potential impacts remain hypotheses to investigate.')
        if st.button('Review another idea'):
            for key in ['scope_draft_id', 'scope_example', 'idea_review_stage', 'active_run', 'idea_input']:
                st.session_state.pop(key, None)
            st.rerun()
        return
    if stage == 'idea':
        st.caption('1 · Describe the idea   →   2 · Check who it affects   →   3 · Read the feedback')
        examples = [Scenario.model_validate_json(path.read_text()) for path in
                    sorted((Path(__file__).resolve().parents[1] / 'data/scenarios').glob('*.json'))]
        previous_example = (st.session_state.get('scope_example') or {}).get('id', 'custom')
        example_options = ['custom'] + [s.id for s in examples]
        example = st.selectbox('Start with an example', example_options, index=example_options.index(previous_example),
            format_func=lambda key: 'Your own idea' if key == 'custom' else
            next(s.name + ' (illustrative)' for s in examples if s.id == key))
        template = next((s for s in examples if s.id == example), None)
        initial = (st.session_state.get('idea_input', {}) if example == previous_example and 'idea_input' in st.session_state
                   else template.model_dump() if template else {})
        with st.form('propose-scope-' + example):
            section_heading('01', 'What is your idea?')
            name = st.text_input('Proposal title', value=initial.get('name', ''), placeholder='A short name for the idea')
            description = st.text_area('Describe the operational change', value=initial.get('description', ''), height=140,
                placeholder='What would change, where would it happen, and who might notice?')
            with st.expander('Assumptions and unknowns (optional)'):
                assumptions = st.text_area('Assumptions you are making',
                    value='\n'.join(initial.get('assumptions', [])), placeholder='One per line; these remain assumptions.')
            submitted = st.form_submit_button('Continue to affected perspectives', type='primary')
        with st.expander('Suggestion settings (optional)'):
            method = st.selectbox('Scope suggestions', ['offline', 'local'],
                format_func=lambda key: 'Use matching terms (offline)' if key == 'offline' else 'Experimental local model')
            st.caption('Offline matching uses words in the idea, not semantic understanding. Model suggestions are experimental and must be checked.')
        scopes = store.list_scopes()
        if scopes:
            with st.expander('Continue an unfinished idea'):
                scope_id = st.selectbox('Saved scope draft', [row['id'] for row in scopes],
                    format_func=lambda key: next(f"{row['name']} · {key[:8]}" for row in scopes if row['id'] == key))
                if st.button('Open scope draft'):
                    st.session_state['scope_draft_id'] = scope_id
                    st.session_state.pop('scope_example', None)
                    st.session_state['idea_review_stage'] = 'scope'
                    st.rerun()
    else:
        submitted = False
    if submitted:
        try:
            idea = InnovationIdea(id='user-idea', name=name.strip(), description=description.strip(),
                                  assumptions=[line.strip() for line in assumptions.splitlines() if line.strip()])
            with st.spinner('Working through the scope…'):
                draft = propose_scope(base.organization, idea, local_provider() if method == 'local' else None,
                                      audit=store.record_generation)
            store.save_scope(draft)
        except ValueError as error:
            display_error(error)
        else:
            st.session_state['scope_draft_id'] = draft.id
            st.session_state['scope_example'] = template.model_dump() if template else None
            st.session_state['idea_input'] = idea.model_dump()
            st.session_state['idea_review_stage'] = 'scope'
            st.rerun()
    if st.session_state.get('idea_review_stage') != 'scope' or 'scope_draft_id' not in st.session_state:
        return
    draft = store.load_scope(st.session_state['scope_draft_id'])
    if st.button('Edit the idea'):
        st.session_state['idea_input'] = draft.idea.model_dump()
        st.session_state['idea_review_stage'] = 'idea'
        st.rerun()
    st.caption('Step 2 of 3 · Confirm the people and topics to consider')
    section_heading('02', 'Who could this affect?')
    st.subheader(draft.idea.name)
    st.write(draft.idea.description)
    st.caption('This review applies to the saved idea above. To change its description, propose a new scope.')
    if draft.organization != base.organization:
        st.warning('This draft uses an earlier organization snapshot. Propose a new scope to use the current knowledge.')
    with st.expander('How these suggestions were prepared'):
        st.caption('Suggestions are context for your review, not evidence of benefits or likely outcomes.')
        st.write(draft.proposal.summary)
        if draft.generation:
            st.caption(f'Proposed by {draft.generation.model}. Inferred scope is a hypothesis, not evidence.')
        else:
            st.caption('Literal registry matches only; no semantic reasoning or model call.')
        if draft.proposal.items:
            st.dataframe([dict(Kind=item.kind, Topic=item.value,
                Basis='Mentioned in the idea' if item.basis == 'explicit' else 'Inferred hypothesis',
                Quote=item.input_quote, Why=item.rationale) for item in draft.proposal.items], hide_index=True, width='stretch')
        for question in draft.proposal.open_questions:
            st.text('Open question: ' + question)
    org = draft.organization
    example_scope = st.session_state.get('scope_example') or {}
    def defaults(kind):
        field = {'tag': 'impact_tags', 'asset': 'asset_ids', 'process': 'process_ids'}.get(kind)
        return example_scope.get(field, []) if field and example_scope else [item.value for item in draft.proposal.items if item.kind == kind]
    if example_scope:
        st.caption('The illustrative example supplies starting topics below. Confirm or change them; they are not an independently inferred scope.')
    topic_options = sorted({tag for r in org.responsibilities for tag in r.tags} | set(defaults('tag')))
    with st.form(f'approve-scope-{draft.id}'):
        st.caption('Keep, remove or add scope. Selecting a broad asset may reach many of its responsibility owners.')
        tags = st.multiselect('Reviewed topics', topic_options, default=defaults('tag'),
                              format_func=lambda value: value.replace('_', ' ').capitalize())
        with st.expander('Assets and processes (optional)'):
            assets = st.multiselect('Reviewed assets', [a.id for a in org.assets], default=defaults('asset'),
                                format_func=lambda key: next(a.name for a in org.assets if a.id == key))
            processes = st.multiselect('Reviewed processes', [p.id for p in org.processes], default=defaults('process'),
                                   format_func=lambda key: next(p.name for p in org.processes if p.id == key))
        reviewer = st.text_input('Scope reviewed by', help='Your name records who confirmed these selections; it does not verify the findings.')
        with st.expander('Other topics and review note (optional)'):
            extra = st.text_input('Uncovered topics to investigate', value=', '.join(defaults('gap')),
                help='Separate with commas. Missing organizational knowledge remains visible.')
            comment = st.text_area('Scope review note', placeholder='Explain any corrections or exclusions worth retaining.')
        with st.expander('Analysis settings (optional)'):
            depth = st.selectbox('Create the brief with', ['rules', 'local'], index=0,
                format_func=lambda key: 'Offline responsibility review' if key == 'rules' else 'Include experimental local-model hypotheses')
        approved = st.form_submit_button('Confirm selections & create review', type='primary')
    if approved:
        try:
            review = review_scope(draft, tags=tags + [tag.strip() for tag in extra.split(',') if tag.strip()],
                assets=assets, processes=processes, reviewer=reviewer, comment=comment)
            store.record_scope_review(review)
            with st.spinner('Preparing questions for the people involved…'):
                run = analyze_reviewed_scope(review, local_provider() if depth == 'local' else None,
                                             audit=store.record_generation)
            store.save(run)
        except ValueError as error:
            display_error(error)
        else:
            st.session_state['active_run'] = run.id
            st.session_state['idea_review_stage'] = 'done'
            st.rerun()
