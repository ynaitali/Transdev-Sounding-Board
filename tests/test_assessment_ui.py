import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest=None
from transdev.assessment import AssessmentStore, prepare_packet
from transdev.store import Store
from tests.test_assessment import sample_comparison, sample_rubric

ROOT=Path(__file__).resolve().parents[1]

def widget(elements,label):
    return next(value for value in elements if value.label==label)

@unittest.skipIf(AppTest is None,'Install the ui extra to test the assessment interface')
class AssessmentInterfaceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.db=f'{self.temp.name}/ui.sqlite3'
        env=patch.dict(os.environ,{'TRANSDEV_DB':self.db});env.start();self.addCleanup(env.stop)
        self.lab=AssessmentStore(Store(self.db))
        self.packet=prepare_packet('UI review fixture',[sample_comparison()],[sample_rubric()],seed=3)
        self.lab.save_packet(self.packet)
        self.app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=15).run()
        self.app.sidebar.radio[0].set_value('Assess quality').run()
        self.assertFalse(self.app.exception)

    def test_draft_complete_and_reveal_workflow_keeps_scores_and_identity_honest(self):
        text=' '.join(item.value for item in self.app.caption)
        self.assertNotIn('small-test-model',text)
        widget(self.app.text_input,'Review as').set_value('Automated UI assessor').run()
        widget(self.app.button,'Save assessment draft').click().run()
        self.assertFalse(self.app.exception)
        self.assertIsNone(self.lab.report(self.packet.id)['rows'][0]['counts'])
        widget(self.app.button,'Complete assessment').click().run()
        self.assertTrue(self.app.error)
        self.assertEqual(self.lab.report(self.packet.id)['completed_assessments'],0)
        widget(self.app.selectbox,'Coverage — access').set_value('covered')
        widget(self.app.multiselect,'Supporting findings — access').set_value(['Q01'])
        widget(self.app.text_input,'Coverage explanation — access').set_value('The access question addresses this issue.')
        widget(self.app.selectbox,'Coverage — critical').set_value('missing')
        widget(self.app.text_input,'Coverage explanation — critical').set_value('Critical-part availability is absent.')
        for key in ['Q01','Q02']:
            widget(self.app.selectbox,f'Relevance — {key}').set_value('useful')
            widget(self.app.selectbox,f'Claim framing — {key}').set_value('appropriately_qualified')
            widget(self.app.selectbox,f'Contribution — {key}').set_value('adds_actionable_question')
            widget(self.app.text_input,f'Finding explanation — {key}').set_value('An actionable question for this automated workflow fixture.')
        widget(self.app.button,'Complete assessment').click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.lab.report(self.packet.id)['completed_assessments'],1)
        self.assertTrue(any('critical issues' in item.value for item in self.app.warning))
        widget(self.app.text_input,'Identity reveal recorded by').set_value('Automated UI assessor')
        widget(self.app.button,'Reveal model & method identities').click().run()
        self.assertFalse(self.app.exception)
        self.assertIsNotNone(self.lab.unblinding(self.packet.id))
        self.assertTrue(any('small-test-model' in item.value for item in self.app.caption))
        widget(self.app.button,'Complete assessment').click().run()
        self.assertTrue(self.lab.latest(self.packet.id)[0].was_unblinded)
        self.assertEqual(len(self.lab.history(self.packet.id)),3)

    def test_prepare_packet_freezes_provisional_criteria_without_calling_a_model(self):
        comparison=sample_comparison()
        scenario=json.loads((ROOT/'data/scenarios/fragrance_dispenser.json').read_text())
        comparison['cases'][0]['scenario']=scenario
        path=Path(self.temp.name)/'comparison.json';path.write_text(json.dumps(comparison))
        with patch('transdev.assessment_ui.comparison_files',return_value=[path]):
            self.app.run()
            widget(self.app.multiselect,'Comparison results to assess').set_value([path]).run()
            widget(self.app.text_input,'Review packet name').set_value('New frozen review')
            widget(self.app.text_input,'Checklist author / preparer').set_value('Automated preparer')
            widget(self.app.button,'Freeze review packet').click().run()
        self.assertFalse(self.app.exception)
        saved=next(item for item in self.lab.list_packets() if item['name']=='New frozen review')
        packet=self.lab.load(saved['id'])
        self.assertEqual(packet.rubrics[0].status,'provisional')
        self.assertEqual(self.lab.report(packet.id)['completed_assessments'],0)
        self.assertEqual(len(packet.candidates),2)
