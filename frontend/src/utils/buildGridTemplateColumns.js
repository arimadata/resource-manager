/**
 * Each header's `width` can be a number (pixels), a valid CSS length (e.g. "20%", "12rem"),
 * or omitted — in which case the column defaults to `1fr` and fills available space.
 * Each header's `minWidth` (pixels) is the track's minimum; omitted, it is 0.
 *
 * `override` ({ columnName, width }) replaces one column's width, in pixels, while that
 * column is being dragged.
 */

export const buildGridTemplateColumns = (headers, override) =>
  headers
    .map(({ columnName, width, minWidth }) => {
      const maxResizingWidth =
        override && override.columnName === columnName ? override.width : width;
      const minResizingWidth = minWidth > 0 ? `${minWidth}px` : "0";
      const normalizedMaxResizingWidth =
        typeof maxResizingWidth === "number"
          ? `${maxResizingWidth}px`
          : maxResizingWidth;
      return `minmax(${minResizingWidth}, ${normalizedMaxResizingWidth || "1fr"})`;
    })
    .join(" ");
