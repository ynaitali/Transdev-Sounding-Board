# Five-minute offline presentation

Audience: Camiel / challenge reviewers. Youssef is the sole developer. Testing: **tested internally**.
Use the existing deterministic engine; no GPU, model service, credentials or internet is required.
The optional model experiment is not part of this demonstration. No measured accuracy is claimed.

## Prepare

From the repository root:

```bash
bash scripts/run_demo.sh --prepare-only
bash scripts/run_demo.sh
```

Open http://127.0.0.1:8517. The launcher prepares an isolated fictional demo once and reuses it
without reseeding edits or replacing historical runs. It refuses an unrelated/partial demo folder
and an occupied port. It never stops another process. Port 8501 belongs to another project.
If 8517 is already occupied, inspect its database/process before deciding which server to use.
Normal project databases and prior demo/evaluation artifacts remain untouched.

Copy the three short run IDs printed during preparation into your notes. The identical idea title
appears three times in **Saved reviews**; distinguish snapshots by their displayed run IDs.
`local/demos/offline-presentation/WALKTHROUGH.md` records them too. The freshest snapshot is the
scripted correction, so explicitly choose the linked/discovery run for the main presentation.

## 0:00–0:40 — Introduce the decision

Say: “This is a fictional demonstration. We want to charge four buses at another location overnight
while retaining morning dispatch. Charging capacity, charging windows and movement times are
unknown. These positions are placeholders; real ownership would be configured with Transdev.”

Show the narrow-scope saved idea and its assumptions. Explain that the scope names power connection
and safety, while organizational handoffs can bring other responsibilities into the consultation.

## 0:40–1:50 — Show whom to consult and why

Choose the **discovery** run in **Saved reviews**. Open **Operational handoffs** and show:

Power connection → charging readiness → service planning → workforce coordination.

Say: “These links are supplied provisional organizational knowledge. The tool follows them and
explains each selection. Before assuming morning dispatch is feasible, we would investigate
charging windows and vehicle movements, and whether resulting duty changes affect staffing.”

Open **Why consult...?** for the workforce placeholder and show its **Registry path**. The direct
trigger, intermediate responsibilities and handoff IDs make the selection inspectable. Do not
claim the tool independently discovered or verified those relationships. Keep safety questions visible.

## 1:50–2:50 — Inspect conflicting information

In **Evidence library**, search **capacity**. Show both fictional notes: one leaves power capacity
unresolved; another draft assumes launch readiness without a confirmed agreement.

Say: “Finding a passage does not prove readiness. A person can inspect exact quotations and record
support, contradiction or context for a specific claim. The original source version is retained.”

Do not pre-fill a supporting judgment for presentation or treat a fictional note as an operational
finding. The system does not automatically feed these documents to a model or resolve the conflict.

## 2:50–4:00 — Show a correction without losing history

Return to **Saved reviews** and select the **corrected** run. Workforce is no longer selected;
then select **discovery** again to show the original consultation still exists. Optionally open
**Knowledge history**, inspect revisions 2 and 3, and preview the linked idea against revision 3.

Say: “The setup includes a scripted removal of an unconfirmed staffing link. We can inspect how
that edit changes the consultation without overwriting the original. This does not establish that
staffing is irrelevant; it remains a point for an operational owner to review.”

Use these prepared snapshots for a reliable presentation. Live editing is optional rehearsal work,
not a dependency of the five-minute demo. Do not delete an existing rehearsal to reset it.

## 4:00–5:00 — Show the deliverable and close

Download the readable report and complete record from the linked saved review. Point to the
consultations, questions, assumptions and source/review history, rather than presenting hypothesis
counts as performance metrics.

Say: “The output is a consultation brief: whom to involve, why, and what needs investigating.
The next pilot would configure actual responsibilities with the innovation team and evaluate
usefulness against agreed cases. This prototype was tested internally; analytical accuracy has
not been independently established.”

If asked about AI: “We tested optional local-model reasoning. The small model did not demonstrate
useful additional depth, so this demo uses the explainable operational workflow. Model selection
and measured usefulness remain pilot work.”

## Offline fallback

If the UI cannot be opened, present `discovery-discovery.md`, `discovery-corrected.md`,
`discovery-summary.json` and the two source notes in `data/demos/electric_depot/`.
The November 1 silent walkthrough and correction-result clip remain under
`local/submission-20261101/`. They show the actual earlier workflow and are not a user study.
All files remain labeled fictional/illustrative; no model-generated insight is implied.

## Updated opening after the November 3 alignment review

Start in **Idea workspace** with the illustrative fragrance-dispenser example. Continue to affected
perspectives, confirm or correct the starting topics, enter your own reviewer name, then create the
review. The first result tab is **Feedback by perspective**, with potential impacts and questions.
Example starting topics are fixture configuration, not independently inferred scope. Review details,
model options and audit counts are available on demand. See CHALLENGE_ALIGNMENT.md for the actual
capability gaps; this UI correction does not establish passenger-profile feedback or analytical quality.
The charging snapshot walkthrough above is useful as a secondary context/history demonstration.

## New primary demo: source-context passenger comparison

Open **Passenger demo**. In three minutes:

1. Show A: audio only with a manual trigger. Inspect the hearing-loss concern and driver task.
2. Select B: audio + visual with automatic triggering. Show the changed visual-access and fallback
   questions. Sight-loss feedback stays the same because both versions include audio; audibility
   is still untested. This is deliberate conditional reasoning, not a prediction of passenger reactions.
3. Expand **Source and reasoning**. Show the excerpt, publisher, location and UK applicability limit.
   Explain that the need interpretation and rule are curated, not an independent evidence judgment.
4. Try **unknown** visible information to show that unspecified equipment is not assumed present.
5. Save A and B and inspect **Previously saved passenger demos**. Original source/rule/design
   snapshots remain available. Keep **Operational checks retained** in the review.

No model service or additional hardware is needed. See PASSENGER_DEMO.md for preparation/exports.
The fragrance flow remains an example of entering a new idea; the charging graph demonstrates
organizational context/history. Earlier recordings and PDF drafts predate this source-context slice.
