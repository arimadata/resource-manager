import { useEffect, useMemo, useRef, useState } from "react";
import Item from "./Item";
import PropTypes from "prop-types";
import { useNavigation } from "../../contexts/NavigationContext";
import { usePagination } from "../../contexts/PaginationContext";
import ContextMenu from "../../components/ContextMenu/ContextMenu";
import { useDetectOutsideClick } from "../../hooks/useDetectOutsideClick";
import { useSingleItem } from "../../contexts/SingleItemContext";
import ItemsHeader from "./ItemsHeader";
import { useSelection } from "../../contexts/SelectionContext";
import Loader from "../../components/Loader/Loader";
import Pagination from "../../components/Pagination/Pagination";
import { getColumnTracks } from "../../utils/getColumnTracks";
import "./ItemList.scss";

const ItemList = ({
  eventBroker,
  headers,
  isLoading,
  primaryColor,
  openButtonLabel,
  allowColumnResize,
  onColumnResize,
}) => {
  const { currentPathItems } = useNavigation();
  const { currentPage, pageSize, allowPagination, handlePageChange } =
    usePagination();
  const { selectedItemIndexes } = useSelection();
  const itemsViewRef = useRef(null);

  const {
    emptySelectCtxItems,
    selectCtxItems,
    handleContextMenu,
    visible,
    setVisible,
    setRightClickedItem,
    clickPosition,
    isSelectionCtx,
  } = useSingleItem();

  const contextMenuRef = useDetectOutsideClick(() => setVisible(false));
  const [resizedColumns, setResizedColumns] = useState({});

  const displayHeaders = useMemo(
    () =>
      headers.map((header) => {
        const column = resizedColumns[header.columnName];
        const resizedHeaders =
          column && column.baseWidth === header.width
            ? { ...header, width: column.width }
            : header;
        return resizedHeaders;
      }),
    [headers, resizedColumns],
  );

  const handleResizeEnd = (resizedHeaders) => {
    setResizedColumns((prev) => {
      const nextColumns = { ...prev };
      resizedHeaders.forEach(({ columnName, width }) => {
        const baseHeader = headers.find(
          (header) => header.columnName === columnName,
        );
        nextColumns[columnName] = { width, baseWidth: baseHeader?.width };
      });
      return nextColumns;
    });
    resizedHeaders.forEach((resizedHeader) => onColumnResize?.(resizedHeader));
  };

  const handleResizeReset = (columnName) => {
    const baseHeader = headers.find(
      (header) => header.columnName === columnName,
    );
    const column = resizedColumns[columnName];
    if (!baseHeader || !column || column.baseWidth !== baseHeader.width) return;

    setResizedColumns((prev) => {
      const nextColumns = { ...prev };
      delete nextColumns[columnName];
      return nextColumns;
    });
    onColumnResize?.(baseHeader);
  };

  const gridTemplateColumns = getColumnTracks(displayHeaders, {
    allowColumnResize,
  });

  const totalItems = currentPathItems.length;
  const isTotalItemsAvailable = totalItems > 0;

  const maxPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const totalPages = pageSize > 0 ? maxPages : 1;

  const isPaginationAvailable =
    !isLoading && isTotalItemsAvailable && allowPagination && totalPages > 1;

  const paginatedItems = useMemo(() => {
    if (!currentPathItems || currentPathItems.length === 0) {
      return [];
    }

    if (!allowPagination) {
      return currentPathItems;
    }

    const startIndex = (currentPage - 1) * pageSize;
    const endIndex = startIndex + pageSize;
    const slicedItems = currentPathItems.slice(startIndex, endIndex);
    return slicedItems;
  }, [currentPathItems, currentPage, pageSize, allowPagination]);

  useEffect(() => {
    if (!allowPagination || !isTotalItemsAvailable) {
      return;
    }

    if (currentPage > totalPages) {
      handlePageChange(totalPages);
    }
  }, [
    allowPagination,
    isTotalItemsAvailable,
    currentPage,
    totalPages,
    handlePageChange,
  ]);

  return (
    <div
      ref={itemsViewRef}
      className={`items list`}
      style={{ gridTemplateColumns }}
      onContextMenu={handleContextMenu}
      onClick={() => eventBroker.publish("unselectAll")}
    >
      <ItemsHeader
        eventBroker={eventBroker}
        headers={displayHeaders}
        gridRef={itemsViewRef}
        allowColumnResize={allowColumnResize}
        onResizeEnd={handleResizeEnd}
        onResizeReset={handleResizeReset}
      />
      {isLoading ? (
        <div className="items-loading-container">
          <Loader
            loading={true}
            text="Loading resources..."
            className="items-loader"
          />
        </div>
      ) : isTotalItemsAvailable ? (
        <>
          {paginatedItems.map((item, index) => {
            const paginatedIndex = index + (currentPage - 1) * pageSize;
            const itemIndex = allowPagination ? paginatedIndex : index;

            return (
              <Item
                key={item.pk}
                index={itemIndex}
                item={item}
                eventBroker={eventBroker}
                itemsViewRef={itemsViewRef}
                selectedItemIndexes={selectedItemIndexes}
                handleContextMenu={handleContextMenu}
                setVisible={setVisible}
                setRightClickedItem={setRightClickedItem}
                headers={headers}
                primaryColor={primaryColor}
                openButtonLabel={openButtonLabel}
              />
            );
          })}
        </>
      ) : (
        <div className="empty-folder">No items found.</div>
      )}
      {isPaginationAvailable && (
        <div className="items-pagination-container">
          <Pagination
            totalPages={totalPages}
            page={currentPage}
            onChange={handlePageChange}
          />
        </div>
      )}
      <ContextMenu
        contextMenuRef={contextMenuRef.ref}
        menuItems={isSelectionCtx ? selectCtxItems : emptySelectCtxItems}
        visible={visible}
        setVisible={setVisible}
        clickPosition={clickPosition}
      />
    </div>
  );
};

ItemList.displayName = "FileList";
ItemList.propTypes = {
  eventBroker: PropTypes.shape({
    publish: PropTypes.func,
    canTransition: PropTypes.func,
    isInlineEditing: PropTypes.func,
    isLocked: PropTypes.func,
    isModalEvent: PropTypes.func,
    state: PropTypes.string,
    event: PropTypes.string,
    data: PropTypes.object,
    eventCounter: PropTypes.number,
  }).isRequired,
  headers: PropTypes.arrayOf(
    PropTypes.shape({
      columnName: PropTypes.string.isRequired,
      getValue: PropTypes.func.isRequired,
      sortAccessor: PropTypes.func,
      isNameColumn: PropTypes.bool,
      width: PropTypes.oneOfType([PropTypes.number, PropTypes.string]),
      minWidth: PropTypes.oneOfType([PropTypes.number, PropTypes.string]),
    }),
  ).isRequired,
  isLoading: PropTypes.bool,
  primaryColor: PropTypes.string,
  openButtonLabel: PropTypes.string,
  allowColumnResize: PropTypes.bool,
  onColumnResize: PropTypes.func,
};

export default ItemList;
