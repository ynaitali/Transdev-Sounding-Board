# Research and product boundaries

The owner's supplied Q&A is the requirements authority in this milestone. The public
[challenge brief](https://ov-connect.nl/nl/transdev/digitaal-klankbord-voor-nieuwe-ideeen/brief)
could not be fetched on 2026-10-28; no additional claims were inferred from it.

Transdev has passenger profiles; internal personas will be developed with departmental input.
Historical projects may support project-level retrospective evaluation, not persona-level ground truth.
The initial audience is the three-person innovation group; standalone administration and AWS/Bedrock compatibility matter.
All current organizational fixtures are developer-authored illustrations, not Transdev evidence.

Design guidance supplied by owner (paper claims/artifacts not independently reviewed in this milestone):
- [PersonaCite](https://arxiv.org/abs/2601.22288), [self-report grounding](https://arxiv.org/abs/2411.10109),
  [Co-Persona](https://arxiv.org/abs/2506.18269): evidence boundaries and human verification.
- [SCOPE](https://arxiv.org/abs/2601.07110), [Persona-L](https://arxiv.org/abs/2409.15604): behavioral context and accessibility constraints. Check artifact licenses before reuse.
- Value Sensitive Design: direct/indirect stakeholders, interests and conflicts; current dependency mapping is an initial mechanism, not a complete VSD implementation.
- [Corrective RAG](https://arxiv.org/abs/2401.15884), [ALCE](https://aclanthology.org/2023.emnlp-main.398/): retrieved text must actually support claims. Deferred until evidence ingestion.
- [SimBench](https://github.com/pitehu/SimBench_release), [When Synthetic Users Fail](https://arxiv.org/abs/2607.26348): evaluate against observations; never report synthetic percentages as validated forecasts.
- PersonaCraft publication identification and review remain pending before using it as an attributed technical foundation.

Commercial workflow references supplied by owner: [Synthetic Users](https://www.syntheticusers.com/),
[Candor](https://www.runcandor.com/), [Aaru](https://aaru.com/simulation), [Simile](https://www.simile.com/),
[Evidenza](https://www.evidenza.ai/). These are workflow inspirations only; current functionality was not independently verified here.
Real feedback and disagreement remain important; synthetic hypotheses cannot substitute for consultation.
No research code/data or proprietary implementation was copied.

## Public challenge and Q&A recheck — 3 November 2026

The working public brief is now accessible on [Starthubs](https://starthubs.co/nl/transdev/digitaal-klankbord-voor-nieuwe-ideeen/brief).
The dynamically loaded [Q&A](https://starthubs.co/nl/transdev/digitaal-klankbord-voor-nieuwe-ideeen/questions)
was read in Chromium. A reply dated October22 permits traceable own/public data; Transdev's
October26 reply says its data cannot be supplied before submission. The October30 request for
an example review has no visible answer. No external messages were sent. The detailed prior owner
Q&A summary remains separately attributed, rather than being represented as text on this public page.
See CHALLENGE_ALIGNMENT.md for actual fit, unresolved requirements and the UI correction.

## Complete official meeting Q&A verified for submission

The update links to the [official meeting Q&A PDF](https://starthubs.co/file/Vragen%20en%20antwoorden%20challenge%20Transdev.docx.pdf).
It was downloaded and read completely on November3, including continuation pages; copies are in
`local/submission-20261103/official-qna.{pdf,txt}`. It confirms the retained summary about existing
passenger profiles, approximately20internal perspectives, three innovation users, a standalone
roughly three-month PoC, optional persona interaction, project-level retrospective assessment and
eventual AWS/Bedrock operation. It explicitly values organizational context and consultation direction;
the dependency/consultation workflow belongs alongside passenger-facing feedback in the submission.
It also stresses demonstrated AI-persona/sounding-board experience, not merely ordinary chatbot use.
No prior applicant experience or company eligibility can be inferred from our software tests.
These requirements notes are submission/evaluation material, never model generation input.
