"""Reviewable scope assistance; no implicit acceptance of generated inferences."""
import os
import streamlit as st
from .models import InnovationIdea
from .providers import OllamaProvider
from .reasoning import propose_scope, review_scope, analyze_reviewed_scope
from .presentation import section_heading, field_guide


def local_provider():
    return OllamaProvider(model=os.environ.get('TRANSDEV_MODEL', 'qwen3:0.6b'),
                          endpoint=os.environ.get('TRANSDEV_MODEL_URL', 'http://127.0.0.1:11434'))


def guided_review(store, base, display_error):
    st.write('Describe the change first. Review the proposed scope before creating the consultation brief.')
    scopes = store.list_scopes()
    if scopes:
        with st.expander('Resume a saved scope draft'):
            scope_id = st.selectbox('Saved scope draft', [row['id'] for row in scopes],
                format_func=lambda key: next(f"{row['name']} · {key[:8]}" for row in scopes if row['id'] == key))
            if st.button('Open scope draft'):
                st.session_state['scope_draft_id'] = scope_id
    input_area, guide = st.columns([2.1, 1], gap='large')
    with guide:
        field_guide()
    with input_area:
        method = st.selectbox('Scope suggestions', ['offline', 'local'],
            format_func=lambda key: 'Match registry terms (no model)' if key == 'offline' else 'Reason with the local model')
        if method == 'local':
            st.caption('Uses a model on this computer. The default small model is experimental; check every proposed implication.')
        with st.form('propose-scope'):
            section_heading('01', 'Describe the proposal')
            name = st.text_input('Proposal title', placeholder='For example: an equipment change in buses')
            description = st.text_area('Describe the operational change', height=140,
                placeholder='What would be introduced or changed? Where, and for whom?')
            assumptions = st.text_area('Assumptions you are making', placeholder='One per line; these remain assumptions.')
            submitted = st.form_submit_button('Propose scope for review', type='primary')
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
    if 'scope_draft_id' not in st.session_state:
        return
    draft = store.load_scope(st.session_state['scope_draft_id'])
    st.divider()
    section_heading('02', 'Check the scope before analysis')
    st.subheader(draft.idea.name)
    st.write(draft.idea.description)
    st.caption('This review applies to the saved idea above. To change its description, propose a new scope.')
    if draft.organization != base.organization:
        st.warning('This draft uses an earlier organization snapshot. Propose a new scope to use the current knowledge.')
    with st.expander('Suggestion note — unverified'):
        st.caption('This note is an unverified description, not evidence of benefits or likely outcomes.')
        st.write(draft.proposal.summary)
    if draft.generation:
        st.caption(f'Proposed by {draft.generation.model}. Inferred scope is a hypothesis, not evidence.')
    else:
        st.caption('Literal registry matches only; no semantic reasoning or model call. Add missing scope below.')
    if draft.proposal.items:
        st.dataframe([dict(Kind=item.kind, Topic=item.value,
            Basis='Mentioned in the idea' if item.basis == 'explicit' else 'Inferred hypothesis',
            Quote=item.input_quote, Why=item.rationale) for item in draft.proposal.items], hide_index=True, width='stretch')
    else:
        st.info('No literal registry terms matched. Choose the relevant topics below, or try the local model.')
    for question in draft.proposal.open_questions:
        st.write('Open question: ' + question)
    org = draft.organization
    defaults = lambda kind: [item.value for item in draft.proposal.items if item.kind == kind]
    topic_options = sorted({tag for r in org.responsibilities for tag in r.tags})
    with st.form(f'approve-scope-{draft.id}'):
        st.caption('Keep, remove or add scope. Selecting a broad asset may reach many of its responsibility owners.')
        tags = st.multiselect('Reviewed topics', topic_options, default=defaults('tag'),
                              format_func=lambda value: value.replace('_', ' ').capitalize())
        assets = st.multiselect('Reviewed assets', [a.id for a in org.assets], default=defaults('asset'),
                                format_func=lambda key: next(a.name for a in org.assets if a.id == key))
        processes = st.multiselect('Reviewed processes', [p.id for p in org.processes], default=defaults('process'),
                                   format_func=lambda key: next(p.name for p in org.processes if p.id == key))
        extra = st.text_input('Uncovered topics to investigate', value=', '.join(defaults('gap')),
                              help='Separate with commas. These appear as coverage gaps, never as invented organizational owners.')
        reviewer = st.text_input('Scope reviewed by')
        comment = st.text_area('Scope review note', placeholder='Explain any corrections or exclusions worth retaining.')
        depth = st.selectbox('Create the brief with', ['rules', 'local'], index=1 if draft.generation else 0,
            format_func=lambda key: 'Responsibility questions (no model)' if key == 'rules' else 'Responsibility questions + local model hypotheses')
        approved = st.form_submit_button('Confirm scope & create review', type='primary')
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
            st.success('Scope reviewed and brief saved. All potential consequences still need validation.')
