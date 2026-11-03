import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from transdev.api import MAX_BODY, make_server
from transdev.models import Organization
from transdev.registry import Registry, edit_entity
from transdev.store import Store

ROOT = Path(__file__).resolve().parents[1]


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = f'{self.temp.name}/api.sqlite3'
        self.server = make_server(self.db, port=0)
        self.port = self.server.server_address[1]
        self.server.RequestHandlerClass.log_message = lambda *args: None
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.scenario = (ROOT / 'data/scenarios/fragrance_dispenser.json').read_bytes()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.temp.cleanup()

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.port, timeout=10)
        headers = {'Host': f'127.0.0.1:{self.port}'} | (headers or {})
        if body is not None:
            headers.setdefault('Content-Type', 'application/json')
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        payload = json.loads(response.read() or b'null')
        connection.close()
        return response.status, payload

    def test_health_and_openapi_describe_versions_and_scenario_schema(self):
        status, health = self.request('GET', '/v1/health')
        self.assertEqual((status, health['engine'], health['guidance']), (200, 'rules-0.3.0', 'engagement-0.1.0'))
        status, spec = self.request('GET', '/openapi.json')
        self.assertEqual(status, 200)
        self.assertIn('/v1/analyses', spec['paths'])
        self.assertIn('impact_tags', spec['components']['schemas']['Scenario']['properties'])

    def test_create_and_fetch_analysis_with_guidance(self):
        status, created = self.request('POST', '/v1/analyses', self.scenario)
        self.assertEqual(status, 201)
        run_id = created['analysis']['id']
        self.assertTrue(all(f['evidence_status'] == 'hypothesis' for f in created['analysis']['findings']))
        self.assertEqual(created['engagement']['advice'][0]['label'], 'Involve before any pilot')
        status, fetched = self.request('GET', f'/v1/analyses/{run_id}')
        self.assertEqual((status, fetched), (200, created))
        self.assertEqual(self.request('GET', '/v1/analyses')[1][0]['id'], run_id)
        # Same input and registry: idempotent snapshot, no duplicate run.
        self.assertEqual(self.request('POST', '/v1/analyses', self.scenario)[1]['analysis']['id'], run_id)
        self.assertEqual(len(self.request('GET', '/v1/analyses')[1]), 1)

    def test_uses_current_edited_registry_without_reseeding(self):
        registry = Registry(Store(self.db))
        base = registry.load()
        changed = edit_entity(base.organization, 'personas', 'it', None)
        registry.save(changed, expected_revision=base.revision, editor='Test editor', reason='Remove IT owner')
        status, created = self.request('POST', '/v1/analyses', self.scenario)
        self.assertEqual(status, 201)
        self.assertNotIn('it', {s['persona_id'] for s in created['analysis']['selections']})
        self.assertEqual(created['analysis']['uncovered_responsibilities'], ['it'])
        self.assertEqual(self.request('GET', '/v1/organization')[1]['revision'], 2)
        make_server(self.db, port=0).server_close()
        self.assertEqual(Registry(Store(self.db)).load().revision, 2)

    def test_rejects_invalid_and_unexpected_input(self):
        scenario = json.loads(self.scenario)
        status, error = self.request('POST', '/v1/analyses', json.dumps(scenario | {'run_tool': 'fetch https://example.org'}))
        self.assertEqual(status, 422)
        self.assertEqual(error['details'][0]['location'], ['run_tool'])
        self.assertEqual(self.request('POST', '/v1/analyses', json.dumps(scenario | {'asset_ids': ['unknown']}))[0], 422)
        self.assertEqual(self.request('POST', '/v1/analyses', b'{}', {'Content-Type': 'text/plain'})[0], 415)
        self.assertEqual(self.request('POST', '/v1/analyses', b'x' * (MAX_BODY + 1))[0], 413)
        self.assertEqual(self.request('GET', '/v1/analyses/' + '0' * 64)[0], 404)
        self.assertEqual(self.request('GET', '/v1/other')[0], 404)
        self.assertEqual(self.request('GET', '/v1/analyses')[1], [])

    def test_rejects_foreign_host_and_non_loopback_bind(self):
        self.assertEqual(self.request('GET', '/v1/health', headers={'Host': 'attacker.example'})[0], 421)
        self.assertEqual(self.request('GET', '/v1/health', headers={'Host': f'localhost:{self.port}'})[0], 200)
        with self.assertRaises(ValueError):
            make_server(self.db, host='0.0.0.0', port=0)


if __name__ == '__main__':
    unittest.main()
