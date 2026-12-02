import Button from "../../../components/Button/Button";
import { useSelection } from "../../../contexts/SelectionContext";
import "./Delete.action.scss";
import PropTypes from "prop-types";

const DeleteAction = ({ eventBroker, renderDeleteModalContent }) => {
  const { selectedItems } = useSelection();

  const getDeleteMessage = () => {
    if (typeof renderDeleteModalContent === "function") {
      return renderDeleteModalContent(selectedItems);
    }
    if (renderDeleteModalContent != null) {
      return renderDeleteModalContent;
    }
    if (selectedItems.length === 1) {
      return `Are you sure you want to delete "${selectedItems[0].name}"?`;
    } else if (selectedItems.length > 1) {
      return `Are you sure you want to delete these ${selectedItems.length} items?`;
    }
  };

  return (
    <div className="delete-confirmation-content">
      <div className="delete-modal-message">
        {renderDeleteModalContent != null ? (
          getDeleteMessage()
        ) : (
          <p>{getDeleteMessage()}</p>
        )}
      </div>
      <div className="delete-modal-actions">
        <Button type="secondary" onClick={() => eventBroker.publish("release")}>
          Cancel
        </Button>
        <Button
          type="error"
          onClick={() => eventBroker.publish("deleteItemsDone")}
        >
          Delete
        </Button>
      </div>
    </div>
  );
};

DeleteAction.propTypes = {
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
  renderDeleteModalContent: PropTypes.oneOfType([PropTypes.node, PropTypes.func]),
};

export default DeleteAction;
