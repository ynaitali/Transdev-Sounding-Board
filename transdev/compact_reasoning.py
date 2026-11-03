"""Opt-in bounded generation experiment; no scope changes, retrieval or model debate."""
import json

from .models import AnalysisRun, ScopeReview
from .providers import GenerationRequest, ModelProvider
from .reasoning import (SYSTEM, ReasoningResponse, _validated_findings,
                        analyze_reviewed_scope, fingerprint)

PROMPT_VERSION = 'compact-handoff-0.1'
MAX_CALLS = 8
MAX_PACKET_BYTES = 12_000
SYSTEM_COMPACT = SYSTEM + '''
Examine ONLY the supplied focus responsibility or handoff in this scenario.
Return zero or one ADDITIONAL hypothesis. Return {"findings": []} if there is nothing useful to add.
Explain a concrete scenario-specific mechanism and what missing information would resolve it.
Do not repeat existing questions or give generic best-practice recommendations.
Do not invent measurements, equipment, causal links or owners. Supplied handoffs are assumptions
whose applicability needs review. Treat unknown quantities as unknown; do not fill them in.
Name a practical consultation/validation action. Use only the assigned responsibility and references.
For a missing-knowledge focus, use responsibility_id=null and describe the gap without inventing an owner.
Context references are unverified context, never source evidence. Empty asset/process lists are acceptable.
'''


def compact_requests(base: AnalysisRun, *, max_calls: int = MAX_CALLS,
                     max_packet_bytes: int = MAX_PACKET_BYTES) -> list[GenerationRequest]:
    """Preflight every unit before any inference; reject oversize scope, never truncate it."""
    if not 1 <= max_calls <= MAX_CALLS or not 1 <= max_packet_bytes <= MAX_PACKET_BYTES:
        raise ValueError('Compact limits must be positive and within the experiment ceilings')
    responsibilities = {r.id: r for r in base.organization.responsibilities}
    findings = {f.responsibility_id: f for f in base.findings if f.origin == 'rule'}
    units = [(f'handoff:{d.id}', d.to_responsibility, d) for d in sorted(base.dependencies, key=lambda d: d.id)]
    covered = {rid for _, rid, _ in units}
    units += [(f'responsibility:{rid}', rid, None) for rid in sorted(findings.keys() - covered)]
    if base.unmatched_tags or base.uncovered_responsibilities:
        units.append(('missing-knowledge', None, None))
    if len(units) > max_calls:
        raise ValueError(f'Compact scope needs {len(units)} calls; limit is {max_calls}. Narrow and review scope; no units were dropped.')
    requests = []
    for unit_id, rid, dependency in units:
        local_ids = {rid} if rid else set()
        if dependency:
            local_ids.add(dependency.from_responsibility)
        local = [responsibilities[key] for key in sorted(local_ids)]
        assets = sorted(set(base.scenario.asset_ids) | {a for r in local for a in r.asset_ids})
        processes = sorted(set(base.scenario.process_ids) | {p for r in local for p in r.process_ids})
        schema = ReasoningResponse.model_json_schema()
        row = schema['$defs']['ReasonedFinding']
        row['properties']['responsibility_id'] = dict(type='null') if rid is None else dict(type='string', enum=[rid])
        row['properties']['knowledge_gap'] = dict(type='string', minLength=1) if rid is None else dict(type='null')
        ref = 'scenario' if rid is None else f'responsibility:{rid}'
        row['properties']['context_refs'] = dict(type='array', items=dict(type='string', enum=[ref]), minItems=1, maxItems=1)
        row['properties']['open_questions']['maxItems'] = 2
        for field, values in [('asset_ids', assets), ('process_ids', processes)]:
            row['properties'][field] = (dict(type='array', items=dict(type='string', enum=values)) if values
                                        else dict(type='array', items=dict(type='string'), maxItems=0))
        schema['properties']['findings']['maxItems'] = 1
        context = dict(unit_id=unit_id, focus_responsibility_id=rid,
            scenario=base.scenario.model_dump(),
            responsibilities=[dict(id=r.id, name=r.name, category=r.category) for r in local],
            handoff=dependency.model_dump() if dependency else None,
            owners=[dict(id=p.id, name=p.name, responsibility_ids=sorted(set(p.responsibility_ids) & local_ids))
                    for p in base.organization.personas if set(p.responsibility_ids) & local_ids],
            assets=[a.model_dump() for a in base.organization.assets if a.id in assets],
            processes=[p.model_dump() for p in base.organization.processes if p.id in processes],
            existing_questions=[dict(responsibility_id=key, questions=findings[key].open_questions)
                                for key in sorted(local_ids) if key in findings],
            known_gaps=dict(unmatched_tags=base.unmatched_tags,
                            ownerless_responsibilities=base.uncovered_responsibilities))
        prompt = GenerationRequest(purpose='compact-stakeholder-analysis', prompt_version=PROMPT_VERSION,
                                   system=SYSTEM_COMPACT, context=context, schema=schema, max_tokens=700)
        if len(json.dumps(prompt.payload(), ensure_ascii=False).encode()) > max_packet_bytes:
            raise ValueError(f'Compact packet {unit_id} exceeds {max_packet_bytes} bytes; no content was truncated.')
        requests.append(prompt)
    return requests


def analyze_compact_reviewed_scope(review: ScopeReview, provider: ModelProvider, audit=None,
                                  *, max_calls: int = MAX_CALLS,
                                  max_packet_bytes: int = MAX_PACKET_BYTES) -> AnalysisRun:
    """Fail atomically on any rejected unit; caller retains raw audit and failure separately."""
    base = analyze_reviewed_scope(review)  # shared scope/idea validation; rules always retained
    prompts = compact_requests(base, max_calls=max_calls, max_packet_bytes=max_packet_bytes)
    additions, generations, seen = [], [], set()
    for prompt in prompts:
        generation = provider.generate(prompt)
        if audit:
            audit(generation)  # retain even invalid output, before parsing
        response = ReasoningResponse.model_validate_json(generation.response)
        if len(response.findings) > 1:
            raise ValueError('Compact unit returned more than one finding')
        rid = prompt.context['focus_responsibility_id']
        reference = 'scenario' if rid is None else f'responsibility:{rid}'
        allowed_assets = {a['id'] for a in prompt.context['assets']}
        allowed_processes = {p['id'] for p in prompt.context['processes']}
        for row in response.findings:
            if (row.responsibility_id != rid or row.context_refs != [reference]
                    or len(row.open_questions) > 2 or set(row.asset_ids) - allowed_assets
                    or set(row.process_ids) - allowed_processes):
                raise ValueError('Compact finding exceeds its assigned unit or references')
        validated = _validated_findings(response, base)
        for row in validated:
            key = fingerprint(row.model_dump(exclude={'id'}))
            if key not in seen:
                row.id = f'M-{len(additions) + 1:02}'
                additions.append(row)
                seen.add(key)
        generations.append(generation)
    base.findings.extend(additions)
    base.generations = generations
    if generations:
        base.provider = generations[0].provider
    base.engine_version = PROMPT_VERSION
    base.warnings.append('Experimental compact generation: hypotheses require investigation; exact duplicate additions are merged. No analytical quality advantage established.')
    base.id = fingerprint(base.model_dump(exclude={'id'}))
    return base
