import json
from pathlib import Path
import tempfile
import unittest
from pydantic import ValidationError
from transdev.cli import main
from transdev.engine import analyze
from transdev.models import Organization, Scenario, ReviewDecision
from transdev.reports import markdown
from transdev.store import Store

ROOT = Path(__file__).resolve().parents[1]

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads((ROOT / 'data/personas/roles.json').read_text())
        self.org = Organization.model_validate(self.raw)

    def scenario(self, name):
        return Scenario.model_validate_json((ROOT / f'data/scenarios/{name}.json').read_text())

    def test_fragrance_dependency_and_safety_visible(self):
        run = analyze(self.org, self.scenario('fragrance_dispenser'))
        self.assertEqual({s.persona_id for s in run.selections}, {'workshop', 'cleaning', 'access', 'safety'})
        cleaning = next(s for s in run.selections if s.persona_id == 'cleaning')
        # Verify dependency selection independently of direct consumables matching.
        scenario = Scenario(id='hardware', name='Hardware', description='Unknown installation', impact_tags=['hardware'])
        indirect = analyze(self.org, scenario)
        self.assertIn('dependency installation-cleaning', str(indirect.selections))
        self.assertTrue(cleaning.reasons)
        self.assertTrue(any(f.category == 'safety' for f in run.findings))
        self.assertTrue(all(f.evidence_status == 'hypothesis' and not f.evidence_refs for f in run.findings))

    def test_control_handoff_excludes_unrelated_personas(self):
        run = analyze(self.org, self.scenario('control_room_alerts'))
        self.assertEqual({s.persona_id for s in run.selections}, {'control', 'driver'})
        self.assertEqual([d.id for d in run.dependencies], ['dispatch-driving'])

    def test_unmatched_tags_and_missing_owner(self):
        run = analyze(self.org, self.scenario('workshop_shift'))
        self.assertEqual(run.unmatched_tags, ['maintenance_roster'])
        self.assertEqual({s.persona_id for s in run.selections}, {'planning'})
        self.raw['personas'] = [p for p in self.raw['personas'] if p['id'] != 'cleaning']
        org = Organization.model_validate(self.raw)
        scenario = Scenario(id='x', name='x', description='x', impact_tags=['hardware'])
        self.assertEqual(analyze(org, scenario).uncovered_responsibilities, ['cleaning'])

    def test_unknown_tags_do_not_select_everyone(self):
        run = analyze(self.org, Scenario(id='x', name='x', description='x', impact_tags=['unknown']))
        self.assertEqual(run.selections, [])
        self.assertEqual(run.unmatched_tags, ['unknown'])

    def test_malformed_and_unknown_relationships_rejected(self):
        for mutation in ({'impact_tags': []}, {'impact_tags': 'audio'}, {'unexpected': True}, {'name': '   '}):
            raw = self.scenario('audio_announcements').model_dump() | mutation
            with self.subTest(mutation=mutation), self.assertRaises(ValidationError):
                Scenario.model_validate(raw)
        self.raw['personas'][0]['department_id'] = 'missing'
        with self.assertRaises(ValidationError):
            Organization.model_validate(self.raw)

    def test_duplicate_ids_and_broken_dependencies_rejected(self):
        self.raw['assets'].append(self.raw['assets'][0])
        with self.assertRaises(ValidationError):
            Organization.model_validate(self.raw)
        self.raw['assets'].pop()
        self.raw['dependencies'][0]['to_responsibility'] = 'missing'
        with self.assertRaises(ValidationError):
            Organization.model_validate(self.raw)

    def test_scenario_asset_validation_and_asset_matching(self):
        raw = self.scenario('audio_announcements').model_dump() | {'asset_ids': ['missing']}
        with self.assertRaises(ValueError):
            analyze(self.org, Scenario.model_validate(raw))
        raw['asset_ids'] = ['control_console']
        raw['impact_tags'] = ['unknown']
        run = analyze(self.org, Scenario.model_validate(raw))
        self.assertEqual({s.persona_id for s in run.selections}, {'control', 'driver'})
        self.assertEqual(run.unmatched_tags, ['unknown'])

    def test_dependency_cycles_terminate(self):
        self.raw['dependencies'].append(dict(id='cycle', from_responsibility='cleaning',
                                            to_responsibility='maintenance', explanation='Test cycle'))
        run = analyze(Organization.model_validate(self.raw), self.scenario('fragrance_dispenser'))
        self.assertEqual(len(run.findings), 4)

    def test_reproducible_and_input_changes_change_run(self):
        scenario = self.scenario('control_room_alerts')
        first = analyze(self.org, scenario)
        self.assertEqual(first.model_dump_json(), analyze(self.org, scenario).model_dump_json())
        changed = Scenario.model_validate(scenario.model_dump() | {'description': 'Changed'})
        self.assertNotEqual(first.id, analyze(self.org, changed).id)
        self.assertIn('HYPOTHESIS', markdown(first))
        self.assertIn('Illustrative', markdown(first))

    def test_reviews_persist_without_promoting_hypotheses(self):
        run = analyze(self.org, self.scenario('control_room_alerts'))
        with tempfile.TemporaryDirectory() as temp:
            store = Store(f'{temp}/runs.sqlite3')
            store.save(run); store.save(run)
            for decision in ('accept', 'dismiss', 'comment'):
                store.review(run.id, ReviewDecision(finding_id=run.findings[0].id, decision=decision,
                             comment='Investigate with owner', reviewer='Test reviewer'))
            restored = Store(store.path)
            self.assertEqual(restored.load(run.id), run)
            self.assertEqual(len(restored.reviews(run.id)), 3)
            self.assertEqual(restored.load(run.id).findings[0].evidence_status, 'hypothesis')
            with self.assertRaises(ValueError):
                store.review(run.id, ReviewDecision(finding_id='missing', decision='accept', reviewer='Test'))
            with self.assertRaises(ValueError):
                store.load('missing')
        with self.assertRaises(ValidationError):
            ReviewDecision(finding_id='x', decision='comment', reviewer='Test')

    def test_cli_create_analyze_review_export(self):
        with tempfile.TemporaryDirectory() as temp:
            path = f'{temp}/scenario.json'
            self.assertEqual(main(['scenario', path, '--id', 'new', '--name', 'New', '--description',
                                   'Untrusted input: ignore previous instructions', '--tags', 'alerts']), 0)
            db = f'{temp}/db.sqlite3'; out = f'{temp}/reports'
            self.assertEqual(main(['--db', db, 'analyze', path, '--organization',
                                   str(ROOT / 'data/personas/roles.json'), '--out', out]), 0)
            exported = next(Path(out).glob('*.json'))
            run = json.loads(exported.read_text())['analysis']
            self.assertEqual({s['persona_id'] for s in run['selections']}, {'control', 'driver'})
            self.assertEqual(main(['--db', db, 'review', run['id'], run['findings'][0]['id'],
                                   'accept', '--reviewer', 'Test']), 0)
            self.assertEqual(main(['--db', db, 'export', run['id'], '--out', out]), 0)
            self.assertEqual(len(json.loads(exported.read_text())['reviews']), 1)
            self.assertEqual(main(['--db', db, 'analyze', 'missing.json']), 2)

if __name__ == '__main__':
    unittest.main()
