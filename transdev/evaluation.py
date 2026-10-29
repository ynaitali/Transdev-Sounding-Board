"""Comparable local baselines. Answer keys and ratings never enter generation requests."""
import argparse
from datetime import datetime, timezone
import json
import time
from pathlib import Path
from pydantic import Field
from .models import Model, Text, InnovationIdea, Organization, Scenario
from .providers import GenerationRequest, ModelProvider, OllamaProvider
from .reasoning import (SYSTEM, PROMPT_VERSION, propose_scope, review_scope, analyze_reviewed_scope)
from .store import Store

class BaselineFinding(Model):
    consequence: Text
    explanation: Text
    open_questions: list[Text] = Field(min_length=1, max_length=4)
    validation_action: Text

class BaselineResponse(Model):
    findings: list[BaselineFinding] = Field(max_length=8)


def baseline_request(scenario: Scenario, organization: Organization, method: str) -> GenerationRequest:
    if method not in {'generic', 'persona'}:
        raise ValueError('Unknown baseline method')
    context = dict(scenario=scenario.model_dump())
    instruction = '\nGive at most 4 important operational concerns as hypotheses, with practical questions and validation actions.'
    if method == 'persona':
        context['personas'] = [dict(name=p.name, department=next(d.name for d in organization.departments if d.id==p.department_id),
            remit=p.remit, priorities=p.priorities, constraints=p.constraints) for p in organization.personas]
        instruction += ' Consider the supplied persona perspectives.'
    return GenerationRequest(purpose=f'baseline-{method}', prompt_version=PROMPT_VERSION,
        system=SYSTEM+instruction, context=context, schema=BaselineResponse.model_json_schema(), max_tokens=2000)


def compare(scenarios: list[Scenario], organization: Organization, provider: ModelProvider, output: Path) -> dict:
    output.mkdir(parents=True,exist_ok=True)
    store = Store(str(output/'audit.sqlite3'))
    result = dict(protocol_version='comparison-0.1',
        caveat='Illustrative developer-reviewed scope. No independent ground truth or measured accuracy. Human ratings pending.',
        fairness='Same scenario, provider, temperature, seed and generation output budget. Structured analysis receives richer organizational context and adds deterministic questions; output schemas differ.',
        human_rating_fields=['important_issue_coverage','irrelevant_or_unsupported_findings','missed_stakeholders',
            'dependencies_found','attribution_correctness','unknown_handling'], cases=[])
    if isinstance(provider, OllamaProvider):
        result['conditions'] = dict(model=provider.model, context_tokens=provider.context_tokens,
            max_output_tokens=provider.max_output_tokens, timeout_seconds=provider.timeout,
            temperature=0, seed=42, thinking=False)
    def save():
        (output/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    for scenario in scenarios:
        case=dict(scenario=scenario.model_dump(),methods={})
        result['cases'].append(case)
        for method in ('generic','persona','structured'):
            started = time.monotonic()
            generations=[]
            def audit(generation):
                generations.append(generation);store.record_generation(generation)
            record=dict(status='pending',human_ratings=None)
            case['methods'][method]=record
            try:
                if method=='structured':
                    idea=InnovationIdea(id=scenario.id,name=scenario.name,description=scenario.description,assumptions=scenario.assumptions)
                    draft=propose_scope(organization,idea)
                    review=review_scope(draft,tags=scenario.impact_tags,assets=scenario.asset_ids,processes=scenario.process_ids,
                        reviewer='Developer benchmark setup',comment='Use the same fixture scope across all comparison arms; not an independent expert annotation.')
                    run=analyze_reviewed_scope(review,provider,audit=audit)
                    store.save(run)
                    record.update(findings=[f.model_dump() for f in run.findings],run_id=run.id,
                                  selected_stakeholders=[s.persona_id for s in run.selections],
                                  dependencies=[d.model_dump() for d in run.dependencies])
                else:
                    generation=provider.generate(baseline_request(scenario,organization,method));audit(generation)
                    response=BaselineResponse.model_validate_json(generation.response)
                    record['findings']=[f.model_dump() | dict(evidence_status='hypothesis') for f in response.findings]
                record['status']='completed'
            except ValueError as error:
                record.update(status='rejected_or_failed',error=str(error))
            record['generations']=[g.model_dump() for g in generations]
            record['elapsed_seconds']=time.monotonic()-started
            record['model_seconds']=sum(g.elapsed_seconds for g in generations)
            record['output_tokens']=sum(g.output_tokens or 0 for g in generations)
            record['cost_eur']=None
            save()  # preserve partial outcomes, including failures, instead of rerunning successful calls
            print(f'{scenario.id} / {method}: {record["status"]}; {record["elapsed_seconds"]:.1f}s',flush=True)
    rows=['# Local model comparison', '', result['caveat'], '', result['fairness'], '',
          '| Scenario | Method | Status | Findings | Runtime seconds |', '| --- | --- | --- | ---: | ---: |']
    for case in result['cases']:
        for method,record in case['methods'].items():
            rows.append(f'| {case["scenario"]["name"]} | {method} | {record["status"]} | {len(record.get("findings",[]))} | {record["elapsed_seconds"]:.1f} |')
    rows += ['', 'Finding counts and format acceptance are not quality or accuracy scores. Human review is required.',
             'Raw responses/settings are in comparison.json and audit.sqlite3. No rubric or answer key was passed to generation.']
    (output/'comparison.md').write_text('\n'.join(rows)+'\n')
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description='Run comparable local generic/persona/structured baselines')
    parser.add_argument('scenarios',nargs='+')
    parser.add_argument('--organization',default='data/personas/roles.json')
    parser.add_argument('--model',default='qwen3:0.6b')
    parser.add_argument('--out',default=None)
    parser.add_argument('--context-tokens',type=int,default=8192)
    parser.add_argument('--max-output-tokens',type=int,default=None)
    parser.add_argument('--timeout',type=float,default=180)
    args=parser.parse_args(argv)
    output=Path(args.out or f'local/evaluations/{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")}')
    if (output/'comparison.json').exists():
        parser.error('Output already contains a comparison; choose a new directory to preserve earlier runs')
    organization=Organization.model_validate_json(Path(args.organization).read_text())
    scenarios=[Scenario.model_validate_json(Path(path).read_text()) for path in args.scenarios]
    compare(scenarios,organization,OllamaProvider(args.model,timeout=args.timeout,context_tokens=args.context_tokens,max_output_tokens=args.max_output_tokens),output)
    print(f'Comparison saved to {output}')

if __name__=='__main__':
    main()
