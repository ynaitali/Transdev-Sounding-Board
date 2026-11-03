import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None
from transdev.registry import Registry
from transdev.store import Store

ROOT = Path(__file__).resolve().parents[1]

def widget(elements, label, index=0):
    return [element for element in elements if element.label == label][index]

@unittest.skipIf(AppTest is None, 'Install the ui extra to run interface tests')
class InterfaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = f'{self.temp.name}/ui.sqlite3'
        env = patch.dict(os.environ, {'TRANSDEV_DB': self.path})
        env.start(); self.addCleanup(env.stop)
        self.app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=15).run()
        self.assertFalse(self.app.exception)
        widget(self.app.selectbox, 'Review workflow').set_value('manual').run()

    def page(self, name):
        self.app.sidebar.radio[0].set_value(name).run()
        self.assertFalse(self.app.exception)

    def test_registry_names_render_literally_in_markdown(self):
        from transdev.presentation import markdown_literal
        self.assertEqual(markdown_literal('Ops *lead* [x](y) #1'), r'Ops \*lead\* \[x\]\(y\) \#1')

    def test_idea_review_and_saved_export_workflow(self):
        widget(self.app.selectbox, 'Start with').set_value('fragrance_dispenser').run()
        widget(self.app.button, 'Map operational questions').click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.metric[0].value, '6')
        self.assertTrue(any('HYPOTHESIS' in c.value for c in self.app.caption))
        guidance = [m.value for m in self.app.markdown]
        self.assertIn('**Involve before any pilot:** Drivers · Safety assurance', guidance)
        self.assertTrue(any('does not predict attitude' in c.value for c in self.app.caption))
        widget(self.app.selectbox, 'Decision').set_value('dismiss')
        widget(self.app.text_input, 'Your name').set_value('Test reviewer')
        widget(self.app.text_area, 'Review note').set_value('Needs evidence before pilot')
        widget(self.app.button, 'Save review').click().run()
        self.assertFalse(self.app.exception)
        store = Store(self.path); run_id = store.list_runs()[0]['id']
        self.assertEqual(store.reviews(run_id)[0].decision, 'dismiss')
        self.assertTrue(any('SAFETY' in exp.label and 'dismiss' in exp.label for exp in self.app.expander))
        self.page('Saved reviews')
        self.assertEqual(self.app.metric[0].value, '6')
        self.assertTrue(all(f.evidence_status == 'hypothesis' for f in store.load(run_id).findings))

    def test_persona_create_edit_remove_and_required_audit(self):
        self.page('Organization')
        widget(self.app.text_input, 'Stakeholder name').set_value('Depot supervisor')
        widget(self.app.multiselect, 'Responsibilities').set_value(['cleaning'])
        widget(self.app.button, 'Save stakeholder').click().run()
        self.assertTrue(self.app.error)  # audit fields are required
        widget(self.app.text_input, 'Your name', 0).set_value('Administrator')
        widget(self.app.text_input, 'Why are you changing this?', 0).set_value('Add consultation owner')
        widget(self.app.button, 'Save stakeholder').click().run()
        self.assertFalse(self.app.exception)
        registry = Registry(Store(self.path))
        self.assertEqual(registry.load().revision, 2)
        created_id = next(p.id for p in registry.load().organization.personas if p.name == 'Depot supervisor')
        widget(self.app.selectbox, 'Stakeholder to edit').set_value(created_id).run()
        self.assertEqual(widget(self.app.text_input, 'Stakeholder name').value, 'Depot supervisor')
        widget(self.app.text_input, 'Stakeholder name').set_value('Depot coordinator')
        widget(self.app.text_input, 'Your name', 0).set_value('Administrator')
        widget(self.app.text_input, 'Why are you changing this?', 0).set_value('Clarify remit')
        widget(self.app.button, 'Save stakeholder').click().run()
        self.assertEqual(registry.load().revision, 3)
        widget(self.app.text_input, 'Your name', 0).set_value('Administrator')
        widget(self.app.text_input, 'Why are you changing this?', 0).set_value('Remove duplicate role')
        widget(self.app.button, 'Remove stakeholder').click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(registry.load().revision, 4)
        self.assertNotIn(created_id, [p.id for p in registry.load().organization.personas])
        self.page('Change history')
        self.assertTrue(self.app.dataframe)

    def test_stale_editor_is_blocked_and_refresh_recovers(self):
        self.page('Organization')
        registry = Registry(Store(self.path))
        original = registry.load()
        raw = original.organization.model_dump(); raw['personas'][0]['name'] = 'Updated elsewhere'
        from transdev.models import Organization
        registry.save(Organization.model_validate(raw), expected_revision=1, editor='Other editor', reason='Change owner')
        widget(self.app.selectbox, 'Stakeholder to edit').set_value('workshop').run()
        self.assertEqual(widget(self.app.text_input, 'Stakeholder name').value, 'Fleet maintenance')
        widget(self.app.text_input, 'Your name', 0).set_value('Administrator')
        widget(self.app.text_input, 'Why are you changing this?', 0).set_value('Stale update')
        widget(self.app.button, 'Save stakeholder').click().run()
        self.assertTrue(any('another session' in error.value for error in self.app.error))
        self.assertEqual(registry.load().revision, 2)
        widget(self.app.button, 'Refresh knowledge').click().run()
        self.assertEqual(widget(self.app.text_input, 'Stakeholder name').value, 'Updated elsewhere')

    def test_invalid_relationship_removal_is_blocked(self):
        self.page('Organization')
        widget(self.app.selectbox, 'Responsibility to edit').set_value('maintenance').run()
        widget(self.app.text_input, 'Your name', 1).set_value('Administrator')
        widget(self.app.text_input, 'Why are you changing this?', 1).set_value('Attempt removal')
        widget(self.app.button, 'Remove responsibility').click().run()
        self.assertTrue(self.app.error)
        self.assertEqual(Registry(Store(self.path)).load().revision, 1)

    def test_responsibility_handoff_directory_and_change_preview(self):
        widget(self.app.selectbox, 'Start with').set_value('workshop_shift').run()
        widget(self.app.button, 'Map operational questions').click().run()
        self.page('Organization')
        widget(self.app.text_input, 'Responsibility name').set_value('Workshop staffing')
        widget(self.app.text_input, 'Topics — separate with commas').set_value('maintenance_roster')
        widget(self.app.text_area, 'Question to investigate').set_value('Who checks shift capacity?')
        widget(self.app.text_area, 'Possible consequence — hypothesis').set_value('Maintenance could be understaffed.')
        widget(self.app.text_input, 'Your name', 1).set_value('Administrator')
        widget(self.app.text_input, 'Why are you changing this?', 1).set_value('Cover the roster gap')
        widget(self.app.button, 'Save responsibility').click().run()
        registry = Registry(Store(self.path))
        responsibility = next(r for r in registry.load().organization.responsibilities if r.name == 'Workshop staffing')
        widget(self.app.selectbox, 'Stakeholder to edit').set_value('workshop').run()
        widget(self.app.multiselect, 'Responsibilities').set_value(['maintenance', responsibility.id])
        widget(self.app.text_input, 'Your name', 0).set_value('Administrator')
        widget(self.app.text_input, 'Why are you changing this?', 0).set_value('Assign consultation owner')
        widget(self.app.button, 'Save stakeholder').click().run()
        widget(self.app.selectbox, 'From responsibility').set_value(responsibility.id)
        widget(self.app.selectbox, 'Requires consultation with').set_value('planning')
        widget(self.app.text_area, 'Why is this handoff needed?').set_value('Confirm vehicle availability.')
        widget(self.app.text_input, 'Your name', 2).set_value('Administrator')
        widget(self.app.text_input, 'Why are you changing this?', 2).set_value('Connect workshop and planning')
        widget(self.app.button, 'Save handoff').click().run()
        widget(self.app.text_input, 'Name').set_value('Operations assurance')
        widget(self.app.text_input, 'Your name', 3).set_value('Administrator')
        widget(self.app.text_input, 'Why are you changing this?', 3).set_value('Add department')
        widget(self.app.button, 'Save item').click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(registry.load().revision, 5)
        self.page('Change history')
        widget(self.app.button, 'Preview consultation changes').click().run()
        self.assertFalse(self.app.exception)
        self.assertTrue(any('Fleet maintenance' == item.value for item in self.app.markdown))
        self.assertTrue(any('Topics still uncovered: none' in item.value for item in self.app.markdown))
        store = Store(self.path)
        self.assertEqual(len(store.list_runs()), 1)  # Preview does not replace saved analysis.
        self.assertEqual(store.load(store.list_runs()[0]['id']).unmatched_tags, ['maintenance_roster'])

    def test_untrusted_names_and_questions_are_text_in_consultation_notes(self):
        from transdev.models import Organization, Scenario
        from transdev.engine import analyze
        registry = Registry(Store(self.path))
        base = registry.load()
        raw = base.organization.model_dump()
        raw['personas'][0]['name'] = '<img src="https://invalid.example/leak" onerror="alert(1)">'
        raw['responsibilities'][0]['question'] = '<script>alert("ignore evidence")</script>'
        revised = Organization.model_validate(raw)
        registry.save(revised, expected_revision=base.revision, editor='Test', reason='Untrusted display input')
        run = analyze(revised, Scenario(id='display-test', name='Display test', description='Hardware change', impact_tags=['hardware']))
        Store(self.path).save(run)
        self.page('Saved reviews')
        notes = [element.proto.body for element in self.app.get('html') if 'consultation-note' in element.proto.body]
        self.assertTrue(any('&lt;img' in note for note in notes))
        self.assertTrue(any('<script>' in element.value for element in self.app.text))
        self.assertFalse(any('<img' in note or '<script>' in note for note in notes))

    def test_guided_scope_requires_review_and_keeps_corrections(self):
        widget(self.app.selectbox, 'Review workflow').set_value('guided').run()
        widget(self.app.text_input, 'Proposal title').set_value('Workshop power equipment')
        widget(self.app.text_area, 'Describe the operational change').set_value('Install hardware with a new power connection.')
        widget(self.app.button, 'Continue to affected perspectives').click().run()
        self.assertFalse(self.app.exception)
        store=Store(self.path)
        self.assertEqual(store.list_runs(),[])
        self.assertEqual(len(store.list_scopes()),1)
        self.assertIn('hardware',widget(self.app.multiselect,'Reviewed topics').value)
        widget(self.app.multiselect,'Reviewed topics').set_value(['hardware'])
        widget(self.app.button,'Confirm selections & create review').click().run()
        self.assertTrue(self.app.error)
        self.assertEqual(store.list_runs(),[])
        widget(self.app.text_input,'Scope reviewed by').set_value('Human reviewer')
        widget(self.app.text_area,'Scope review note').set_value('Removed power pending equipment specifications.')
        widget(self.app.button,'Confirm selections & create review').click().run()
        self.assertFalse(self.app.exception)
        saved=store.load(store.list_runs()[0]['id'])
        self.assertEqual(saved.scenario.impact_tags,['hardware'])
        self.assertIn('power',[item.value for item in saved.scope_review.draft.proposal.items])
        self.assertEqual(saved.scope_review.reviewer,'Human reviewer')

    def test_local_scope_failure_is_visible_without_an_automatic_analysis(self):
        from transdev.providers import ProviderError
        widget(self.app.selectbox, 'Review workflow').set_value('guided').run()
        widget(self.app.selectbox, 'Scope suggestions').set_value('local').run()
        widget(self.app.text_input, 'Proposal title').set_value('New idea')
        widget(self.app.text_area, 'Describe the operational change').set_value('Change onboard equipment.')
        with patch('transdev.guided_ui.local_provider',side_effect=ProviderError('Model unavailable')):
            widget(self.app.button,'Continue to affected perspectives').click().run()
        self.assertFalse(self.app.exception)
        self.assertTrue(any('unavailable' in error.value for error in self.app.error))
        self.assertEqual(Store(self.path).list_runs(),[])

    def test_guided_example_and_back_navigation_preserve_scope_review(self):
        widget(self.app.selectbox, 'Review workflow').set_value('guided').run()
        widget(self.app.selectbox, 'Start with an example').set_value('workshop_shift').run()
        widget(self.app.button, 'Continue to affected perspectives').click().run()
        self.assertFalse(self.app.exception)
        self.assertNotIn('Proposal title', [w.label for w in self.app.text_input])
        self.assertIn('maintenance_roster', widget(self.app.multiselect, 'Reviewed topics').value)
        widget(self.app.button, 'Edit the idea').click().run()
        self.assertEqual(widget(self.app.text_input, 'Proposal title').value, 'Workshop shift scheduling')
        widget(self.app.button, 'Continue to affected perspectives').click().run()
        widget(self.app.text_input, 'Scope reviewed by').set_value('Internal test')
        widget(self.app.multiselect, 'Reviewed topics').set_value(['scheduling', 'maintenance_roster'])
        widget(self.app.button, 'Confirm selections & create review').click().run()
        self.assertFalse(self.app.exception)
        store = Store(self.path)
        saved = store.load(store.list_runs()[0]['id'])
        self.assertIn('maintenance_roster', saved.unmatched_tags)
        self.assertFalse(saved.generations)
        self.assertIn('Review another idea', [b.label for b in self.app.button])
        widget(self.app.button, 'Review another idea').click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(widget(self.app.text_input, 'Proposal title').value, '')
        self.assertEqual(len(store.list_runs()), 1)
