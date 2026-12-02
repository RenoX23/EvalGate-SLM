# Local dashboard implementation

Read DESIGN.md, design-contract.md, docs/results.md and the Python gate/run APIs.
Implement React/TypeScript in web/ and a small FastAPI interface over recorded data.
Serve production assets and API from one local process. Keep recorded experiments
immutable and live single-case experiments separate. Do not expose filesystem paths
as API inputs. Use fixed model/prompt/run allowlists, bounded requests and SQLite
reservations for enabled live use. Recompute policy with the existing Python gate.

Use Manrope, IBM Plex Mono and the specified light/dark tokens. Use icons and SVG
data graphics; decorative bitmap imagery is unnecessary for this workspace. Prove
the overview at desktop width, then compare/cases/gate/playground, dark mode and
mobile. Data tables must survive narrow screens. Add meaningful API/UI checks,
update setup/run instructions and request an independent audit. Keep hosting deferred
until the user's local review. No registration or cloud publication in this stage.
