# Visual direction — operational field notes

The workspace should feel like a considered tool for reviewing transport operations: clear typography,
practical questions, numbered sections and a visible relationship between people and responsibilities.
The idea brief is the focal point; a quiet route-like guide explains the steps alongside it.
Consultation results are working notes with actual questions, rather than repetitive dashboard cards.

## Research and decisions

- [Transdev Netherlands identity](https://brandguide.transdev.nl/transdev/huisstijl/): primary red `#ff0000`, white,
  charcoal `#1e1e1e`; secondary burgundy `#920024`, plum `#392150`, blue `#0077a3`, teal `#36a5ac`.
  Use the primary red for small identity accents. Burgundy provides readable white button text.
  Plum anchors headings and summary figures. Warm paper `#f7f5f2` is a project neutral, not an official brand color.
- [Official logo rules](https://brandguide.transdev.nl/files/en-transdev-brandbook-2024-lettertype.pdf):
  use the supplied asset, preserve its proportions and give it clear space. The SVG is not recolored or redrawn.
- [Nielsen Norman visual principles](https://media.nngroup.com/media/articles/attachments/Principles_Visual_Design-A4.pdf):
  relative scale, hierarchy and contrast should make importance clear. A page title, section headings and smaller supporting text organize this app.
- [Michelin dashboard guidance](https://designsystem.michelin.com/data-visualization/design-guidelines/principles-of-a-dashboard):
  keep important information prominent and use color and decoration sparingly. Counts describe real findings, not fabricated progress scores.
- [Manrope](https://github.com/google/fonts/tree/main/ofl/manrope): open-licensed, locally bundled typography with a warmer geometric character.
  This substitutes for proprietary brand fonts; it is not a claim of official Transdev design approval.

## Implementation and limits

`presentation.py` owns local assets and small escaped HTML fragments. Native Streamlit forms, labels, focus,
validation and persistence stay intact. `assets/workbench.css` styles native controls and keyed containers without generated class names.
Some `data-testid` and BaseWeb selectors are framework details: inspect the browser when upgrading Streamlit.
JavaScript execution is not enabled in the app. User content passed into custom HTML is escaped.
Native evidence/assumption labels and safety review behavior remain visible.

Desktop and mobile checks include the real browser, local font loading, logo visibility, overflow,
idea-to-consultation flow, safety-question access and organization editing. These do not replace an accessibility audit or user study.
Screenshots are stored in ignored `local/design/`; they may contain local proposal text and are not committed.
The app stays on localhost port **8517**.
