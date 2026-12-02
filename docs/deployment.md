# Deployment

Production: **https://evalgate-slm.vercel.app**

The user approved the local dashboard before publication. Vercel hosts both the
existing Python engine and the built React frontend; no separate backend service
or production database is needed for the recorded study.

## Public versus local behavior

| Feature | Public dashboard | Local application |
|---|---|---|
| Recorded results, latency and cost evidence | Available | Available |
| Search/filter cases and exact outputs | Available | Available |
| Paired comparisons and policy experiments | Available | Available |
| Light/dark themes | Available | Available |
| Paid single-case inference | Disabled | Explicit `--live` enablement |
| Provider credentials and budget database | Not loaded or created | Server-side when enabled |

The public playground explains the local workflow. It does not pretend that a
recorded response is a new inference. Disabled budget counters are unknown, not
zero. No provider key was configured for this deployment.

## Configuration

- `app.py` exports the ASGI application with `public_demo=True`, overriding
  any attempted live enablement. The repository root is resolved from that file.
- `.python-version` selects Python 3.12. CI verifies Python 3.11 and 3.12.
- `vercel.json` uses the FastAPI preset, builds the frontend from its lockfile,
  and bounds function duration at 60 seconds.
- `web/dist/assets` and the index are served with the API from the same origin.
- Hosts are restricted to the canonical domain, loopback and Vercel's supplied
  deployment/production domains. Browser policy POSTs accept same-host HTTPS
  origins. Local-only behavior retains its loopback checks.
- `.vercelignore` excludes credentials, environments, local budget state,
  browser profiles, planning documents, caches and generated build outputs.
  Additional function exclusions reduce the runtime bundle.

The first upload's dry run contained 112 source files, about 2.5 MB, and explicitly
excluded the root `.env` and CLI-generated `.env.local`. The remote build
installed Python dependencies, compiled TypeScript and built the frontend.

## Reproduce and publish

From a clean checkout, follow the root README's Python and Node setup. Run:

```sh
python -m ruff check .
python -m ruff format --check .
python -m mypy
python -m pytest
python -m build
npm --prefix web ci
npm --prefix web run lint
npm --prefix web run format:check
npm --prefix web run build
```

Authenticate to your Vercel account, link your own project, then inspect the
upload and publish:

```sh
npx vercel@68.2.0 link
npx vercel@68.2.0 deploy --dry --json
npx vercel@68.2.0 deploy --prod
```

Use `npx.cmd` on PowerShell if its script execution policy blocks `npx`.
The project uses the existing Hobby account; no paid add-on was provisioned.
Publishing is an explicit CLI operation, not an automatic Git-push deployment.
GitHub CI runs on pushed commits independently.

## Verification and limitations

Check the canonical URL using an ordinary browser without a Vercel login. The
deployment's generated URL can have platform protection while the production
alias remains public; a successful authenticated CLI request alone is not a
public-access check.

Verify `/api/health`, study and case counts, a passing complete comparison, a
blocked incomplete comparison, both themes and policy changes. The public
`/api/playground` configuration must report `enabled: false`, `public_demo: true`
and `budget: null`; a valid POST must return 503. Environment-file URLs must
return 404. No verification needs a paid model request.

Serverless startup and policy recomputation can take longer than cached reads.
No production throughput or availability SLA is claimed. The small synthetic
study's quality and security limits remain in `docs/results.md`.
