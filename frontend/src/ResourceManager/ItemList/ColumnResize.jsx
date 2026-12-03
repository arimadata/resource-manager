import { useRef } from "react";
import PropTypes from "prop-types";
import {
  buildGridTemplateColumns,
  getColumnMinWidth,
} from "../../utils/buildGridTemplateColumns";

const getRenderedTrackWidths = (grid) => {
  const gridStyle = getComputedStyle(grid);
  const splittedWidths = gridStyle.gridTemplateColumns.split(" ");
  return splittedWidths.map(parseFloat);
};

const consumeEvent = (e) => {
  e.stopPropagation();
  e.preventDefault();
};

const suppressNextClick = () => {
  window.addEventListener("click", consumeEvent, { capture: true, once: true });
  setTimeout(
    () => window.removeEventListener("click", consumeEvent, { capture: true }),
    0,
  );
};

export const ColumnResize = ({
  header,
  columnIndex,
  headers,
  gridRef,
  onResizeEnd,
  onResizeReset,
}) => {
  const dragRef = useRef(null);

  const handlePointerDown = (e) => {
    const grid = gridRef.current;

    if (e.button !== 0 || !grid) return;

    consumeEvent(e);

    const trackWidth = getRenderedTrackWidths(grid)[columnIndex];
    const parentWidth =
      e.currentTarget.parentElement.getBoundingClientRect().width;
    const startWidth = Number.isFinite(trackWidth) ? trackWidth : parentWidth;

    // The column may grow only into the room the others leave at their minimums, so the list never gets wider than the resource manager.
    const otherColumnsMinWidth = headers.reduce(
      (sum, other, index) =>
        index === columnIndex ? sum : sum + getColumnMinWidth(other),
      0,
    );
    const gridStyle = getComputedStyle(grid);
    const gridContentWidth =
      grid.clientWidth -
      parseFloat(gridStyle.paddingLeft) -
      parseFloat(gridStyle.paddingRight);
    const widthDelta = gridContentWidth - otherColumnsMinWidth;
    const minWidth = getColumnMinWidth(header);
    const maxWidth = Math.max(minWidth, Math.floor(widthDelta));

    dragRef.current = {
      startX: e.clientX,
      startWidth,
      minWidth,
      maxWidth,
      width: null,
      target: e.currentTarget,
    };
    e.currentTarget.setPointerCapture(e.pointerId);
    e.currentTarget.classList.add("dragging");
    grid.classList.add("resizing-column");
  };

  const handlePointerMove = (e) => {
    const drag = dragRef.current;
    const grid = gridRef.current;

    if (!drag || !grid) return;

    const requestedWidth = drag.startWidth + e.clientX - drag.startX;
    const maxWidth = Math.max(drag.minWidth, requestedWidth);
    const width = Math.round(Math.min(drag.maxWidth, maxWidth));

    if (width === drag.width) return;

    drag.width = width;
    grid.style.gridTemplateColumns = buildGridTemplateColumns(headers, {
      allowColumnResize: true,
      fixedColumn: { columnName: header.columnName, width },
    });
  };

  const finishDrag = (isCompleted) => {
    const drag = dragRef.current;
    if (!drag) return;

    dragRef.current = null;
    if (isCompleted) suppressNextClick();
    drag.target.classList.remove("dragging");

    const grid = gridRef.current;
    const resizedHeaders = [];

    if (isCompleted && drag.width !== null) {
      resizedHeaders.push({ ...header, width: drag.width });

      const renderedWidths = grid ? getRenderedTrackWidths(grid) : [];

      // Track sizes come back fractional (e.g. 80.03px): ignore differences under half a pixel.
      const subPixelTolerance = 0.5;

      headers.forEach((otherColumn, index) => {
        const renderedWidth = renderedWidths[index];

        const isNeighbour = index !== columnIndex;
        const hasPxWidth = typeof otherColumn.width === "number";
        const isMeasured = Number.isFinite(renderedWidth);
        const isRenderedLower =
          renderedWidth < otherColumn.width - subPixelTolerance;
        const wasSqueezed =
          isNeighbour && hasPxWidth && isMeasured && isRenderedLower;

        if (wasSqueezed)
          resizedHeaders.push({
            ...otherColumn,
            width: Math.floor(renderedWidth),
          });
      });
    }

    if (grid) {
      grid.classList.remove("resizing-column");
      grid.style.gridTemplateColumns = buildGridTemplateColumns(headers, {
        allowColumnResize: true,
      });
    }

    if (resizedHeaders.length > 0) onResizeEnd(resizedHeaders);
  };

  return (
    <div
      className="column-resize-handle"
      role="separator"
      aria-orientation="vertical"
      aria-label={`Resize ${header.columnName} column`}
      title="Drag to resize, double-click to reset"
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={() => finishDrag(true)}
      onPointerCancel={() => finishDrag(false)}
      onLostPointerCapture={() => finishDrag(false)}
      onClick={(e) => e.stopPropagation()}
      onDoubleClick={(e) => {
        e.stopPropagation();
        onResizeReset(header.columnName);
      }}
    />
  );
};

ColumnResize.propTypes = {
  header: PropTypes.shape({
    columnName: PropTypes.string.isRequired,
    minWidth: PropTypes.number,
    isNameColumn: PropTypes.bool,
    width: PropTypes.oneOfType([PropTypes.number, PropTypes.string]),
  }).isRequired,
  columnIndex: PropTypes.number.isRequired,
  headers: PropTypes.array.isRequired,
  gridRef: PropTypes.shape({ current: PropTypes.any }).isRequired,
  onResizeEnd: PropTypes.func.isRequired,
  onResizeReset: PropTypes.func.isRequired,
};
