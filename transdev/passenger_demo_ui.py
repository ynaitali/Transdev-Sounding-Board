"""Small source-context comparison, kept separate from model generation and grading."""
import streamlit as st

from .passenger_demo import Design, load_catalog, review_design, save_review, saved_reviews, report
from .presentation import page_header


def main(store, organization, display_error):
    with st.container(key='passenger-demo'):
        page_header('SOURCE-CONTEXT DEMO', 'Passenger information designs',
                    'Compare how two designs address different access needs and driver tasks.')
        st.caption('Illustrative perspectives, not Transdev profiles. Public UK source context informs explicit rules; implications remain hypotheses. No model is used.')
        catalog = load_catalog()
        templates = {d.id: d for d in catalog.variants}
        choice = st.selectbox('Design to review', list(templates), format_func=lambda key: templates[key].name)
        design = templates[choice]
        if st.checkbox('Try different design settings'):
            st.caption('Specify what the proposal includes. Unknown stays unknown; no features are inferred from free text.')
            left, middle, right = st.columns(3)
            states = ['yes', 'no', 'unknown']
            audio = left.selectbox('Audible stop information', states, index=states.index(design.audio), key='passenger-audio-' + choice)
            visual = middle.selectbox('Visible stop information', states, index=states.index(design.visual), key='passenger-visual-' + choice)
            triggers = ['manual', 'automatic', 'unknown']
            trigger = right.selectbox('Announcement trigger', triggers, index=triggers.index(design.trigger), key='passenger-trigger-' + choice)
            design = Design(id='custom', name='Custom illustrative information design', audio=audio, visual=visual, trigger=trigger)
        review = review_design(catalog, design, organization)
        st.write(f'Proposal: audible information — {design.audio}; visible information — {design.visual}; trigger — {design.trigger}.')
        st.caption('Audibility, readability, timing and reliability have not been tested. The UK materials are context, not Dutch legal requirements.')
        for row in review.perspectives:
            st.divider()
            st.subheader(row.need.perspective)
            st.caption(row.need.context)
            st.text(row.outcome.summary)
            st.markdown('**Possible benefit — conditional**')
            st.text(row.outcome.possible_benefit)
            st.markdown('**Concern to investigate**')
            st.text(row.outcome.concern)
            st.markdown('**Still unknown**')
            for item in row.outcome.unknowns:
                st.text('• ' + item)
            st.markdown('**Next check**')
            st.text(row.outcome.next_check)
            with st.expander('Source and reasoning — ' + row.need.perspective):
                st.text('Curated need/task: ' + row.need.need)
                st.text(row.need.interpretation)
                st.write(row.source.publisher + ' · ' + row.source.title)
                st.text('Selected source excerpt (PDF line breaks normalized):')
                st.text(row.source.excerpt)
                st.link_button('Read original source', row.source.url)
                st.text(row.source.locator)
                st.caption('Source date: ' + (row.source.document_date or 'unknown') + '; retrieved: ' + catalog.retrieved_on)
                st.text(row.source.scope)
                st.caption(f'Rule {row.rule_id}: {row.feature}={row.selected_state}. Developer-authored applicability assumption; no human source-support judgment is pre-filled.')
                st.caption('Excerpt SHA-256: ' + row.source.excerpt_sha256)
        st.divider()
        with st.expander('Compare the two starting designs'):
            variants = [review_design(catalog, item, organization) for item in catalog.variants]
            st.dataframe([dict(Perspective=a.need.perspective, A=a.outcome.summary, B=b.outcome.summary)
                          for a, b in zip(variants[0].perspectives, variants[1].perspectives)],
                         hide_index=True, width='stretch')
            st.caption('Only the hearing-loss and driver rules change between A and B. Audio is included in both; no improved audibility is inferred.')
        with st.expander('Operational checks retained', expanded=True):
            st.caption('Unchanged responsibility rules, not source-verified passenger outcomes. Keep these safety and operational questions in the review.')
            for finding in review.operational_review.findings:
                st.text(finding.category.upper() + ' — ' + finding.consequence)
                for question in finding.open_questions:
                    st.text(question)
        if st.button('Save this demo review', type='primary'):
            try:
                save_review(store, review)
            except ValueError as error:
                display_error(error)
            else:
                st.success('Demo snapshot saved with its design, source excerpts and rules. No hypothesis was verified.')
        left, right = st.columns(2)
        left.download_button('Download passenger brief', report(review), file_name=f'passenger-{review.id[:12]}.md', mime='text/markdown')
        right.download_button('Download source-context record', review.model_dump_json(indent=2),
                              file_name=f'passenger-{review.id[:12]}.json', mime='application/json')
        history = saved_reviews(store)
        if history:
            with st.expander('Previously saved passenger demos'):
                selected = st.selectbox('Saved passenger demo', list(range(len(history))),
                    format_func=lambda index: history[index].design.name + ' · ' + history[index].id[:12])
                saved = history[selected]
                st.caption('Frozen design, excerpts, source dates and rules from when this snapshot was saved. Current edits do not replace it.')
                st.text(report(saved))
