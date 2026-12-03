import { useRef } from "react";
import PropTypes from "prop-types";
import { buildGridTemplateColumns } from "../../utils/buildGridTemplateColumns";

const DEFAULT_COLUMN_MIN_WIDTH = 80;
const DEFAULT_NAME_COLUMN_MIN_WIDTH = 160;

const getResizeMinWidth = (header) =>
  header.minWidth ??
  (header.isNameColumn
    ? DEFAULT_NAME_COLUMN_MIN_WIDTH
    : DEFAULT_COLUMN_MIN_WIDTH);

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
}) => {
  const dragRef = useRef(null);

  const handlePointerDown = (e) => {
    const grid = gridRef.current;

    if (e.button !== 0 || !grid) return;

    consumeEvent(e);

    const tracks = getComputedStyle(grid).gridTemplateColumns.split(" ");
    const trackWidth = parseFloat(tracks[columnIndex]);
    const parentWidth =
      e.currentTarget.parentElement.getBoundingClientRect().width;
    const startWidth = Number.isFinite(trackWidth) ? trackWidth : parentWidth;

    dragRef.current = {
      startX: e.clientX,
      startWidth,
      requestedWidth: null,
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
    const maxRequestedWidth = Math.max(
      getResizeMinWidth(header),
      requestedWidth,
    );
    const roundedRequestedWidth = Math.round(maxRequestedWidth);

    if (roundedRequestedWidth === drag.requestedWidth) return;

    drag.requestedWidth = roundedRequestedWidth;
    grid.style.gridTemplateColumns = buildGridTemplateColumns(headers, {
      columnName: header.columnName,
      width: roundedRequestedWidth,
    });

    const renderedWidth = parseFloat(
      getComputedStyle(grid).gridTemplateColumns.split(" ")[columnIndex],
    );
    const minDragWidth = Math.min(roundedRequestedWidth, renderedWidth);

    drag.width = Number.isFinite(renderedWidth)
      ? Math.round(minDragWidth)
      : roundedRequestedWidth;
  };

  const finishDrag = (isCompleted) => {
    const drag = dragRef.current;
    if (!drag) return;

    dragRef.current = null;
    if (isCompleted) suppressNextClick();
    drag.target.classList.remove("dragging");

    const grid = gridRef.current;
    if (grid) {
      grid.classList.remove("resizing-column");
      grid.style.gridTemplateColumns = buildGridTemplateColumns(headers);
    }

    if (isCompleted && drag.width !== null) {
      onResizeEnd({ ...header, width: drag.width });
    }
  };

  return (
    <div
      className="column-resize-handle"
      role="separator"
      aria-orientation="vertical"
      aria-label={`Resize ${header.columnName} column`}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={() => finishDrag(true)}
      onPointerCancel={() => finishDrag(false)}
      onLostPointerCapture={() => finishDrag(false)}
      onClick={(e) => e.stopPropagation()}
      onDoubleClick={(e) => e.stopPropagation()}
    />
  );
};

ColumnResize.propTypes = {
  header: PropTypes.shape({
    columnName: PropTypes.string.isRequired,
    minWidth: PropTypes.number,
    isNameColumn: PropTypes.bool,
  }).isRequired,
  columnIndex: PropTypes.number.isRequired,
  headers: PropTypes.array.isRequired,
  gridRef: PropTypes.shape({ current: PropTypes.any }).isRequired,
  onResizeEnd: PropTypes.func.isRequired,
};
