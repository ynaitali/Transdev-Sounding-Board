# Roadmap

1. **Implemented:** offline CLI, validated illustrative registry, explainable selection, directed dependencies, hypotheses, gaps, exports, SQLite runs and review history.
2. **Implemented:** persistent persona/responsibility registry, revision history, safe relationship editing and a local Streamlit workbench. Saved run snapshots stay intact; previews show the effect of registry edits. Initial intended users: three innovation staff.
3. **Implemented foundation:** ModelProvider + MockProvider + local Ollama adapter; human-reviewed scope, bounded structured hypotheses and generic/persona/structured comparison runner. Model quality remains unvalidated. Bedrock is deferred until access/model selection.
4. **Implemented foundation:** local text import, immutable source versions, SQLite FTS5 passage retrieval and explicit human claim/source judgments. Automated support checking and model retrieval remain deferred; embeddings only if justified.
5. Extend the current self-service interface with evidence inspection, better scope assistance and authenticated shared operation only when required.
6. Independent evaluation cases, historical project holdouts, security and AWS compatibility, demonstrated submission walkthrough.

Challenge deadline supplied by owner: 12 November 2026, 17:00 Netherlands time.
Describe only demonstrated capabilities. The approximately three-month PoC would develop about 20 internal personas with Transdev department input.
A new prototype cannot establish prior experience. Do not invent credentials or persona-level historical ground truth.
No staffing assumptions: Youssef is the sole developer. No public deployment or paid infrastructure in milestone 1.

Product direction: prioritize useful discoveries, visible evidence boundaries and few-step workflows. Measure analytical quality and usability; do not treat an attractive interface as validation.

Next accuracy task: obtain independently reviewed operational cases and assess a stronger model against the preserved baselines; prioritize actionable, non-redundant questions over schema acceptance or finding counts. The evidence library now supports local illustrative sources; real authorized sources and independent review remain needed.

Quality-assessment increment: concealed-label review packets, editable frozen checklists, issue/finding judgments,
review drafts and history, explicit identity reveal, separate failure counts and critical unresolved issues are implemented.
This enables human scoring; independent case material and real quality ratings remain pending.
The larger local candidate is tested separately and is not promoted automatically.

Evidence-workflow evaluation preparation now exports frozen analysis/source/search/history packets
with an ungraded manual worksheet. Independent cases, authenticated reviewer provenance and actual
analytical validation remain pending; illustrative workflow checks do not satisfy that milestone.
