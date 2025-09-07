/**
 * Tests for GraphManager - 3D Force Graph wrapper
 * 
 * Following GL-TDD principles: Tests written before implementation
 * Target: Basic 3D graph initialization and WebGL rendering
 */

import { describe, it, expect, vi, beforeEach, afterEach, Mock } from 'vitest';
import { GraphManager } from '../src/presentation/web/static/js/graph-manager';

// Mock 3d-force-graph library
const mockForceGraph = {
  graphData: vi.fn().mockReturnThis(),
  width: vi.fn().mockReturnThis(),
  height: vi.fn().mockReturnThis(),
  enableNodeDrag: vi.fn().mockReturnThis(),
  nodeColor: vi.fn().mockReturnThis(),
  nodeVal: vi.fn().mockReturnThis(),
  controlType: vi.fn().mockReturnThis(),
  enableZoom: vi.fn().mockReturnThis(),
  enablePan: vi.fn().mockReturnThis(),
  onNodeHover: vi.fn().mockReturnThis(),
  onNodeClick: vi.fn().mockReturnThis()
};

vi.mock('3d-force-graph', () => ({
  default: vi.fn(() => mockForceGraph)
}));

describe('GraphManager Initialization', () => {
  let container: HTMLElement;

  beforeEach(() => {
    // Create a mock DOM container
    container = document.createElement('div');
    container.id = 'graph-container';
    document.body.appendChild(container);

    // Reset all mocks
    vi.clearAllMocks();
  });

  afterEach(() => {
    if (container.parentNode) {
      container.parentNode.removeChild(container);
    }
  });

  it('should create instance with container selector', () => {
    const manager = new GraphManager('#graph-container');
    
    expect(manager).toBeDefined();
    expect(manager.containerSelector).toBe('#graph-container');
  });

  it('should initialize 3d-force-graph instance', () => {
    const manager = new GraphManager('#graph-container');
    manager.initialize();
    
    expect(manager.graph).toBeDefined();
    expect(mockForceGraph.width).toHaveBeenCalled();
    expect(mockForceGraph.height).toHaveBeenCalled();
  });

  it('should set basic 3D configuration', () => {
    const manager = new GraphManager('#graph-container');
    manager.initialize();
    
    expect(mockForceGraph.enableNodeDrag).toHaveBeenCalledWith(true);
    expect(mockForceGraph.controlType).toHaveBeenCalledWith('orbit');
    expect(mockForceGraph.enableZoom).toHaveBeenCalledWith(true);
    expect(mockForceGraph.enablePan).toHaveBeenCalledWith(true);
  });

  it('should throw error when container does not exist', () => {
    const manager = new GraphManager('#nonexistent-container');
    
    expect(() => manager.initialize()).toThrow('Container not found');
  });
});

describe('Graph Data Management', () => {
  let manager: GraphManager;

  beforeEach(() => {
    const container = document.createElement('div');
    container.id = 'test-container';
    document.body.appendChild(container);

    manager = new GraphManager('#test-container');
    manager.initialize();
    vi.clearAllMocks();
  });

  it('should load empty data successfully', () => {
    const emptyData = { nodes: [], links: [] };
    const result = manager.loadGraphData(emptyData);
    
    expect(result).toBe(true);
    expect(manager.getNodeCount()).toBe(0);
    expect(manager.getLinkCount()).toBe(0);
  });

  it('should validate graph data structure', () => {
    const invalidData = { invalid: 'structure' };
    
    expect(() => manager.loadGraphData(invalidData)).toThrow('Invalid graph data structure');
  });

  it('should load sample node data correctly', () => {
    const sampleData = {
      nodes: [
        { id: 'person1', name: 'Alice', type: 'person', messageCount: 45 },
        { id: 'topic1', name: 'AI/ML', type: 'topic', activityLevel: 0.8 }
      ],
      links: [
        { source: 'person1', target: 'topic1', strength: 0.7 }
      ]
    };
    
    manager.loadGraphData(sampleData);
    
    expect(manager.getNodeCount()).toBe(2);
    expect(manager.getLinkCount()).toBe(1);
    expect(mockForceGraph.graphData).toHaveBeenCalledWith(sampleData);
  });
});

describe('Graph Visualization', () => {
  let manager: GraphManager;

  beforeEach(() => {
    const container = document.createElement('div');
    container.id = 'viz-container';
    document.body.appendChild(container);

    manager = new GraphManager('#viz-container');
    manager.initialize();
    vi.clearAllMocks();
  });

  it('should apply node styling configuration', () => {
    expect(mockForceGraph.nodeColor).toHaveBeenCalledWith(expect.any(Function));
    expect(mockForceGraph.nodeVal).toHaveBeenCalledWith(expect.any(Function));
  });

  it('should configure camera controls', () => {
    expect(mockForceGraph.controlType).toHaveBeenCalledWith('orbit');
    expect(mockForceGraph.enableZoom).toHaveBeenCalledWith(true);
    expect(mockForceGraph.enablePan).toHaveBeenCalledWith(true);
  });

  it('should enable node interactions', () => {
    expect(mockForceGraph.onNodeHover).toHaveBeenCalledWith(expect.any(Function));
    expect(mockForceGraph.onNodeClick).toHaveBeenCalledWith(expect.any(Function));
  });

  it('should return appropriate node color for person type', () => {
    const personNode = { id: 'p1', type: 'person', messageCount: 20 };
    const color = manager.getNodeColor(personNode);
    
    expect(color).toMatch(/^#[0-9A-F]{6}$/i); // Valid hex color
  });

  it('should return appropriate node size based on activity', () => {
    const activeNode = { id: 'n1', type: 'person', messageCount: 100 };
    const inactiveNode = { id: 'n2', type: 'person', messageCount: 5 };
    
    const activeSize = manager.getNodeSize(activeNode);
    const inactiveSize = manager.getNodeSize(inactiveNode);
    
    expect(activeSize).toBeGreaterThan(inactiveSize);
    expect(activeSize).toBeGreaterThan(0);
    expect(inactiveSize).toBeGreaterThan(0);
  });
});

describe('Performance Requirements', () => {
  let manager: GraphManager;

  beforeEach(() => {
    const container = document.createElement('div');
    container.id = 'perf-container';
    document.body.appendChild(container);

    manager = new GraphManager('#perf-container');
    manager.initialize();
  });

  it('should provide FPS monitoring capabilities', () => {
    expect(manager.getCurrentFPS).toBeDefined();
    expect(manager.getAverageFPS).toBeDefined();
    
    expect(typeof manager.getCurrentFPS()).toBe('number');
    expect(typeof manager.getAverageFPS()).toBe('number');
  });

  it('should handle large datasets gracefully', () => {
    const largeData = {
      nodes: Array.from({ length: 200 }, (_, i) => ({ 
        id: `node_${i}`, 
        type: 'person',
        name: `Person ${i}`
      })),
      links: Array.from({ length: 199 }, (_, i) => ({ 
        source: `node_${i}`, 
        target: `node_${i + 1}` 
      }))
    };
    
    const result = manager.loadGraphData(largeData);
    
    expect(result).toBe(true);
    expect(manager.getNodeCount()).toBe(200);
    expect(manager.getLinkCount()).toBe(199);
  });
});

describe('Error Handling', () => {
  it('should handle WebGL not supported scenario', () => {
    // Mock WebGL not being available
    const originalWebGL = (window as any).WebGLRenderingContext;
    delete (window as any).WebGLRenderingContext;
    
    const container = document.createElement('div');
    container.id = 'webgl-test-container';
    document.body.appendChild(container);
    
    const manager = new GraphManager('#webgl-test-container');
    
    expect(() => manager.initialize()).toThrow('WebGL not supported');
    
    // Restore WebGL mock
    (window as any).WebGLRenderingContext = originalWebGL;
  });

  it('should handle malformed graph data', () => {
    const container = document.createElement('div');
    container.id = 'error-container';
    document.body.appendChild(container);
    
    const manager = new GraphManager('#error-container');
    manager.initialize();
    
    const malformedData = {
      nodes: [{ id: 'missing-required-fields' }], // Missing type, name etc
      links: [{ source: 'nonexistent', target: 'also-nonexistent' }]
    };
    
    expect(() => manager.loadGraphData(malformedData)).toThrow();
  });
});

describe('Graph Data Interfaces', () => {
  it('should validate node data structure', () => {
    const validPersonNode = {
      id: 'p1',
      name: 'Alice',
      type: 'person',
      messageCount: 45
    };
    
    const validTopicNode = {
      id: 't1', 
      name: 'Machine Learning',
      type: 'topic',
      activityLevel: 0.8
    };
    
    const container = document.createElement('div');
    container.id = 'interface-container';
    document.body.appendChild(container);
    
    const manager = new GraphManager('#interface-container');
    manager.initialize();
    
    expect(() => manager.validateNodeData(validPersonNode)).not.toThrow();
    expect(() => manager.validateNodeData(validTopicNode)).not.toThrow();
  });

  it('should validate link data structure', () => {
    const validLink = {
      source: 'person1',
      target: 'topic1',
      strength: 0.7,
      type: 'expertise'
    };
    
    const container = document.createElement('div');
    container.id = 'link-container';
    document.body.appendChild(container);
    
    const manager = new GraphManager('#link-container');
    manager.initialize();
    
    expect(() => manager.validateLinkData(validLink)).not.toThrow();
  });
});