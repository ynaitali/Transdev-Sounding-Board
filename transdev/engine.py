"""Deterministic rules: tags and explicit relationships, never scenario text instructions."""
import hashlib
import json
from collections import deque
from .models import AnalysisRun, Finding, Organization, Scenario, Selection

VERSION = "rules-0.3.0"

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
    direct_matches = set(reasons)
    direct_reasons = {rid: list(why) for rid, why in reasons.items()}
    # Directed responsibility handoffs; transitively include owners, with cycle protection.
    changed = True
    while changed:
        changed = False
        for d in organization.dependencies:
            if d.from_responsibility in reasons and d.to_responsibility not in reasons:
                reasons[d.to_responsibility] = [f"dependency {d.id} from {d.from_responsibility}: {d.explanation}"]
                changed = True
    # Selection through a handoff establishes a consultation need, not every topic
    # in the destination responsibility. Retain all applicable inbound explanations.
    active_dependencies = [d for d in organization.dependencies if d.from_responsibility in reasons]
    for rid in reasons.keys() - direct_matches:
        reasons[rid] = [f"dependency {d.id} from {d.from_responsibility}: {d.explanation}"
                        for d in active_dependencies if d.to_responsibility == rid]
    # One shortest route per direct trigger/destination explains transitive selection.
    # These are paths through supplied relationships, never inferred causal proof.
    adjacency = {}
    for dependency in sorted(active_dependencies, key=lambda d: d.id):
        adjacency.setdefault(dependency.from_responsibility, []).append(dependency)
    for root in sorted(direct_matches):
        pending = deque([(root, [])])
        visited = {root}
        while pending:
            current, path = pending.popleft()
            for dependency in adjacency.get(current, []):
                target = dependency.to_responsibility
                if target in visited:
                    continue
                visited.add(target)
                route = path + [dependency]
                pending.append((target, route))
                if target not in direct_matches:
                    names = [responsibilities[root].name] + [responsibilities[d.to_responsibility].name for d in route]
                    reasons[target].append('Registry path: ' + ' → '.join(names) +
                        '; trigger: ' + ', '.join(direct_reasons[root]) +
                        '; handoffs: ' + ' → '.join(d.id for d in route) +
                        '. Applicability requires review.')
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
        consequence, questions = r.consequence, [r.question]
        validation_action = "Consult the responsible department and record supporting or contradicting evidence."
        # Keep precautionary safety hypotheses even when reached only by a handoff.
        if rid not in direct_matches and r.category != "safety":
            handoffs = [d for d in active_dependencies if d.to_responsibility == rid]
            consequence = f"Coordination with {r.name} may be needed for the affected responsibility handoff."
            questions = [f"What coordination is needed with {r.name}? Handoff: {d.explanation}"
                         for d in handoffs]
            interfaces = [responsibilities[d.from_responsibility].name + ' → ' + r.name for d in handoffs]
            validation_action = ('Review whether these configured handoffs apply to this idea: ' + '; '.join(interfaces) +
                                 '. Confirm the required information with the relevant owners and record evidence or remaining unknowns.')
        findings.append(Finding(
            id=f"F-{rid}", scenario_id=scenario.id, responsibility_id=rid,
            stakeholder_ids=owners, asset_ids=r.asset_ids, process_ids=r.process_ids,
            consequence=consequence, explanation="; ".join(reasons[rid]), category=r.category,
            open_questions=questions, validation_action=validation_action))
    payload = {"version": VERSION, "organization": organization.model_dump(), "scenario": scenario.model_dump()}
    run_id = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    return AnalysisRun(id=run_id, engine_version=VERSION, scenario=scenario, organization=organization,
        selections=selections, findings=findings,
        dependencies=active_dependencies,
        unmatched_tags=sorted(set(scenario.impact_tags)-matched_tags), uncovered_responsibilities=uncovered,
        warnings=["Illustrative organization only; not verified Transdev responsibilities.",
                  "All consequences are hypotheses. Selection is limited to supplied tags, relationships and registry coverage."])
