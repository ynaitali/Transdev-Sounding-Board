"""Source library and explicit human passage review; no document instructions execute."""
from datetime import date
from html import escape
import streamlit as st
from .evidence import EvidenceStore, SourceInput, SourceBinding, EvidenceJudgment, SourceVersion, decode_source

PROVENANCE = {'illustrative': 'Illustrative · fictional example', 'user_supplied': 'User supplied · unverified',
              'public_reference': 'Public reference · as supplied'}
RELATIONS = {'context': 'Provides context', 'supports': 'Supports the specified claim',
             'contradicts': 'Contradicts the specified claim', 'not_relevant': 'Withdraw this relationship'}


def source_caption(document):
    return f'{PROVENANCE[document.provenance]} · document date {document.document_date or "unknown"} · version {document.revision}'


def library(store, org, display_error):
    evidence = EvidenceStore(store)
    with st.container(key='evidence-workspace'):
        st.title('Evidence library')
        st.write('Keep the source behind a question. Import local text, inspect passages and link them during a finding review.')
        browse, add = st.tabs(['Sources', 'Import source'], key='source-library-tabs', on_change='rerun')
        with add:
            st.caption('UTF-8 .txt or .md, up to 256 KB. Content stays in your local database. No URLs are fetched and no text is sent to a model.')
            documents = evidence.list_sources(org.id)
            update = st.selectbox('Import as', ['new'] + [d.id for d in documents],
                format_func=lambda key: 'New source' if key == 'new' else 'New version of ' + next(d.title for d in documents if d.id == key))
            previous = next((d for d in documents if d.id == update), None)
            # Pin the edit base once; a second browser cannot silently replace it.
            if previous:
                pinned = st.session_state.setdefault('source-edit-' + previous.source_id, previous.model_dump())
                previous = SourceVersion.model_validate(pinned)
                if st.button('Reload latest version'):
                    st.session_state['source-edit-' + previous.source_id] = evidence.latest(previous.source_id).model_dump()
                    st.rerun()
            upload = st.file_uploader('Source file (optional)', type=['txt', 'md'], max_upload_size=1, key='source-upload-' + update)
            body = previous.body if previous else ''
            if upload:
                try:
                    body = decode_source(upload.name, upload.getvalue())
                except ValueError as error:
                    display_error(error)
                    return
            with st.form('source-import-' + update + (str(previous.revision) if previous else ''), border=False):
                title = st.text_input('Source title', value=previous.title if previous else '')
                text = st.text_area('Source text', value=body, height=220, help='Paste text here or inspect the uploaded text. Markdown is stored literally.')
                left, right = st.columns(2)
                provenance = left.selectbox('Provenance', list(PROVENANCE),
                    index=list(PROVENANCE).index(previous.provenance) if previous else 0, format_func=PROVENANCE.get)
                document_date = right.date_input('Document date (leave blank if unknown)',
                    value=date.fromisoformat(previous.document_date) if previous and previous.document_date else None)
                reference = st.text_input('Source reference', value=previous.reference if previous else '',
                    help='Document name, origin or URL for traceability. This app does not fetch the reference.')
                importer = st.text_input('Imported by', value='')
                bindings = []
                for kind, entities in [('responsibility', org.responsibilities), ('asset', org.assets), ('process', org.processes)]:
                    selected = st.multiselect('Linked ' + {'responsibility': 'responsibilities', 'asset': 'assets', 'process': 'processes'}[kind],
                        [e.id for e in entities], default=[b.target_id for b in previous.bindings if b.kind == kind and b.target_id in {e.id for e in entities}] if previous else [],
                        format_func=lambda key, entities=entities: next(e.name for e in entities if e.id == key))
                    bindings.extend(SourceBinding(kind=kind, target_id=key) for key in selected)
                save = st.form_submit_button('Save source version' if previous else 'Import source', type='primary')
            if save:
                try:
                    saved = evidence.import_source(SourceInput(title=title, body=text, provenance=provenance,
                        reference=reference, imported_by=importer, document_date=document_date.isoformat() if document_date else None, bindings=bindings),
                        org, source_id=previous.source_id if previous else None, expected_revision=previous.revision if previous else None)
                except ValueError as error:
                    display_error(error)
                else:
                    st.success(f'Saved {saved.title}, version {saved.revision}. Sources are not automatically verified evidence.')
        with browse:
            query = st.text_input('Search source text', placeholder='Search words in current sources')
            matches = evidence.search(org.id, query, limit=40)
            if not matches:
                st.info('No passages found. Import a source or try a different search term.')
            else:
                chosen = st.selectbox('Passage', range(len(matches)), format_func=lambda i:
                    f'{matches[i].document.title} · lines {matches[i].passage.line_start}–{matches[i].passage.line_end}')
                match = matches[chosen]
                st.html('<h3>' + escape(match.document.title) + '</h3>')
                st.caption(source_caption(match.document))
                st.text(match.passage.text)
                st.caption(match.match_reason)
                with st.expander('Provenance & complete document'):
                    st.text(f'Reference: {match.document.reference}\nImported by: {match.document.imported_by}\nImported at: {match.document.imported_at}\nSHA-256: {match.document.content_sha256}')
                    st.text('Organizational links: ' + (', '.join(f'{b.kind}: {b.target_id}' for b in match.document.bindings) or 'none'))
                    st.text(match.document.body)
                    st.caption('Saved versions: ' + ', '.join(str(d.revision) for d in evidence.history(match.document.source_id)))


def finding_evidence(store, run, display_error):
    evidence = EvidenceStore(store)
    with st.container(key='finding-evidence'):
        st.write('Review a source against a specific claim. A matching passage is a candidate, not proof.')
        if not run.findings:
            st.info('This analysis has no findings to link. Review its scope first.')
            return
        finding = st.selectbox('Finding to investigate', run.findings, format_func=lambda f: f'{f.category.capitalize()} · {f.consequence}', key='evidence-finding-' + run.id)
        left, right = st.columns([1, 1.35], gap='large')
        with left:
            st.subheader('The question')
            st.text(finding.consequence)
            st.caption('Hypothesis · human source judgments do not verify this consequence.')
            for question in finding.open_questions:
                st.text(question)
            st.text('Validation: ' + finding.validation_action)
        with right:
            st.subheader('Source passages')
            query = st.text_input('Find a passage', key='passage-query-' + run.id)
            scoped = st.checkbox('Only sources linked to this responsibility', value=bool(finding.responsibility_id), key='passage-scope-' + run.id)
            bindings = [SourceBinding(kind='responsibility', target_id=finding.responsibility_id)] if scoped and finding.responsibility_id else None
            matches = evidence.search(run.organization.id, query, bindings=bindings)
            if not matches:
                st.info('No passages in this scope. Search all sources or import one in Evidence library.')
            else:
                candidates = {match.passage.id: match for match in matches}
                selected = st.selectbox('Candidate passage', list(candidates), format_func=lambda key:
                    f'{candidates[key].document.title} · L{candidates[key].passage.line_start}–{candidates[key].passage.line_end}', key='candidate-' + run.id + finding.id)
                match = candidates[selected]
                st.caption(source_caption(match.document))
                st.text(match.passage.text)
                with st.form('evidence-judgment-' + run.id + finding.id + match.passage.id, border=False):
                    claim = st.text_area('Specific claim being assessed', value=finding.consequence, height=85)
                    quotation = st.text_area('Exact quotation', value=match.passage.text, height=110)
                    relation = st.selectbox('Your judgment', list(RELATIONS), format_func=RELATIONS.get)
                    rationale = st.text_area('Why does this passage matter?', height=85)
                    reviewer = st.text_input('Evidence reviewer')
                    submitted = st.form_submit_button('Save evidence judgment', type='primary')
                if submitted:
                    try:
                        evidence.judge(EvidenceJudgment(run_id=run.id, finding_id=finding.id, passage_id=match.passage.id,
                            claim=claim, quotation=quotation, relation=relation, rationale=rationale, reviewer=reviewer))
                    except ValueError as error:
                        display_error(error)
                    else:
                        st.session_state['notice'] = 'Judgment saved with its original quotation and source version. The finding remains a hypothesis.'
                        st.rerun()
        st.divider()
        st.subheader('Recorded evidence judgments')
        bundle = evidence.bundle(run.id)
        current = bundle.current_reviews(finding.id)
        if not current:
            st.caption('No source judgments recorded for this finding.')
        for review in current:
            document = next(d for d in bundle.documents if d.id == review.version_id)
            st.text(f'{RELATIONS[review.relation]} · {review.reviewer}')
            st.text('Claim: ' + review.claim)
            st.text(review.quotation)
            st.text(f'{document.title} · L{review.line_start}–{review.line_end}')
            st.caption(source_caption(document))
            st.text('Reason: ' + review.rationale)
            if evidence.latest(document.source_id).id != document.id:
                st.warning('A newer source version exists. This judgment retains the version originally reviewed.')
            with st.expander('Revise or withdraw this judgment'):
                st.caption('Same reviewer, claim and passage supersedes that reviewer’s prior judgment. Other reviewers’ judgments remain visible. Names are self-declared in this local prototype.')
                with st.form('revise-evidence-' + review.id, border=False):
                    relation = st.selectbox('Revised judgment', list(RELATIONS), index=list(RELATIONS).index(review.relation), format_func=RELATIONS.get)
                    reviewer = st.text_input('Reviewer name', value=review.reviewer)
                    rationale = st.text_area('Reason for revision')
                    save = st.form_submit_button('Save judgment revision')
                if save:
                    try:
                        evidence.judge(EvidenceJudgment(run_id=run.id, finding_id=review.finding_id,
                            passage_id=review.passage_id, claim=review.claim, quotation=review.quotation,
                            reviewer=reviewer, rationale=rationale, relation=relation))
                    except ValueError as error:
                        display_error(error)
                    else:
                        st.session_state['notice'] = 'Judgment revision saved. Earlier events remain in history.'
                        st.rerun()
        history = [r for r in bundle.reviews if r.finding_id == finding.id]
        if history:
            with st.expander('Evidence judgment history'):
                for review in history:
                    st.text(f'{review.created_at} · {review.reviewer} · {RELATIONS[review.relation]}\n{review.rationale}')
