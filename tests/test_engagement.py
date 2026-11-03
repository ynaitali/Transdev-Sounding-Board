import json
from pathlib import Path
import tempfile
import unittest
from transdev.cli import main
from transdev.engagement import guidance
from transdev.engine import analyze
from transdev.models import Organization, Scenario
from transdev.presentation import markdown_literal
from transdev.reports import markdown

ROOT = Path(__file__).resolve().parents[1]


class EngagementTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads((ROOT / 'data/personas/roles.json').read_text())
        self.org = Organization.model_validate(self.raw)

    def scenario(self, name):
        return Scenario.model_validate_json((ROOT / f'data/scenarios/{name}.json').read_text())

    def levels(self, run):
        return {advice.persona_id: advice.level for advice in guidance(run).advice}

    def test_safety_roles_come_first_and_direct_roles_shape_the_idea(self):
        run = analyze(self.org, self.scenario('fragrance_dispenser'))
        result = guidance(run)
        self.assertEqual(self.levels(run), dict(driver='involve_before_pilot', safety='involve_before_pilot',
            workshop='shape_together', cleaning='shape_together', access='shape_together', it='shape_together'))
        self.assertEqual([a.persona_id for a in result.advice][:2], ['driver', 'safety'])
        self.assertTrue(all(a.finding_ids for a in result.advice))
        self.assertIn('does not predict attitude', result.note)

    def test_handoff_only_role_is_asked_to_confirm_the_handoff(self):
        run = analyze(self.org, Scenario(id='x', name='x', description='x', impact_tags=['hardware']))
        cleaning = next(a for a in guidance(run).advice if a.persona_id == 'cleaning')
        self.assertEqual(cleaning.level, 'confirm_handoff')
        self.assertIn('Coordinate installation and service access', cleaning.reasons[0])

    def test_safety_reached_by_handoff_is_still_involved_before_pilot(self):
        run = analyze(self.org, self.scenario('control_room_alerts'))
        self.assertEqual(self.levels(run), dict(control='involve_before_pilot', driver='involve_before_pilot'))

    def test_owner_gap_is_reported_and_snapshot_is_unchanged(self):
        self.raw['personas'] = [p for p in self.raw['personas'] if p['id'] != 'cleaning']
        run = analyze(Organization.model_validate(self.raw), Scenario(id='x', name='x', description='x', impact_tags=['hardware']))
        before = run.model_dump_json()
        result = guidance(run)
        self.assertEqual(len(result.owner_gaps), 1)
        self.assertIn('Depot cleaning', result.owner_gaps[0])
        self.assertEqual(run.model_dump_json(), before)
        self.assertEqual(guidance(run), result)

    def test_report_and_cli_export_include_versioned_guidance(self):
        run = analyze(self.org, self.scenario('fragrance_dispenser'))
        self.assertIn('## Who to involve and how', markdown(run))
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(main(['--db', f'{temp}/a.sqlite3', 'analyze',
                                   str(ROOT / 'data/scenarios/fragrance_dispenser.json'), '--out', f'{temp}/out']), 0)
            exported = json.loads(next(Path(f'{temp}/out').glob('*.json')).read_text())
        self.assertEqual(exported['engagement']['version'], 'engagement-0.1.0')
        self.assertEqual(exported['analysis']['id'], run.id)

    def test_registry_names_render_literally_in_markdown(self):
        self.assertEqual(markdown_literal('Ops *lead* [x](y) #1'), r'Ops \*lead\* \[x\]\(y\) \#1')


if __name__ == '__main__':
    unittest.main()
