class InteractionHandler {
  constructor(callbacks) {
    this.state = {
      hoveredNode: null,
      selectedNode: null,
      hoveredLink: null,
      selectedLink: null,
      isDragging: false,
      isNavigating: false
    };
    this.callbacks = {};
    if (callbacks) {
      this.callbacks = callbacks;
    }
    this.setupKeyboardHandlers();
  }
  registerCallbacks(callbacks) {
    this.callbacks = { ...this.callbacks, ...callbacks };
  }
  handleNodeHover(node, previousNode) {
    if (this.state.hoveredNode === node) return;
    this.state.hoveredNode = node;
    if (this.callbacks.onNodeHover) {
      this.callbacks.onNodeHover(node, previousNode);
    }
    this.updateCursor(node ? "pointer" : "default");
    this.updateSelectionUI(node);
  }
  handleNodeClick(node, event) {
    if (this.clickTimeout) {
      clearTimeout(this.clickTimeout);
      this.clickTimeout = void 0;
      this.handleNodeDoubleClick(node, event);
      return;
    }
    this.clickTimeout = setTimeout(() => {
      this.clickTimeout = void 0;
      this.performNodeClick(node, event);
    }, 300);
  }
  performNodeClick(node, event) {
    this.state.selectedNode = node;
    if (this.callbacks.onNodeClick) {
      this.callbacks.onNodeClick(node, event);
    }
    this.updateSelectionUI(node, true);
  }
  handleNodeDoubleClick(node, event) {
    if (this.callbacks.onNodeDoubleClick) {
      this.callbacks.onNodeDoubleClick(node, event);
    }
    this.focusOnNode(node);
  }
  handleLinkHover(link, previousLink) {
    if (this.state.hoveredLink === link) return;
    this.state.hoveredLink = link;
    if (this.callbacks.onLinkHover) {
      this.callbacks.onLinkHover(link, previousLink);
    }
  }
  handleLinkClick(link, event) {
    this.state.selectedLink = link;
    if (this.callbacks.onLinkClick) {
      this.callbacks.onLinkClick(link, event);
    }
  }
  handleBackgroundClick(event) {
    this.state.selectedNode = null;
    this.state.selectedLink = null;
    if (this.callbacks.onBackgroundClick) {
      this.callbacks.onBackgroundClick(event);
    }
    this.updateSelectionUI(null);
  }
  handleCameraMove(position) {
    this.state.isNavigating = true;
    if (this.callbacks.onCameraMove) {
      this.callbacks.onCameraMove(position);
    }
    setTimeout(() => {
      this.state.isNavigating = false;
    }, 100);
  }
  handleDragStart() {
    this.state.isDragging = true;
  }
  handleDragEnd() {
    this.state.isDragging = false;
  }
  setupKeyboardHandlers() {
    this.keydownHandler = (event) => {
      switch (event.key) {
        case "Escape":
          this.clearSelections();
          break;
        case "f":
        case "F":
          if (this.state.selectedNode) {
            this.focusOnNode(this.state.selectedNode);
          }
          break;
        case " ":
          event.preventDefault();
          this.togglePause();
          break;
      }
    };
    document.addEventListener("keydown", this.keydownHandler);
  }
  destroy() {
    if (this.keydownHandler) {
      document.removeEventListener("keydown", this.keydownHandler);
    }
    if (this.clickTimeout) {
      clearTimeout(this.clickTimeout);
    }
  }
  getState() {
    return { ...this.state };
  }
  clearSelections() {
    this.state.selectedNode = null;
    this.state.selectedLink = null;
    this.state.hoveredNode = null;
    this.state.hoveredLink = null;
    this.updateSelectionUI(null);
  }
  updateCursor(cursor) {
    const container = document.querySelector("#graph-container");
    if (container) {
      container.style.cursor = cursor;
    }
  }
  updateSelectionUI(node, isSelected = false) {
    const infoElement = document.getElementById("selection-info");
    if (!infoElement) return;
    if (node) {
      const nodeInfo = `
        <strong>${node.name || node.id}</strong><br/>
        Type: ${node.type}<br/>
        ${node.messageCount ? `Messages: ${node.messageCount}` : ""}
        ${node.activityLevel ? `Activity: ${Math.round(node.activityLevel * 100)}%` : ""}
      `;
      infoElement.innerHTML = nodeInfo;
    } else {
      infoElement.innerHTML = "Click on a node to explore";
    }
  }
  focusOnNode(node) {
    console.log("Focusing on node:", node.name || node.id);
    if (this.callbacks.onCameraMove) {
      this.callbacks.onCameraMove({
        target: node,
        action: "focus"
      });
    }
  }
  togglePause() {
    console.log("Toggle simulation pause/play");
  }
}
export {
  InteractionHandler
};
//# sourceMappingURL=interaction-handler.js.map
