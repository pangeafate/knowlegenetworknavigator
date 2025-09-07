/**
 * Tests for DataController - Neo4j Data Integration
 * 
 * Following GL-TDD principles: Tests written before implementation
 * Target: Neo4j MCP integration for graph data fetching
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { DataController } from '../src/presentation/web/static/js/data-controller';

// Mock fetch API
const mockFetch = vi.fn();
global.fetch = mockFetch;

describe('DataController Initialization', () => {
  let controller: DataController;

  beforeEach(() => {
    controller = new DataController();
    mockFetch.mockClear();
  });

  it('should create instance with default configuration', () => {
    expect(controller).toBeDefined();
    expect(controller.baseUrl).toBe('/api/graph');
  });

  it('should allow custom base URL configuration', () => {
    const customController = new DataController('/custom/api');
    expect(customController.baseUrl).toBe('/custom/api');
  });
});

describe('Graph Data Fetching', () => {
  let controller: DataController;
  
  const mockGraphData = {
    nodes: [
      { id: 'person1', name: 'Alice', type: 'person', messageCount: 45 },
      { id: 'person2', name: 'Bob', type: 'person', messageCount: 32 },
      { id: 'topic1', name: 'AI/ML', type: 'topic', activityLevel: 0.8 }
    ],
    links: [
      { source: 'person1', target: 'topic1', strength: 0.7 },
      { source: 'person2', target: 'topic1', strength: 0.5 }
    ]
  };

  beforeEach(() => {
    controller = new DataController();
    mockFetch.mockClear();
  });

  it('should fetch complete graph data successfully', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => mockGraphData
    });

    const result = await controller.fetchGraphData();
    
    expect(mockFetch).toHaveBeenCalledWith('/api/graph/data');
    expect(result).toEqual(mockGraphData);
    expect(result.nodes).toHaveLength(3);
    expect(result.links).toHaveLength(2);
  });

  it('should handle API errors gracefully', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 500,
      statusText: 'Internal Server Error'
    });

    await expect(controller.fetchGraphData()).rejects.toThrow('Failed to fetch graph data: 500 Internal Server Error');
  });

  it('should handle network errors', async () => {
    mockFetch.mockRejectedValueOnce(new Error('Network error'));

    await expect(controller.fetchGraphData()).rejects.toThrow('Network error');
  });

  it('should validate returned graph data structure', async () => {
    const invalidData = { invalid: 'structure' };
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => invalidData
    });

    await expect(controller.fetchGraphData()).rejects.toThrow('Invalid graph data structure received');
  });
});

describe('Filtered Data Fetching', () => {
  let controller: DataController;

  beforeEach(() => {
    controller = new DataController();
    mockFetch.mockClear();
  });

  it('should fetch filtered data by person type', async () => {
    const personData = {
      nodes: [{ id: 'person1', name: 'Alice', type: 'person', messageCount: 45 }],
      links: []
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => personData
    });

    const result = await controller.fetchGraphData({ nodeType: 'person' });
    
    expect(mockFetch).toHaveBeenCalledWith('/api/graph/data?nodeType=person');
    expect(result.nodes).toHaveLength(1);
    expect(result.nodes[0].type).toBe('person');
  });

  it('should fetch data with message count limit', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ nodes: [], links: [] })
    });

    await controller.fetchGraphData({ limit: 100 });
    
    expect(mockFetch).toHaveBeenCalledWith('/api/graph/data?limit=100');
  });

  it('should combine multiple filter parameters', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ nodes: [], links: [] })
    });

    await controller.fetchGraphData({ 
      nodeType: 'topic', 
      limit: 50,
      minMessageCount: 10
    });
    
    expect(mockFetch).toHaveBeenCalledWith('/api/graph/data?nodeType=topic&limit=50&minMessageCount=10');
  });
});

describe('Search Functionality', () => {
  let controller: DataController;

  beforeEach(() => {
    controller = new DataController();
    mockFetch.mockClear();
  });

  it('should perform text search query', async () => {
    const searchResults = {
      nodes: [{ id: 'person1', name: 'Alice', type: 'person', messageCount: 45 }],
      links: [],
      query: 'Alice',
      total: 1
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => searchResults
    });

    const result = await controller.searchNodes('Alice');
    
    expect(mockFetch).toHaveBeenCalledWith('/api/graph/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: 'Alice', type: 'text' })
    });
    expect(result.nodes).toHaveLength(1);
    expect(result.query).toBe('Alice');
  });

  it('should perform semantic search query', async () => {
    const semanticResults = {
      nodes: [
        { id: 'topic1', name: 'Machine Learning', type: 'topic', activityLevel: 0.9 },
        { id: 'topic2', name: 'AI Research', type: 'topic', activityLevel: 0.8 }
      ],
      links: [],
      query: 'artificial intelligence',
      type: 'semantic',
      total: 2
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => semanticResults
    });

    const result = await controller.searchNodes('artificial intelligence', { type: 'semantic' });
    
    expect(mockFetch).toHaveBeenCalledWith('/api/graph/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: 'artificial intelligence', type: 'semantic' })
    });
    expect(result.nodes).toHaveLength(2);
    expect(result.type).toBe('semantic');
  });

  it('should handle empty search results', async () => {
    const emptyResults = {
      nodes: [],
      links: [],
      query: 'nonexistent',
      total: 0
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => emptyResults
    });

    const result = await controller.searchNodes('nonexistent');
    
    expect(result.nodes).toHaveLength(0);
    expect(result.total).toBe(0);
  });
});

describe('Statistics and Metadata', () => {
  let controller: DataController;

  beforeEach(() => {
    controller = new DataController();
    mockFetch.mockClear();
  });

  it('should fetch graph statistics', async () => {
    const stats = {
      totalNodes: 174,
      totalLinks: 523,
      personNodes: 174,
      topicNodes: 0,
      avgConnections: 3.0,
      maxConnections: 45,
      totalMessages: 1478
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => stats
    });

    const result = await controller.fetchStatistics();
    
    expect(mockFetch).toHaveBeenCalledWith('/api/graph/stats');
    expect(result.totalNodes).toBe(174);
    expect(result.totalMessages).toBe(1478);
  });

  it('should fetch node details by ID', async () => {
    const nodeDetails = {
      id: 'person1',
      name: 'Alice',
      type: 'person',
      messageCount: 45,
      connections: ['person2', 'topic1'],
      recentMessages: [
        { content: 'Hello world', timestamp: '2025-01-01T12:00:00Z' }
      ]
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => nodeDetails
    });

    const result = await controller.fetchNodeDetails('person1');
    
    expect(mockFetch).toHaveBeenCalledWith('/api/graph/nodes/person1');
    expect(result.id).toBe('person1');
    expect(result.messageCount).toBe(45);
    expect(result.connections).toHaveLength(2);
  });

  it('should handle node not found error', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 404,
      statusText: 'Not Found'
    });

    await expect(controller.fetchNodeDetails('nonexistent')).rejects.toThrow('Node not found: 404 Not Found');
  });
});

describe('Caching and Performance', () => {
  let controller: DataController;

  beforeEach(() => {
    controller = new DataController();
    mockFetch.mockClear();
  });

  it('should cache graph data responses', async () => {
    const mockData = { nodes: [], links: [] };
    mockFetch.mockResolvedValue({
      ok: true,
      json: async () => mockData
    });

    // First call
    await controller.fetchGraphData();
    expect(mockFetch).toHaveBeenCalledTimes(1);

    // Second call with same parameters should use cache
    await controller.fetchGraphData();
    expect(mockFetch).toHaveBeenCalledTimes(1); // Still 1, used cache
  });

  it('should invalidate cache when parameters change', async () => {
    const mockData = { nodes: [], links: [] };
    mockFetch.mockResolvedValue({
      ok: true,
      json: async () => mockData
    });

    // First call
    await controller.fetchGraphData();
    expect(mockFetch).toHaveBeenCalledTimes(1);

    // Second call with different parameters should make new request
    await controller.fetchGraphData({ limit: 50 });
    expect(mockFetch).toHaveBeenCalledTimes(2);
  });

  it('should respect cache TTL', async () => {
    const shortTTLController = new DataController('/api/graph', { cacheTTL: 100 }); // 100ms
    const mockData = { nodes: [], links: [] };
    
    mockFetch.mockResolvedValue({
      ok: true,
      json: async () => mockData
    });

    // First call
    await shortTTLController.fetchGraphData();
    expect(mockFetch).toHaveBeenCalledTimes(1);

    // Wait for cache to expire
    await new Promise(resolve => setTimeout(resolve, 150));

    // Second call should make new request after TTL expired
    await shortTTLController.fetchGraphData();
    expect(mockFetch).toHaveBeenCalledTimes(2);
  });
});