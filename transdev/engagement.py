"""Deterministic consultation guidance derived from a saved analysis snapshot.

Guidance says whom to involve first and how, using only configured finding categories and
the selection route (direct topic match or configured handoff). It never predicts attitude,
support or approval, and it does not change the stored run or its identifier.
"""
from typing import Literal
from .models import AnalysisRun, Model, Text

VERSION = 'engagement-0.1.0'
Level = Literal['involve_before_pilot', 'shape_together', 'confirm_handoff']
LABELS = {
    'involve_before_pilot': 'Involve before any pilot',
    'shape_together': 'Invite to help shape the idea',
    'confirm_handoff': 'Confirm the handoff first',
}
NOTE = ('Guidance follows configured categories and selection routes. '
        'It does not predict attitude, support or approval.')


class EngagementAdvice(Model):
    persona_id: Text
    persona_name: Text
    level: Level
    label: Text
    reasons: list[Text]
    finding_ids: list[Text]


class EngagementGuidance(Model):
    version: Literal['engagement-0.1.0'] = VERSION
    run_id: Text
    advice: list[EngagementAdvice]
    owner_gaps: list[Text]
    note: Text = NOTE


def _direct(run: AnalysisRun) -> set[str]:
    scenario = run.scenario
    return {r.id for r in run.organization.responsibilities
            if set(r.tags) & set(scenario.impact_tags) or set(r.asset_ids) & set(scenario.asset_ids)
            or set(r.process_ids) & set(scenario.process_ids)}


def guidance(run: AnalysisRun) -> EngagementGuidance:
    organization = run.organization
    responsibilities = {r.id: r for r in organization.responsibilities}
    direct = _direct(run)
    advice = []
    for order, selection in enumerate(run.selections):
        persona = next(p for p in organization.personas if p.id == selection.persona_id)
        findings = [f for f in run.findings if f.responsibility_id in persona.responsibility_ids]
        safety = [f for f in findings if f.category == 'safety']
        touched = [rid for rid in persona.responsibility_ids if rid in direct]
        if safety:
            level = 'involve_before_pilot'
            reasons = ['Safety hypothesis: ' + f.consequence for f in safety]
            reasons.append('Safety questions stay open until this role has answered them, including after a dismissal.')
        elif touched:
            level = 'shape_together'
            reasons = [f'Directly affected responsibility: {responsibilities[rid].name}. '
                       'Their knowledge determines whether and how the idea can work.' for rid in touched]
        else:
            level = 'confirm_handoff'
            reasons = [f'Reached only through a configured handoff: {d.explanation}'
                       for d in run.dependencies if d.to_responsibility in persona.responsibility_ids]
            reasons.append('Check whether the handoff applies to this idea before a wider consultation.')
        advice.append((list(LABELS).index(level), order, EngagementAdvice(
            persona_id=persona.id, persona_name=persona.name, level=level, label=LABELS[level],
            reasons=reasons, finding_ids=[f.id for f in findings])))
    gaps = [f'No owner configured for {responsibilities[rid].name}. Find the responsible person before relying on this review.'
            for rid in run.uncovered_responsibilities]
    return EngagementGuidance(run_id=run.id, advice=[item for *_, item in sorted(advice, key=lambda a: a[:2])],
                              owner_gaps=gaps)
