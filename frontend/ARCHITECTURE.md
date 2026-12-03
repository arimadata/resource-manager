---
description: Load before changing the package's exports, props, item shape or callback arguments, or vite.config.js - the types webapp-frontend compiles against, which callbacks get lock or release, what the build ships, and where the code contradicts itself
glob: [src/**, vite.config.js, package.json]
updated_on: 2026-11-08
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

Column resizing is on unless `allowColumnResize` is `false`. During a drag the handle in
`ItemList/ItemsHeader.jsx` writes the list's `grid-template-columns` straight to the
DOM, so the rows do not re-render; on release `ItemList` stores the width in its own
state and calls `onColumnResize` with the header and its new `width`, which is
optional. A stored width applies only while
the header's `width` prop is still what it was at the drag, so a host that passes a new
`width` takes the column back. The stored widths are lost on unmount; keeping them is
the host's job, through `onColumnResize`. A header's `minWidth` is the track minimum;
without it the track minimum stays 0 and only drags stop at the defaults at the top
of `ItemList/ItemsHeader.jsx`.

Moving an event into or out of `modalEvents` changes its callback's type in
`src/index.d.ts` and the README's Modal Events section.

## The build

`vite build` runs in library mode from `src/index.js` and writes ES and CJS bundles to
`dist/`. Only `react` and `react-dom` are external (peer dependencies); every other
import is bundled, `react-collapsed`, `react-icons` and `prop-types` included. The
`inline-css` plugin moves the components' compiled SCSS into the JS bundle, which
appends a `<style>` to `document.head` on import, so the package ships no CSS file.
`dist/` is gitignored: a published version is whatever the publisher's working tree
built.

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
