# EvalGate Observatory

React and TypeScript dashboard over the existing Python evaluation engine.
See the root README for setup, local serving and the live playground limits.

`npm ci`, `npm run lint`, `npm run format:check`, `npm run build`.
`npm run dev` proxies API calls to the local server on port 8000.

Views never calculate replacement benchmark scores in the browser. The Python
API validates recorded artifact hashes and recomputes policy comparisons.
Fonts are bundled locally. Theme preference is the only browser-persisted state.
