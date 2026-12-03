/**
 * Each header's `width` can be a number (pixels), a valid CSS length (e.g. "20%", "12rem"),
 * or omitted — in which case the column defaults to `1fr` and fills available space.
 *
 * `fixed` ({ columnName, width }) pins one column to exactly `width` pixels while it is
 * being dragged.
 */

const DEFAULT_COLUMN_MIN_WIDTH = 80;
const DEFAULT_NAME_COLUMN_MIN_WIDTH = 160;

export const getColumnMinWidth = (header) =>
  header.minWidth ??
  (header.isNameColumn
    ? DEFAULT_NAME_COLUMN_MIN_WIDTH
    : DEFAULT_COLUMN_MIN_WIDTH);

export const buildGridTemplateColumns = (
  headers,
  { allowColumnResize = false, fixedColumn } = {},
) =>
  headers
    .map((header) => {
      if (fixedColumn && fixedColumn.columnName === header.columnName)
        return `${fixedColumn.width}px`;

      const minWidth = allowColumnResize
        ? getColumnMinWidth(header)
        : header.minWidth;
      const minTrackWidth = minWidth > 0 ? `${minWidth}px` : "0";

      const normalizedHeaderWidth =
        typeof header.width === "number" ? `${header.width}px` : header.width;
      return `minmax(${minTrackWidth}, ${normalizedHeaderWidth || "1fr"})`;
    })
    .join(" ");
