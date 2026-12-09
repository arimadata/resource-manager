# resource-manager - AGENTS.md

## Boundary

The public npm package `@arimadata/resource-manager`, built from `src/index.js`, whose
only export is `ResourceManager`. Anyone may install it; ours is webapp-frontend, which
imports the component and the types in `src/index.d.ts` and pins the version in its
committed `package-lock.json`. The package stores nothing and calls no API: the host
persists every change through the `on*` callbacks.

The local demo - `src/main.jsx`, `src/App.jsx`, `src/exampleModals/`, `src/api/` - is
what `npm start` serves, and never ships. `../backend/` is the example Flask API it
calls, and is not part of this project.

Write in `src/`, `docs/`, `tools/`, `README.md`, `../README.md` and `ARCHITECTURE.md`.

## Conventions

- A prop is declared in four places that nothing checks against each other: the
  parameters and defaults of `ResourceManager` in
  `src/ResourceManager/ResourceManager.jsx`, `ResourceManager.propTypes` below them,
  `ResourceManagerProps` in `src/index.d.ts`, and the Props table of both READMEs.
  Change all four. `src/index.d.ts` is hand-written and the only one enforced:
  webapp-frontend compiles against it, and React 19 ignores `propTypes`. An item field
  is the same, with `ResourceManagerItem`.
- `README.md` ships to npm (`files` in `package.json`); `../README.md` is the GitHub
  page. Keep them identical but for the TODO section at the end of `README.md`.
- Nothing reachable from `src/index.js` imports `src/api/` or `src/exampleModals/`: the
  build bundles every import but `react` and `react-dom`, so the demo's axios would ship
  inside the package.
- `allowCopy` is declared, and the READMEs give it a default of `true`, but
  `ResourceManager` forces it to `false`: copy is not implemented.
- There are no tests. `npm run build` must pass. `npm run lint` already fails on
  existing code (13 errors, 20 warnings, measured 2026-11-08), so judge only the lines
  you changed.

## Stop

- Changing `version` in `package.json`, or publishing: a published version can never be
  reused. Report `BLOCKED`, saying whether the change breaks a prop, an item field or a
  callback's arguments: webapp-frontend's `^0.1.18` accepts every `0.1.x`, so a breaking
  change needs `0.2.0`.
- Removing or renaming a prop, an item field or a callback argument: webapp-frontend
  breaks on its next update. Propose the change with the webapp-frontend edit it needs.
- Any change in `../backend/`.

## Map

| Path              | Description                                                                                                                                                                                                                                           | Glob                                       | Updated    |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ | ---------- |
| `ARCHITECTURE.md` | Load before changing the package's exports, props, item shape or callback arguments, or vite.config.js - the types webapp-frontend compiles against, which callbacks get lock or release, what the build ships, and where the code contradicts itself | `src/**`, `vite.config.js`, `package.json` | 2026-11-08 |
