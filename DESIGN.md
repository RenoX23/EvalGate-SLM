# EvalGate dashboard design

## 1. Visual Theme & Atmosphere

A precise evaluation workspace: quiet, light, structured and readable. Use the
provided Strata screenshot's visual restraint as reference. Every chart and status
must link to evidence. Dark mode receives a separate palette, not a color inversion.

## 2. Color

Light: canvas #f4f6f7, surface #ffffff, ink #18252b, muted #5c6c75,
border #dce3e6, teal #087f72. Dark: canvas #0f171b, surface #162126,
ink #e7edee, muted #a1b2bc, border #2b3b42, teal #61d2bb.
Use red and amber only for failures, incomplete evidence and meaningful warnings.
Status must also have text or an icon. No gradients, glow, glass or confetti.

## 3. Typography

Self-host Manrope for interface text and IBM Plex Mono for code and technical
values. Base 16px; primary controls 14px, chart labels 13px and secondary metadata
12–13px. Keep dense evidence readable at desktop and mobile widths.
Use tabular numbers, medium-weight labels and clear 30px page titles. Limit line
length in case text. Respect browser zoom and font settings.

## 4. Spacing & Grid

Desktop sidebar 232px; content padding 32px, panel gap 20px. Use an 8px spacing
scale with 4px refinements. Panels have 1px borders and 8–12px radius. Tables align
text left and numeric columns right. Do not wrap every sentence in another card.

## 5. Layout & Composition

Five destinations: Overview, Compare, Cases, Release gate and Playground. Maintain
one shell and shared run selectors. Overview has a single metric strip, a dominant
comparison chart, a decision panel and an evidence table. Use responsive grids;
mobile navigation and tables must remain usable without shrinking text.

## 6. Components

Consistent buttons, selects, searchable tables, semantic status labels, segmented
filters, accessible dialogs and a case inspection drawer. SVG charts use real
values, labels and equivalent textual information. Never draw invented time-series
traffic or pretend unavailable metrics are zero. Incomplete runs show no full score.

## 7. Motion & Interaction

Use brief opacity and color transitions, visible keyboard focus, working navigation,
hover details and meaningful click-through. No animated counters or distracting
page entrances. Honor reduced motion. Persist the theme choice in local storage;
use system preference on first visit. All controls work with keyboard and touch.

## 8. Voice & Brand

EvalGate: evidence before release. Use direct labels: Meets policy, Fails policy,
Incomplete, Recorded study and Live request. A policy pass is never called secure
or production-ready. Distinguish saved experiments, policy simulations and new
single-case requests. Credentials never enter browser state or responses.

## 9. Anti-patterns

No purple gradients, decorative AI illustrations, fake uptime/traffic, large hero,
meaningless KPI tiles, emoji navigation, excessive pill badges or tiny chart text.
Do not claim confidence, training, routing savings, billing or missing timing.
Do not copy Strata's logo, name, data or exact screen layout.
