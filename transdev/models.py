from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

Text = Annotated[str, Field(min_length=1, pattern=r".*\S.*")]

class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

class Entity(Model):
    id: Text
    name: Text

class Responsibility(Entity):
    tags: list[Text] = Field(min_length=1)
    asset_ids: list[Text] = []
    process_ids: list[Text] = []
    question: Text
    consequence: Text
    category: Literal["operations", "safety", "accessibility", "technology", "cost"]

class Persona(Entity):
    department_id: Text
    responsibility_ids: list[Text] = Field(min_length=1)
    remit: str = ""
    priorities: list[Text] = []
    constraints: list[Text] = []

class Dependency(Model):
    id: Text
    from_responsibility: Text
    to_responsibility: Text
    explanation: Text

class EvidenceSource(Entity):
    description: Text
    provenance: Literal["illustrative", "documented_fact", "user_assumption"]

class Organization(Entity):
    provenance: Literal["illustrative"] = "illustrative"
    departments: list[Entity]
    assets: list[Entity]
    processes: list[Entity]
    responsibilities: list[Responsibility]
    personas: list[Persona]
    dependencies: list[Dependency]
    sources: list[EvidenceSource]

    @model_validator(mode="after")
    def references(self):
        def ids(items):
            keys = [x.id for x in items]
            if len(keys) != len(set(keys)):
                raise ValueError("duplicate identifiers")
            return set(keys)
        departments, assets, processes, responsibilities, _, _, _ = map(ids, (
            self.departments, self.assets, self.processes, self.responsibilities,
            self.personas, self.dependencies, self.sources))
        for role in self.personas:
            if role.department_id not in departments:
                raise ValueError(f"{role.name} references a missing department. Reassign the stakeholder first.")
            missing = set(role.responsibility_ids) - responsibilities
            if missing:
                raise ValueError(f"{role.name} references missing responsibilities: {', '.join(sorted(missing))}. Reassign the stakeholder first.")
        for responsibility in self.responsibilities:
            if not set(responsibility.asset_ids) <= assets or not set(responsibility.process_ids) <= processes:
                raise ValueError(f"{responsibility.name} references a missing asset or process. Update that responsibility first.")
        for dependency in self.dependencies:
            if {dependency.from_responsibility, dependency.to_responsibility} - responsibilities:
                raise ValueError(f"Handoff {dependency.id} references a missing responsibility. Update or remove that handoff first.")
        return self

class Scenario(Entity):
    description: Text
    impact_tags: list[Text] = Field(min_length=1)
    asset_ids: list[Text] = []
    process_ids: list[Text] = []
    assumptions: list[Text] = []

class Selection(Model):
    persona_id: Text
    reasons: list[Text]

class Finding(Model):
    id: Text
    scenario_id: Text
    responsibility_id: Text
    stakeholder_ids: list[Text]
    asset_ids: list[Text]
    process_ids: list[Text]
    consequence: Text
    explanation: Text
    evidence_refs: list[Text] = []
    evidence_status: Literal["hypothesis"] = "hypothesis"
    category: Text
    open_questions: list[Text]
    validation_action: Text
    review_status: Literal["pending"] = "pending"

class AnalysisRun(Model):
    id: Text
    engine_version: Text
    provider: Literal["offline-rules"] = "offline-rules"
    scenario: Scenario
    organization: Organization
    selections: list[Selection]
    findings: list[Finding]
    dependencies: list[Dependency]
    unmatched_tags: list[Text]
    uncovered_responsibilities: list[Text]
    warnings: list[Text]

class ReviewDecision(Model):
    finding_id: Text
    decision: Literal["accept", "dismiss", "comment"]
    comment: str = ""
    reviewer: Text

    @model_validator(mode="after")
    def require_comment(self):
        if self.decision == "comment" and not self.comment.strip():
            raise ValueError("comment action requires a comment")
        return self
