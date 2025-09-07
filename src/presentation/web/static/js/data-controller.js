class DataController {
  constructor(baseUrl = "http://localhost:5002/api/graph", options = {}) {
    this.cache = /* @__PURE__ */ new Map();
    this.baseUrl = baseUrl;
    this.defaultCacheTTL = options.cacheTTL || 3e5;
  }
  async fetchGraphData(filters) {
    const cacheKey = `graph-data-${JSON.stringify(filters || {})}`;
    const cached = this.getCachedData(cacheKey);
    if (cached) {
      return cached;
    }
    const queryParams = new URLSearchParams();
    if (filters) {
      Object.entries(filters).forEach(([key, value]) => {
        if (value !== void 0) {
          queryParams.append(key, String(value));
        }
      });
    }
    const url = `${this.baseUrl}/data${queryParams.toString() ? `?${queryParams.toString()}` : ""}`;
    try {
      const response = await fetch(url);
      if (!response.ok) {
        throw new Error(`Failed to fetch graph data: ${response.status} ${response.statusText}`);
      }
      const response_data = await response.json();
      // Extract the nested data structure from API response
      let data = response_data;
      if (response_data.data && response_data.success) {
        // API returns {data: {nodes: [], links: []}, success: true, metadata: {...}}
        data = response_data.data;
      }
      
      // Normalize node data format (convert snake_case to camelCase and normalize types)
      if (data.nodes) {
        data.nodes = data.nodes.map(node => ({
          ...node,
          messageCount: node.message_count || node.messageCount || 0,
          type: node.type ? node.type.toLowerCase() : 'unknown'
        }));
      }
      
      if (!this.isValidGraphData(data)) {
        throw new Error("Invalid graph data structure received");
      }
      this.setCachedData(cacheKey, data);
      return data;
    } catch (error) {
      if (error instanceof Error) {
        throw error;
      }
      throw new Error("Unknown error occurred while fetching graph data");
    }
  }
  async searchNodes(query, options) {
    const searchPayload = {
      query,
      type: (options == null ? void 0 : options.type) || "text",
      limit: (options == null ? void 0 : options.limit) || 50
    };
    try {
      const response = await fetch(`${this.baseUrl}/search`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(searchPayload)
      });
      if (!response.ok) {
        throw new Error(`Search failed: ${response.status} ${response.statusText}`);
      }
      const results = await response.json();
      return results;
    } catch (error) {
      if (error instanceof Error) {
        throw error;
      }
      throw new Error("Unknown error occurred during search");
    }
  }
  async fetchStatistics() {
    const cacheKey = "graph-statistics";
    const cached = this.getCachedData(cacheKey);
    if (cached) {
      return cached;
    }
    try {
      const response = await fetch(`${this.baseUrl}/stats`);
      if (!response.ok) {
        throw new Error(`Failed to fetch statistics: ${response.status} ${response.statusText}`);
      }
      const stats = await response.json();
      this.setCachedData(cacheKey, stats, 6e4);
      return stats;
    } catch (error) {
      if (error instanceof Error) {
        throw error;
      }
      throw new Error("Unknown error occurred while fetching statistics");
    }
  }
  async fetchNodeDetails(nodeId) {
    const cacheKey = `node-details-${nodeId}`;
    const cached = this.getCachedData(cacheKey);
    if (cached) {
      return cached;
    }
    try {
      const response = await fetch(`${this.baseUrl}/nodes/${encodeURIComponent(nodeId)}`);
      if (!response.ok) {
        throw new Error(`Node not found: ${response.status} ${response.statusText}`);
      }
      const details = await response.json();
      this.setCachedData(cacheKey, details);
      return details;
    } catch (error) {
      if (error instanceof Error) {
        throw error;
      }
      throw new Error("Unknown error occurred while fetching node details");
    }
  }
  isValidGraphData(data) {
    return data && typeof data === "object" && Array.isArray(data.nodes) && Array.isArray(data.links);
  }
  getCachedData(key) {
    const entry = this.cache.get(key);
    if (!entry) {
      return null;
    }
    const now = Date.now();
    if (now - entry.timestamp > entry.ttl) {
      this.cache.delete(key);
      return null;
    }
    return entry.data;
  }
  setCachedData(key, data, ttl) {
    this.cache.set(key, {
      data,
      timestamp: Date.now(),
      ttl: ttl || this.defaultCacheTTL
    });
  }
  clearCache() {
    this.cache.clear();
  }
  getCacheSize() {
    return this.cache.size;
  }
}
export {
  DataController
};
//# sourceMappingURL=data-controller.js.map
