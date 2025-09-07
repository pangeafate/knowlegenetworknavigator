/**
 * GraphManager - Official 3D Force Graph Implementation
 * 
 * Uses the official 3d-force-graph library following GitHub documentation patterns.
 * Replaces custom THREE.js implementation with proper ForceGraph3D usage.
 */
class GraphManager {
  constructor(containerSelector) {
    this.graph = null;
    this.container = null;
    this.currentData = { nodes: [], links: [] };
    this.fpsHistory = [];
    this.lastFrameTime = 0;
    this.containerSelector = containerSelector;
    
    // Track initialization state
    this.isInitialized = false;
  }

  async initialize() {
    if (!this.isWebGLSupported()) {
      throw new Error("WebGL not supported by this browser");
    }
    
    this.container = document.querySelector(this.containerSelector);
    if (!this.container) {
      throw new Error(`Container not found: ${this.containerSelector}`);
    }

    // Clear container
    this.container.innerHTML = '';
    this.container.style.width = '100%';
    this.container.style.height = '100vh';
    this.container.style.position = 'relative';

    console.log("Creating 3D Force Graph using official ForceGraph3D...");

    // Check if ForceGraph3D is available
    if (typeof ForceGraph3D === 'undefined') {
      console.error('ForceGraph3D is not loaded. Make sure the library is included.');
      throw new Error('ForceGraph3D library not found');
    }

    // Create ForceGraph3D instance - OFFICIAL PATTERN
    this.graph = new ForceGraph3D(this.container);
    
    // Configure the graph following official documentation
    this.configureGraph();
    
    // Start performance monitoring
    this.startFPSMonitoring();
    
    this.isInitialized = true;
    console.log('✅ ForceGraph3D initialized successfully');
  }

  configureGraph() {
    if (!this.graph) return;
    
    const containerRect = this.container.getBoundingClientRect();
    
    // Official ForceGraph3D configuration
    this.graph
      // Basic setup
      .width(containerRect.width || 800)
      .height(containerRect.height || 600)
      .backgroundColor('#0a0a0a')
      
      // Node configuration
      .nodeLabel('name')
      .nodeColor(node => this.getNodeColor(node))
      .nodeVal(node => this.getNodeSize(node))
      .nodeOpacity(0.9)
      .nodeResolution(16)
      
      // Link configuration  
      .linkColor('#ffffff')
      .linkOpacity(0.6)
      .linkWidth(2)
      .linkDirectionalParticles(1)
      .linkDirectionalParticleSpeed(0.006)
      .linkDirectionalParticleWidth(2)
      .linkDirectionalParticleColor('#64b5f6')
      
      // Interaction handlers
      .onNodeHover(node => this.handleNodeHover(node))
      .onNodeClick(node => this.handleNodeClick(node))
      .onLinkHover(link => this.handleLinkHover(link))
      
      // Controls
      .enableNodeDrag(true)
      .enableNavigationControls(true)
      .enablePointerInteraction(true)
      
      // Performance settings
      .warmupTicks(100)
      .cooldownTicks(300);
      
    console.log('✅ ForceGraph3D configured with official patterns');
  }

  loadGraphData(data) {
    if (!this.validateGraphDataStructure(data)) {
      throw new Error("Invalid graph data structure");
    }
    
    // Validate individual nodes and links
    data.nodes.forEach((node) => this.validateNodeData(node));
    data.links.forEach((link) => this.validateLinkData(link));
    
    // Store current data
    this.currentData = data;

    if (!this.graph) {
      throw new Error('ForceGraph3D not initialized');
    }

    // Load data using official ForceGraph3D method
    this.graph.graphData(data);
    
    console.log(`✅ Data loaded: ${data.nodes.length} nodes, ${data.links.length} links`);
    
    // Auto-fit camera to show all nodes
    setTimeout(() => {
      if (this.graph && this.graph.zoomToFit) {
        this.graph.zoomToFit(400);
      }
    }, 1000);

    return true;
  }

  // Expose official ForceGraph3D properties for testing
  get scene() {
    return this.graph?.scene() || null;
  }
  
  get renderer() {
    return this.graph?.renderer() || null;
  }
  
  get camera() {
    return this.graph?.camera() || null;
  }
  
  get controls() {
    return this.graph?.controls() || null;
  }

  getNodeCount() {
    return this.currentData.nodes.length;
  }

  getLinkCount() {
    return this.currentData.links.length;
  }

  getCurrentFPS() {
    return this.fpsHistory.length > 0 ? 
      this.fpsHistory[this.fpsHistory.length - 1] : 0;
  }

  getNodeColor(node) {
    const colors = {
      person: "#4A90E2", // Blue for people
      topic: "#FF6B6B",  // Red for topics
      message: "#50C878" // Green for messages
    };
    return colors[node.type] || "#64b5f6";
  }

  getNodeSize(node) {
    // Calculate size based on message count or activity
    const baseSize = 1;
    const messageCount = node.messageCount || node.message_count || 1;
    return baseSize + Math.log(messageCount + 1) * 2;
  }

  validateNodeData(node) {
    if (!node.id || !node.name) {
      throw new Error("Node missing required fields: id, name");
    }
  }

  validateLinkData(link) {
    if (!link.source || !link.target) {
      throw new Error("Link missing required fields: source, target");
    }
  }

  validateGraphDataStructure(data) {
    return data && Array.isArray(data.nodes) && Array.isArray(data.links);
  }

  isWebGLSupported() {
    return !!window.WebGLRenderingContext;
  }

  handleNodeHover(node) {
    if (node) {
      this.container.style.cursor = "pointer";
      
      // Update selection info with different formats for different node types
      const selectionInfo = document.getElementById('selection-info');
      if (selectionInfo && node) {
        if (node.type === 'message') {
          // Show message content and author
          selectionInfo.innerHTML = `
            <strong>Message</strong><br/>
            <small>Author: ${node.author || 'Unknown'}</small><br/>
            <small>Content: "${node.content || node.name}"</small><br/>
            <small>Time: ${node.timestamp ? new Date(node.timestamp).toLocaleDateString() : 'Unknown'}</small>
          `;
        } else {
          // Show person details
          const messageCount = node.messageCount || node.message_count || 0;
          selectionInfo.innerHTML = `
            <strong>${node.name}</strong><br/>
            <small>Type: ${node.type}</small><br/>
            <small>Messages: ${messageCount}</small><br/>
            <small>First seen: ${node.first_seen ? new Date(node.first_seen).toLocaleDateString() : 'Unknown'}</small>
          `;
        }
      }
    } else {
      this.container.style.cursor = "default";
      
      // Reset selection info
      const selectionInfo = document.getElementById('selection-info');
      if (selectionInfo) {
        selectionInfo.innerHTML = 'Click on a node to explore';
      }
    }
  }

  handleNodeClick(node) {
    if (!node) return;
    
    console.log("Node clicked:", node);
    
    // Focus camera on clicked node
    if (this.graph && this.graph.cameraPosition) {
      const distance = 100;
      const distRatio = 1 + distance / Math.hypot(node.x || 0, node.y || 0, node.z || 0);
      
      this.graph.cameraPosition(
        { 
          x: (node.x || 0) * distRatio, 
          y: (node.y || 0) * distRatio, 
          z: (node.z || 0) * distRatio 
        },
        node, // Look at node
        3000  // Duration in ms
      );
    }
    
    // Update UI with node details
    this.handleNodeHover(node);
  }

  handleLinkHover(link) {
    // Optional: Handle link hover events
    if (link) {
      console.log("Link hovered:", link);
    }
  }

  startFPSMonitoring() {
    const measureFPS = () => {
      const now = performance.now();
      if (this.lastFrameTime > 0) {
        const fps = 1000 / (now - this.lastFrameTime);
        this.fpsHistory.push(Math.round(fps));
        if (this.fpsHistory.length > 60) {
          this.fpsHistory.shift();
        }
      }
      this.lastFrameTime = now;
      requestAnimationFrame(measureFPS);
    };
    measureFPS();
  }

  // Utility methods for external access
  pauseAnimation() {
    if (this.graph && this.graph.pauseAnimation) {
      this.graph.pauseAnimation();
    }
  }

  resumeAnimation() {
    if (this.graph && this.graph.resumeAnimation) {
      this.graph.resumeAnimation();
    }
  }

  refresh() {
    if (this.graph && this.graph.refresh) {
      this.graph.refresh();
    }
  }
}

export { GraphManager };