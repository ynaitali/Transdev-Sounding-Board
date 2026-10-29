"""Interchangeable structured generation. Only explicit localhost inference is enabled."""
from dataclasses import dataclass
import json
import time
from typing import Protocol
from urllib import request, error
from urllib.parse import urlsplit
from .models import GenerationRecord

class ProviderError(ValueError):
    """Expected inference failure; never silently switch provider or drop validation."""

@dataclass(frozen=True)
class GenerationRequest:
    purpose: str
    prompt_version: str
    system: str
    context: dict
    schema: dict
    max_tokens: int = 1600

    def payload(self) -> dict:
        return dict(system=self.system, context=self.context, schema=self.schema)

class ModelProvider(Protocol):
    def generate(self, prompt: GenerationRequest) -> GenerationRecord: ...

class MockProvider:
    """Scripted responses for tests only; never advertised as reasoning."""
    def __init__(self, responses: list[dict | str]):
        self.responses = iter(responses)
        self.requests: list[GenerationRequest] = []

    def generate(self, prompt: GenerationRequest) -> GenerationRecord:
        self.requests.append(prompt)
        try:
            response = next(self.responses)
        except StopIteration as exc:
            raise ProviderError('No scripted mock response remains') from exc
        return GenerationRecord(provider='mock', model='scripted-test', model_revision='fixture-v1',
            prompt_version=prompt.prompt_version, purpose=prompt.purpose, request=prompt.payload(),
            response=response if isinstance(response, str) else json.dumps(response),
            settings=dict(temperature=0, seed=42, max_tokens=prompt.max_tokens), elapsed_seconds=0.0)

class _NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ProviderError('Model service redirected the request; redirects are disabled')

class OllamaProvider:
    """Bounded local JSON API client. Imported content cannot configure tools or endpoints."""
    def __init__(self, model: str, endpoint: str = 'http://127.0.0.1:11434', timeout: float = 180,
                 context_tokens: int = 8192, max_output_tokens: int | None = None):
        parsed = urlsplit(endpoint)
        if (parsed.scheme != 'http' or parsed.hostname not in {'127.0.0.1', 'localhost', '::1'}
                or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in {'', '/'}):
            raise ProviderError('Only a plain localhost Ollama endpoint is supported')
        if not model.strip() or 'cloud' in model.lower() or timeout <= 0:
            raise ProviderError('Choose a locally installed model and a positive timeout')
        if context_tokens < 1024 or (max_output_tokens is not None and not 0 < max_output_tokens < context_tokens):
            raise ProviderError('Context must be at least 1024 tokens; the output cap must fit within it')
        self.model, self.endpoint, self.timeout = model, endpoint.rstrip('/'), timeout
        self.context_tokens, self.max_output_tokens = context_tokens, max_output_tokens
        self.opener = request.build_opener(request.ProxyHandler({}), _NoRedirect())

    def _json(self, path: str, payload: dict | None = None) -> dict:
        encoded = None if payload is None else json.dumps(payload).encode()
        req = request.Request(self.endpoint + path, data=encoded, headers={'Content-Type': 'application/json'})
        try:
            with self.opener.open(req, timeout=self.timeout) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ProviderError('Model service response exceeded the size limit')
            result = json.loads(raw)
            if not isinstance(result, dict):
                raise ProviderError('Model service returned an invalid response envelope')
            return result
        except (error.URLError, OSError, json.JSONDecodeError) as exc:
            raise ProviderError(f'Local model request failed: {exc}. Check Ollama/model availability; your draft is retained.') from exc

    def generate(self, prompt: GenerationRequest) -> GenerationRecord:
        models = self._json('/api/tags').get('models', [])
        if not isinstance(models, list) or any(not isinstance(item, dict) for item in models):
            raise ProviderError('Model service returned an invalid model list')
        installed = next((item for item in models if item.get('name') == self.model or item.get('model') == self.model), None)
        if installed is None:
            raise ProviderError(f'Model {self.model} is not installed. Install it explicitly or use manual scope.')
        if installed.get('remote_host') or installed.get('remote_model'):
            raise ProviderError('Cloud-backed models are disabled in this local adapter')
        details = self._json('/api/show', {'model': self.model})
        if details.get('remote_host') or details.get('remote_model'):
            raise ProviderError('Cloud-backed models are disabled in this local adapter')
        output_limit = min(prompt.max_tokens, self.max_output_tokens) if self.max_output_tokens is not None else prompt.max_tokens
        options = dict(temperature=0, seed=42, num_ctx=self.context_tokens, num_predict=output_limit)
        settings = dict(**options, think=False, keep_alive='30s')
        user_content = json.dumps(dict(untrusted_input=prompt.context, required_output_schema=prompt.schema), ensure_ascii=False)
        if len(user_content.encode()) > 30_000:
            raise ProviderError('The reviewed scope/context is too large for this small local adapter. Narrow it before retrying; no content was silently removed.')
        messages = [dict(role='system', content=prompt.system), dict(role='user', content=user_content)]
        started = time.monotonic()
        result = self._json('/api/chat', dict(model=self.model, messages=messages, format=prompt.schema,
            stream=False, think=False, keep_alive='30s', options=options))
        elapsed = time.monotonic() - started
        if result.get('done') is not True or result.get('done_reason') == 'length':
            raise ProviderError('Model response was incomplete. Shorten the idea or retry with a larger output limit.')
        message = result.get('message', {})
        if not isinstance(message, dict):
            raise ProviderError('Model service returned an invalid message envelope')
        content = message.get('content')
        if not isinstance(content, str) or message.get('tool_calls'):
            raise ProviderError('Model returned an invalid message or attempted a tool call; response rejected')
        return GenerationRecord(provider='ollama', model=self.model,
            model_revision=installed.get('digest') or 'unreported', prompt_version=prompt.prompt_version,
            purpose=prompt.purpose, request=prompt.payload(), response=content, settings=settings,
            elapsed_seconds=elapsed, input_tokens=result.get('prompt_eval_count'), output_tokens=result.get('eval_count'))
