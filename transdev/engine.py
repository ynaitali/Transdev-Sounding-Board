"""Deterministic rules: tags and explicit relationships, never scenario text instructions."""
import hashlib
import json
from .models import AnalysisRun, Finding, Organization, Scenario, Selection

VERSION = "rules-0.1.0"

def analyze(organization: Organization, scenario: Scenario) -> AnalysisRun:
    for values, entities in ((scenario.asset_ids, organization.assets), (scenario.process_ids, organization.processes)):
        if set(values) - {entity.id for entity in entities}:
            raise ValueError("scenario references unknown asset/process")
    responsibilities = {r.id: r for r in organization.responsibilities}
    reasons: dict[str, list[str]] = {}
    matched_tags = set()
    for r in responsibilities.values():
        tags = sorted(set(r.tags) & set(scenario.impact_tags))
        matched_tags.update(tags)
        why = [f"impact tag: {tag}" for tag in tags]
        why += [f"asset: {v}" for v in sorted(set(r.asset_ids) & set(scenario.asset_ids))]
        why += [f"process: {v}" for v in sorted(set(r.process_ids) & set(scenario.process_ids))]
        if why:
            reasons[r.id] = why
    # Directed responsibility handoffs; transitively include owners, with cycle protection.
    changed = True
    while changed:
        changed = False
        for d in organization.dependencies:
            if d.from_responsibility in reasons and d.to_responsibility not in reasons:
                reasons[d.to_responsibility] = [f"dependency {d.id} from {d.from_responsibility}: {d.explanation}"]
                changed = True
    selections = []
    for persona in organization.personas:
        why = [f"{rid}: {reason}" for rid in persona.responsibility_ids if rid in reasons for reason in reasons[rid]]
        if why:
            selections.append(Selection(persona_id=persona.id, reasons=why))
    findings = []
    uncovered = []
    for rid in sorted(reasons):
        r = responsibilities[rid]
        owners = sorted(p.id for p in organization.personas if rid in p.responsibility_ids)
        if not owners:
            uncovered.append(rid)
        findings.append(Finding(
            id=f"F-{rid}", scenario_id=scenario.id, responsibility_id=rid,
            stakeholder_ids=owners, asset_ids=r.asset_ids, process_ids=r.process_ids,
            consequence=r.consequence, explanation="; ".join(reasons[rid]), category=r.category,
            open_questions=[r.question], validation_action="Consult the responsible department and record supporting or contradicting evidence."))
    payload = {"version": VERSION, "organization": organization.model_dump(), "scenario": scenario.model_dump()}
    run_id = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    return AnalysisRun(id=run_id, engine_version=VERSION, scenario=scenario, organization=organization,
        selections=selections, findings=findings,
        dependencies=[d for d in organization.dependencies if d.from_responsibility in reasons],
        unmatched_tags=sorted(set(scenario.impact_tags)-matched_tags), uncovered_responsibilities=uncovered,
        warnings=["Illustrative organization only; not verified Transdev responsibilities.",
                  "All consequences are hypotheses. Selection is limited to supplied tags, relationships and registry coverage."])
