import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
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
        # Transdev's public example asks about the driver's full shift and the onboard IT connection.
        self.assertEqual({s.persona_id for s in run.selections}, {'workshop', 'cleaning', 'driver', 'access', 'safety', 'it'})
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
        self.assertEqual(len(run.findings), 6)

    def test_paths_are_bounded_and_explained_for_converging_cyclic_graph(self):
        self.raw['dependencies'] += [
            dict(id='a-short', from_responsibility='maintenance', to_responsibility='planning', explanation='Direct coordination.'),
            dict(id='b-long', from_responsibility='cleaning', to_responsibility='planning', explanation='Another applicable handoff.'),
            dict(id='c-return', from_responsibility='planning', to_responsibility='maintenance', explanation='Cycle back.')]
        scenario = Scenario(id='path-test', name='Path test', description='Hardware scope', impact_tags=['hardware'])
        run = analyze(Organization.model_validate(self.raw), scenario)
        planning = next(f for f in run.findings if f.responsibility_id == 'planning')
        paths = [r for r in next(s for s in run.selections if s.persona_id == 'planning').reasons if 'Registry path:' in r]
        self.assertEqual(len(paths), 1)
        self.assertIn('handoffs: a-short.', paths[0])
        self.assertIn('b-long', planning.explanation)  # alternate inbound handoff is still retained
        self.assertNotIn('c-return', paths[0])
        self.raw['dependencies'].reverse()
        reordered = analyze(Organization.model_validate(self.raw), scenario)
        other_paths = [r for r in next(s for s in reordered.selections if s.persona_id == 'planning').reasons if 'Registry path:' in r]
        self.assertEqual(paths, other_paths)

    def test_reproducible_and_input_changes_change_run(self):
        scenario = self.scenario('control_room_alerts')
        first = analyze(self.org, scenario)
        self.assertEqual(first.model_dump_json(), analyze(self.org, scenario).model_dump_json())
        changed = Scenario.model_validate(scenario.model_dump() | {'description': 'Changed'})
        self.assertNotEqual(first.id, analyze(self.org, changed).id)
        self.assertIn('HYPOTHESIS', markdown(first))
        self.assertIn('Illustrative', markdown(first))

    def test_public_depot_case_keeps_handoff_without_inventing_refill_scope(self):
        scenario = Scenario.model_validate_json(
            (ROOT / 'data/evaluation_cases/zhn/scenario.json').read_text())
        run = analyze(self.org, scenario)
        finding = next(f for f in run.findings if f.responsibility_id == 'cleaning')
        self.assertEqual(finding.stakeholder_ids, ['cleaning'])
        self.assertIn('handoff', finding.consequence)
        self.assertIn(self.org.dependencies[0].explanation, finding.open_questions[0])
        self.assertNotIn('consumable', str(finding.model_dump()).casefold())
        self.assertNotIn('replenish', str(finding.model_dump()).casefold())
        self.assertEqual(run.unmatched_tags, ['charging_infrastructure', 'grid_connection', 'permits', 'workforce'])
        self.assertEqual([d.id for d in run.dependencies], ['installation-cleaning'])

    def test_direct_match_preserves_full_responsibility_question(self):
        for scenario in [self.scenario('fragrance_dispenser'),
                         Scenario(id='direct', name='Direct cleaning', description='Explicit cleaning scope',
                                  impact_tags=['unknown'], process_ids=['cleaning'])]:
            with self.subTest(scenario=scenario.id):
                finding = next(f for f in analyze(self.org, scenario).findings if f.responsibility_id == 'cleaning')
                responsibility = next(r for r in self.org.responsibilities if r.id == 'cleaning')
                self.assertEqual(finding.consequence, responsibility.consequence)
                self.assertEqual(finding.open_questions, [responsibility.question])

    def test_dependency_only_safety_hypothesis_keeps_precautionary_question(self):
        run = analyze(self.org, self.scenario('control_room_alerts'))
        finding = next(f for f in run.findings if f.responsibility_id == 'driving')
        responsibility = next(r for r in self.org.responsibilities if r.id == 'driving')
        self.assertEqual(finding.consequence, responsibility.consequence)
        self.assertEqual(finding.open_questions, [responsibility.question])
        self.assertEqual(finding.category, 'safety')
        self.assertEqual(finding.evidence_status, 'hypothesis')
        self.assertEqual(finding.evidence_refs, [])

    def test_transitive_handoffs_keep_all_inbound_context_and_owner_gap(self):
        self.raw['dependencies'] += [
            dict(id='maintenance-planning', from_responsibility='maintenance',
                 to_responsibility='planning', explanation='Coordinate vehicle downtime.'),
            dict(id='cleaning-planning', from_responsibility='cleaning',
                 to_responsibility='planning', explanation='Coordinate depot access windows.'),
            dict(id='planning-cycle', from_responsibility='planning',
                 to_responsibility='maintenance', explanation='Confirm service commitments.')]
        self.raw['personas'] = [p for p in self.raw['personas'] if p['id'] != 'planning']
        run = analyze(Organization.model_validate(self.raw),
                      Scenario(id='hardware', name='Hardware', description='Hardware only', impact_tags=['hardware']))
        finding = next(f for f in run.findings if f.responsibility_id == 'planning')
        self.assertEqual(len(finding.open_questions), 2)
        self.assertIn('Coordinate vehicle downtime.', finding.open_questions[0])
        self.assertIn('Coordinate depot access windows.', finding.open_questions[1])
        self.assertIn('maintenance-planning', finding.explanation)
        self.assertIn('cleaning-planning', finding.explanation)
        self.assertEqual(run.uncovered_responsibilities, ['planning'])
        self.assertEqual(len(run.findings), 3)

    def test_engine_upgrade_preserves_historical_snapshot_and_reviews(self):
        scenario = self.scenario('depot_parts_stock')
        with patch('transdev.engine.VERSION', 'rules-0.1.0'):
            # Construct the old fixture's persisted finding wording, not a new score.
            historical = analyze(self.org, scenario)
        old_cleaning = next(f for f in historical.findings if f.responsibility_id == 'cleaning')
        responsibility = next(r for r in self.org.responsibilities if r.id == 'cleaning')
        old_cleaning.consequence = responsibility.consequence
        old_cleaning.open_questions = [responsibility.question]
        with tempfile.TemporaryDirectory() as temporary:
            store = Store(f'{temporary}/history.sqlite3')
            store.save(historical)
            store.review(historical.id, ReviewDecision(finding_id=old_cleaning.id, decision='comment',
                         comment='Old review remains on its run', reviewer='Test'))
            current = analyze(self.org, scenario)
            store.save(current)
            self.assertNotEqual(current.id, historical.id)
            self.assertEqual(store.load(historical.id), historical)
            self.assertEqual(len(store.reviews(historical.id)), 1)
            self.assertEqual(store.reviews(current.id), [])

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
