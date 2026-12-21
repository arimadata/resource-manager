---
description: Load before changing the package's exports, props, item shape or callback arguments, vite.config.js, or how it is published - the types webapp-frontend compiles against, which callbacks get lock or release, what the build ships and how CI publishes it, and where the code contradicts itself
glob: [src/**, vite.config.js, package.json, mise.toml]
updated_on: 2026-12-21
---

# resource-manager - Architecture

## The contract

`src/index.d.ts` is the contract: `ResourceManagerProps`, `ResourceManagerItem`,
`ResourceManagerHeader`, `ContextMenuItem` and `ResourceManagerPasteData`. It is written
by hand, not generated from the components; the `create-types-declaration` plugin in
`vite.config.js` copies it to `dist/index.d.ts`, which `types` in `package.json` names.
webapp-frontend imports these types in
`src/entities/{audience,mmm,report}/model/types/`, `src/pages/*/config/headers.ts` and
`src/features/ShareModal/`.

A callback's second argument depends on whether its event is in `modalEvents` in
`src/hooks/useEventBroker.js`; `src/hooks/useUserEventHandler.jsx` does the calling.

| Callbacks                                        | Second argument                | UI locked                                                                                            |
| ------------------------------------------------ | ------------------------------ | ---------------------------------------------------------------------------------------------------- |
| `onCreateItem`, `onShare` (`modalEvents`)        | `release`                      | from the call until `release()`; the callback must return a cleanup function, which `release()` runs |
| every other event-broker `on*`                   | `lock`                         | only once the callback calls `lock()`, which returns `release`                                       |
| `onPageChange`, `onPathChange`, `onColumnResize` | none (not event-broker events) | never                                                                                                |

Resizing is on unless `allowColumnResize` is `false`. Every column but the last gets a
handle (`ItemList/ColumnResize.jsx`). A drag writes `grid-template-columns` straight to
the DOM so rows don't re-render, pinning the column to a px width capped at the list's
width minus the other columns' minimums. On release, `ItemList` stores the dragged
column and any px-width neighbour it squeezed, and calls `onColumnResize` once for
each. Storing the neighbours keeps the dragged column from jumping back. A stored width
holds until the host passes a different `width`, and is lost on unmount. Double-click
drops it. Track minimums are `minWidth`, else `getColumnMinWidth` (80px, 160px for the
name column) with resizing on, or 0 with it off. A string `minWidth` (any CSS length) is
measured in px at drag start, in a hidden probe as wide as the grid's content box.

Moving an event into or out of `modalEvents` changes its callback's type in
`src/index.d.ts` and the README's Modal Events section.

## The build

`vite build` runs in library mode from `src/index.js` and writes ES and CJS bundles to
`dist/`. Only `react` and `react-dom` are external (peer dependencies); every other
import is bundled, `react-collapsed`, `react-icons` and `prop-types` included. The
`inline-css` plugin moves the components' compiled SCSS into the JS bundle, which
appends a `<style>` to `document.head` on import, so the package ships no CSS file.
`dist/` is gitignored and not published from a local build. Run `mise run publish`
(or `gh workflow run publish.yaml --repo arimadata/resource-manager --ref dev`) runs
`../.github/workflows/publish.yaml`, which builds GitHub's `dev` and publishes its
`package.json` version through npm trusted publishing, with no npm token. A version bump
not yet merged to `dev` is not what gets published. npm trusts the workflow by its file
name, set in the package's settings on npmjs.com: renaming the file fails publishing
with E404.

## Where the code contradicts itself

- `prop-types` is imported but not declared in `package.json`; it resolves only because
  `eslint-plugin-react` depends on it. Under React 19 it validates nothing.
- `propTypes` and `src/index.d.ts` disagree: `propTypes` declares `onCreate`, which
  nothing reads, and omits `getStyle` on headers, which `ItemList/Item.jsx` calls; to
  `propTypes` `resourceType` is any string, to the types `"mmm" | "report" |
"audience"`.
- The JSDoc above `ResourceManager` describes every callback as returning a cleanup
  function; only the `modalEvents` callbacks do.
- `.eslintrc.cjs` sets the React version to `18.2`; the package targets React 19.
