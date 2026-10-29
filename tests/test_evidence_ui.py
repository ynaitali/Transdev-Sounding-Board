import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None
from transdev.store import Store
from transdev.evidence import EvidenceStore
from tests.test_ui import widget
ROOT = Path(__file__).resolve().parents[1]

@unittest.skipIf(AppTest is None, 'Install UI extra')
class EvidenceInterfaceTests(unittest.TestCase):
    def test_import_search_and_review(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'TRANSDEV_DB': directory + '/test.sqlite3'}):
            app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=15).run()
            app.sidebar.radio[0].set_value('Evidence library').run()
            widget(app.text_input, 'Source title').set_value('Fictional mounting note')
            widget(app.text_area, 'Source text').set_value('Illustrative only.\n\nWorkshop checks mounting and power.')
            widget(app.text_input, 'Source reference').set_value('Authored test fixture')
            widget(app.text_input, 'Imported by').set_value('Test reviewer')
            widget(app.multiselect, 'Linked responsibilities').set_value(['maintenance'])
            widget(app.button, 'Import source').click().run()
            self.assertFalse(app.exception)
            self.assertTrue(app.success)
            store = Store(directory + '/test.sqlite3')
            # Inspect through the UI so the test does not assume fixture organization IDs.
            widget(app.text_input, 'Search source text').set_value('mounting').run()
            self.assertTrue(any('mounting' in element.value for element in app.text))
            app.sidebar.radio[0].set_value('Explore an idea').run()
            widget(app.selectbox, 'Review workflow').set_value('manual').run()
            widget(app.selectbox, 'Start with').set_value('fragrance_dispenser').run()
            widget(app.button, 'Map operational questions').click().run()
            self.assertFalse(app.exception)
            selector = widget(app.selectbox, 'Finding to investigate')
            run = store.load(store.list_runs()[0]['id'])
            target = next(f for f in run.findings if f.responsibility_id == 'maintenance')
            selector.set_value(target).run()
            widget(app.text_input, 'Find a passage').set_value('mounting').run()
            self.assertIn('L3–3', widget(app.selectbox, 'Candidate passage').options[0])
            widget(app.text_area, 'Why does this passage matter?').set_value('Fictional installation context; still needs real validation.')
            widget(app.text_input, 'Evidence reviewer').set_value('Test reviewer')
            widget(app.button, 'Save evidence judgment').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(len(EvidenceStore(store).bundle(run.id).reviews), 1)
            widget(app.selectbox, 'Revised judgment').set_value('not_relevant')
            widget(app.text_area, 'Reason for revision').set_value('Withdraw fictional context pending real source material.')
            widget(app.button, 'Save judgment revision').click().run()
            self.assertFalse(app.exception)
            bundle = EvidenceStore(store).bundle(run.id)
            self.assertEqual(len(bundle.reviews), 2)
            self.assertEqual(bundle.current_reviews()[0].relation, 'not_relevant')
            self.assertTrue(all(f.evidence_status == 'hypothesis' for f in store.load(run.id).findings))
