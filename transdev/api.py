"""Local JSON API over the deterministic engine and SQLite store.

Standard library only. Binds to a loopback address and checks the Host header, so it is an
integration point for other local systems, not a deployed or authenticated service. Request
content is validated data; nothing in it is executed, fetched or forwarded to a model.
"""
import argparse
import ipaddress
import json
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from pydantic import ValidationError
from .engagement import VERSION as GUIDANCE_VERSION
from .engine import VERSION as ENGINE_VERSION, analyze
from .evidence import EvidenceStore
from .models import Organization, Scenario
from .registry import Registry
from .reports import record
from .store import Store

API_VERSION = 'local-api-0.1.0'
MAX_BODY = 64 * 1024
ROOT = Path(__file__).resolve().parents[1]
RUN = re.compile(r'^/v1/analyses/([0-9a-f]{64})$')


def openapi() -> dict:
    """Machine-readable description; schemas come from the same Pydantic models the API enforces."""
    error = {'description': 'Rejected request', 'content': {'application/json': {'schema': {'$ref': '#/components/schemas/Error'}}}}
    record_response = {'content': {'application/json': {'schema': {'$ref': '#/components/schemas/AnalysisRecord'}}}}
    return {
        'openapi': '3.1.0',
        'info': {'title': 'Transdev Digital Sounding Board — local API', 'version': API_VERSION,
                 'description': 'Loopback-only prototype interface. All findings are hypotheses; guidance does not predict '
                                'attitude or approval. No authentication: do not expose beyond the local machine.'},
        'paths': {
            '/v1/health': {'get': {'summary': 'Versions of the API, rules and guidance', 'responses': {'200': {'description': 'OK'}}}},
            '/v1/organization': {'get': {'summary': 'Current registry revision used for new analyses',
                                         'responses': {'200': {'description': 'Registry revision'}}}},
            '/v1/analyses': {
                'get': {'summary': 'Saved analyses, newest first', 'responses': {'200': {'description': 'List of id/name'}}},
                'post': {'summary': 'Analyse a scenario against the current registry and save an immutable snapshot',
                         'requestBody': {'required': True, 'content': {'application/json': {'schema': {'$ref': '#/components/schemas/Scenario'}}}},
                         'responses': {'201': {'description': 'Saved analysis record', **record_response}, '400': error, '413': error, '415': error, '422': error}}},
            '/v1/analyses/{run_id}': {'get': {'summary': 'Saved analysis with reviews, evidence judgments and guidance',
                'parameters': [{'name': 'run_id', 'in': 'path', 'required': True, 'schema': {'type': 'string', 'pattern': '^[0-9a-f]{64}$'}}],
                'responses': {'200': {'description': 'Saved analysis record', **record_response}, '404': error}}},
        },
        'components': {'schemas': {
            'Scenario': Scenario.model_json_schema(),
            'AnalysisRecord': {'type': 'object', 'required': ['analysis', 'reviews', 'evidence', 'engagement'], 'properties': {
                'analysis': {'type': 'object', 'description': 'Immutable run snapshot; every finding is a hypothesis'},
                'reviews': {'type': 'array', 'description': 'Append-only human decisions; acceptance does not verify'},
                'evidence': {'type': 'object', 'description': 'Source versions and explicit human source judgments'},
                'engagement': {'type': 'object', 'description': 'Versioned guidance on whom to involve and how'}}},
            'Error': {'type': 'object', 'required': ['error'], 'properties': {'error': {'type': 'string'}, 'details': {'type': 'array'}}},
        }},
    }


class Handler(BaseHTTPRequestHandler):
    server_version = 'TransdevSoundingBoard'
    sys_version = ''
    store: Store
    allowed_hosts: set[str]

    def send(self, status: HTTPStatus, payload) -> None:
        body = json.dumps(payload, indent=2).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(body)

    def fail(self, status: HTTPStatus, message: str, details: list | None = None) -> None:
        self.send(status, {'error': message} | ({'details': details} if details else {}))

    def host_allowed(self) -> bool:
        # Rejects DNS-rebinding requests that reach the loopback port under another name.
        if self.headers.get('Host') not in self.allowed_hosts:
            self.fail(HTTPStatus.MISDIRECTED_REQUEST, 'Unexpected Host header for this local service')
            return False
        return True

    def complete(self, run_id: str) -> dict:
        run = self.store.load(run_id)
        return record(run, self.store.reviews(run.id), EvidenceStore(self.store).bundle(run.id))

    def do_GET(self):
        if not self.host_allowed():
            return
        path = self.path.split('?', 1)[0]
        if path == '/v1/health':
            return self.send(HTTPStatus.OK, {'status': 'ok', 'api': API_VERSION, 'engine': ENGINE_VERSION,
                                             'guidance': GUIDANCE_VERSION})
        if path == '/openapi.json':
            return self.send(HTTPStatus.OK, openapi())
        if path == '/v1/organization':
            return self.send(HTTPStatus.OK, Registry(self.store).load().model_dump())
        if path == '/v1/analyses':
            return self.send(HTTPStatus.OK, self.store.list_runs())
        match = RUN.match(path)
        if match:
            try:
                return self.send(HTTPStatus.OK, self.complete(match.group(1)))
            except ValueError:
                return self.fail(HTTPStatus.NOT_FOUND, 'Unknown analysis')
        self.fail(HTTPStatus.NOT_FOUND, 'Unknown path')

    def do_POST(self):
        if not self.host_allowed():
            return
        if self.path.split('?', 1)[0] != '/v1/analyses':
            return self.fail(HTTPStatus.NOT_FOUND, 'Unknown path')
        if self.headers.get_content_type() != 'application/json':
            return self.fail(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, 'Send application/json')
        try:
            length = int(self.headers.get('Content-Length', ''))
        except ValueError:
            return self.fail(HTTPStatus.LENGTH_REQUIRED, 'Content-Length is required')
        if length < 0 or length > MAX_BODY:
            return self.fail(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, f'Body must be at most {MAX_BODY} bytes')
        try:
            scenario = Scenario.model_validate_json(self.rfile.read(length))
        except ValidationError as error:
            details = [{'location': list(e['loc']), 'message': e['msg']} for e in error.errors()]
            return self.fail(HTTPStatus.UNPROCESSABLE_ENTITY, 'Scenario rejected', details)
        try:
            run = analyze(Registry(self.store).load().organization, scenario)
        except ValueError as error:
            return self.fail(HTTPStatus.UNPROCESSABLE_ENTITY, str(error))
        self.store.save(run)
        self.send(HTTPStatus.CREATED, self.complete(run.id))


def make_server(db: str, host: str = '127.0.0.1', port: int = 8518) -> ThreadingHTTPServer:
    if not ipaddress.ip_address(host).is_loopback:
        raise ValueError('The local API binds to a loopback address only; it has no authentication.')
    store = Store(db)
    registry = Registry(store)
    if not registry.history():
        # Same rule as the workbench: seed only an empty registry, never reseed edited knowledge.
        registry.initialize(Organization.model_validate_json((ROOT / 'data/personas/roles.json').read_text()),
                            editor='Local API setup')
    server = ThreadingHTTPServer((host, port), Handler)
    bound = server.server_address[1]
    hosts = {f'{host}:{bound}', f'localhost:{bound}'} | ({f'[{host}]:{bound}'} if ':' in host else set())
    server.RequestHandlerClass = type('BoundHandler', (Handler,), dict(store=store, allowed_hosts=hosts))
    return server


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Serve the local JSON API on a loopback address.')
    parser.add_argument('--db', default='local/analyses.sqlite3')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8518)
    args = parser.parse_args(argv)
    try:
        server = make_server(args.db, args.host, args.port)
    except (OSError, ValueError) as error:
        parser.exit(2, f'error: {error}\n')
    print(f'Local API on http://{args.host}:{server.server_address[1]} (OpenAPI at /openapi.json). Ctrl+C stops it.')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
