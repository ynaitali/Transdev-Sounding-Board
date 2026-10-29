# Product design standards

Build a precise, restrained enterprise workbench. Take cues from Linear, GitHub and Vercel:
clear navigation, compact typography, useful density and predictable controls. Design around
ideas, responsibilities, operational impacts, sources and human decisions. Preserve existing
workflows; improve the surface involved in each milestone rather than redesign unrelated pages.

## Tokens

| Token | Value / use |
| --- | --- |
| Typeface | Locally bundled Manrope (OFL), Arial fallback; no external font requests |
| Type | Body 14–16px, supporting text 12–13px, section 18px, page title 26–28px; line height 1.5–1.65 |
| Ink / muted | `#1e1e1e` / `#625e62` |
| Surface / quiet surface / border | White / `#f7f5f2` / `#e0dcd8` |
| Identity / action | Transdev red `#ff0000` for small identity accents; burgundy `#920024` for white-text actions |
| Spacing | 4, 8, 12, 16, 24, 32px; consistent alignment before extra decoration |
| Shape | 4–6px corners; 1px dividers; no decorative shadows |

## Components and behavior

Use native accessible Streamlit controls, visible labels, keyboard focus, explicit action verbs,
inline validation and persistent inputs after errors. One primary action per task. Prefer lists,
tables, separators and document text to repeated cards. Use side-by-side context and action on
wide screens, stacked in reading order on mobile. Show provenance, unknown dates, hypotheses and
conflicting judgments in words, not color alone. Render imported source text literally; escape
custom HTML. Empty, loading, disabled, success and error states must explain the next action.
Never show invented statistics, endorsements or controls that do nothing.

## Review gate for every frontend change

Research relevant established interfaces first. Run the real app on localhost **8517**. Exercise
the affected workflow and inspect screenshots at desktop (1440px), laptop (1280px) and mobile
(390px). Check overflow, alignment, focus, labels, contrast, wrapping, touch targets and actual
saved results. Critique unnecessary containers, excessive space and weak hierarchy; fix and
inspect again. Save screenshots only in ignored `local/design/`. Report what was actually
verified; browser checks do not constitute an accessibility audit or user study.

Avoid nested cards, oversized radii, purple gradients, glass, glow, decorative charts, generic
SaaS hero headings, excessive badges/icons, unnecessary motion and fake completeness.

## References and asset provenance

- [Vercel interface guidelines](https://vercel.com/design/guidelines): interaction, hierarchy, focus and responsive behavior.
- [no-slop-ui](https://github.com/LeoStehlik/no-slop-ui): design critique reference (MIT); no runtime dependency.
- [Primer data tables](https://primer.style/product/components/data-table/): dense, scan-friendly information patterns.
- [Transdev identity](https://brandguide.transdev.nl/transdev/huisstijl/) and [logo rules](https://brandguide.transdev.nl/files/en-transdev-brandbook-2024-lettertype.pdf): preserve supplied SVG proportions and clear space. Warm neutral is a project choice. No claim of official design approval.
- [Manrope source/license](https://github.com/google/fonts/tree/main/ofl/manrope): local font and license in `transdev/assets/`.

`presentation.py` and `assets/workbench.css` own presentation. Scope feature-specific styling to
keyed containers. Framework selectors require browser inspection when Streamlit is upgraded.
