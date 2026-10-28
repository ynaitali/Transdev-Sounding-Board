from pathlib import Path
import tempfile
import unittest
from transdev.evaluation import baseline_request, compare
from transdev.models import Organization, Scenario
from transdev.providers import MockProvider

ROOT=Path(__file__).resolve().parents[1]

class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.org=Organization.model_validate_json((ROOT/'data/personas/roles.json').read_text())
        self.scenario=Scenario(id='novel-case',name='Vehicle inspection access',description='Change access to vehicle inspection records.',impact_tags=['onboard_it','unknown_records_owner'])

    def test_baselines_receive_same_scenario_but_only_their_declared_context(self):
        generic=baseline_request(self.scenario,self.org,'generic')
        persona=baseline_request(self.scenario,self.org,'persona')
        self.assertEqual(generic.context['scenario'],persona.context['scenario'])
        self.assertNotIn('personas',generic.context)
        self.assertIn('personas',persona.context)
        self.assertNotIn('responsibilities',persona.context)
        self.assertEqual(generic.max_tokens,persona.max_tokens)
        self.assertNotIn('rubric',str(generic.payload())+str(persona.payload()))

    def test_comparison_preserves_rejections_and_leaves_human_scores_unset(self):
        provider=MockProvider([dict(findings=[]),'bad json',dict(findings=[])])
        with tempfile.TemporaryDirectory() as temp:
            result=compare([self.scenario],self.org,provider,Path(temp))
            methods=result['cases'][0]['methods']
            self.assertEqual(methods['persona']['status'],'rejected_or_failed')
            self.assertEqual(methods['structured']['status'],'completed')
            self.assertTrue(all(row['human_ratings'] is None for row in methods.values()))
            self.assertTrue((Path(temp)/'comparison.json').exists())
        self.assertEqual([request.purpose for request in provider.requests],['baseline-generic','baseline-persona','stakeholder-analysis'])
        self.assertTrue(all(request.max_tokens==2000 for request in provider.requests))
