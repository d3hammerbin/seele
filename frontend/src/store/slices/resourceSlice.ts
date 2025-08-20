import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import type { PayloadAction } from '@reduxjs/toolkit';
import { resourceService } from '../../services/resourceService';

export interface Resource {
  id: number;
  name: string;
  resource_type: 'cpu' | 'memory' | 'disk' | 'network' | 'process' | 'service' | 'custom';
  description?: string;
  server_id: number;
  path?: string;
  command?: string;
  config?: Record<string, any>;
  thresholds?: Record<string, any>;
  is_active: boolean;
  created_by: number;
  created_at: string;
  updated_at: string;
  server?: {
    id: number;
    name: string;
    hostname: string;
  };
}

export interface ResourceMetric {
  id: string;
  resource_id: number;
  timestamp: string;
  value: number;
  unit: string;
  status: 'normal' | 'warning' | 'critical';
  metadata?: Record<string, any>;
}

export interface ResourceState {
  resources: Resource[];
  currentResource: Resource | null;
  metrics: ResourceMetric[];
  isLoading: boolean;
  error: string | null;
  filters: {
    resource_type?: string;
    server_id?: number;
    is_active?: boolean;
    search?: string;
  };
  pagination: {
    page: number;
    pageSize: number;
    total: number;
  };
  selectedResources: number[];
  metricsTimeRange: {
    start: string;
    end: string;
  };
}

const initialState: ResourceState = {
  resources: [],
  currentResource: null,
  metrics: [],
  isLoading: false,
  error: null,
  filters: {},
  pagination: {
    page: 1,
    pageSize: 20,
    total: 0,
  },
  selectedResources: [],
  metricsTimeRange: {
    start: new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString(), // 24 hours ago
    end: new Date().toISOString(),
  },
};

// Async thunks
export const fetchResources = createAsyncThunk(
  'resources/fetchResources',
  async (params: {
    page?: number;
    pageSize?: number;
    filters?: Record<string, any>;
  } = {}, { rejectWithValue }) => {
    try {
      const response = await resourceService.getResources(params);
      return response;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch resources');
    }
  }
);

export const fetchResourceById = createAsyncThunk(
  'resources/fetchResourceById',
  async (id: number, { rejectWithValue }) => {
    try {
      const resource = await resourceService.getResourceById(id);
      return resource;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch resource');
    }
  }
);

export const createResource = createAsyncThunk(
  'resources/createResource',
  async (resourceData: Omit<Resource, 'id' | 'created_at' | 'updated_at' | 'created_by'>, { rejectWithValue }) => {
    try {
      const resource = await resourceService.createResource(resourceData);
      return resource;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to create resource');
    }
  }
);

export const updateResource = createAsyncThunk(
  'resources/updateResource',
  async ({ id, data }: { id: number; data: Partial<Resource> }, { rejectWithValue }) => {
    try {
      const resource = await resourceService.updateResource(id, data);
      return resource;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to update resource');
    }
  }
);

export const deleteResource = createAsyncThunk(
  'resources/deleteResource',
  async (id: number, { rejectWithValue }) => {
    try {
      await resourceService.deleteResource(id);
      return id;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to delete resource');
    }
  }
);

export const fetchResourceMetrics = createAsyncThunk(
  'resources/fetchMetrics',
  async (params: {
    resourceId: number;
    start: string;
    end: string;
    interval?: string;
  }, { rejectWithValue }) => {
    try {
      const metrics = await resourceService.getResourceMetrics(params);
      return { resourceId: params.resourceId, metrics };
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch metrics');
    }
  }
);

export const testResource = createAsyncThunk(
  'resources/testResource',
  async (id: number, { rejectWithValue }) => {
    try {
      const result = await resourceService.testResource(id);
      return { id, result };
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Resource test failed');
    }
  }
);

export const bulkUpdateResources = createAsyncThunk(
  'resources/bulkUpdate',
  async ({ ids, data }: { ids: number[]; data: Partial<Resource> }, { rejectWithValue }) => {
    try {
      const resources = await resourceService.bulkUpdateResources(ids, data);
      return resources;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to update resources');
    }
  }
);

const resourceSlice = createSlice({
  name: 'resources',
  initialState,
  reducers: {
    clearError: (state) => {
      state.error = null;
    },
    setCurrentResource: (state, action: PayloadAction<Resource | null>) => {
      state.currentResource = action.payload;
    },
    setFilters: (state, action: PayloadAction<ResourceState['filters']>) => {
      state.filters = action.payload;
    },
    updateFilter: (state, action: PayloadAction<{ key: string; value: any }>) => {
      state.filters = { ...state.filters, [action.payload.key]: action.payload.value };
    },
    clearFilters: (state) => {
      state.filters = {};
    },
    setPagination: (state, action: PayloadAction<Partial<ResourceState['pagination']>>) => {
      state.pagination = { ...state.pagination, ...action.payload };
    },
    setSelectedResources: (state, action: PayloadAction<number[]>) => {
      state.selectedResources = action.payload;
    },
    toggleResourceSelection: (state, action: PayloadAction<number>) => {
      const resourceId = action.payload;
      const index = state.selectedResources.indexOf(resourceId);
      if (index > -1) {
        state.selectedResources.splice(index, 1);
      } else {
        state.selectedResources.push(resourceId);
      }
    },
    selectAllResources: (state) => {
      state.selectedResources = state.resources.map(resource => resource.id);
    },
    clearSelection: (state) => {
      state.selectedResources = [];
    },
    setMetricsTimeRange: (state, action: PayloadAction<{ start: string; end: string }>) => {
      state.metricsTimeRange = action.payload;
    },
    addMetric: (state, action: PayloadAction<ResourceMetric>) => {
      state.metrics.push(action.payload);
      // Keep only last 1000 metrics to prevent memory issues
      if (state.metrics.length > 1000) {
        state.metrics = state.metrics.slice(-1000);
      }
    },
    clearMetrics: (state) => {
      state.metrics = [];
    },
    updateResourceStatus: (state, action: PayloadAction<{ id: number; is_active: boolean }>) => {
      const resource = state.resources.find(r => r.id === action.payload.id);
      if (resource) {
        resource.is_active = action.payload.is_active;
      }
      if (state.currentResource?.id === action.payload.id) {
        state.currentResource.is_active = action.payload.is_active;
      }
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch resources
      .addCase(fetchResources.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchResources.fulfilled, (state, action) => {
        state.isLoading = false;
        state.resources = action.payload.items;
        state.pagination.total = action.payload.total;
        state.pagination.page = action.payload.page;
        state.pagination.pageSize = action.payload.pageSize;
        state.error = null;
      })
      .addCase(fetchResources.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Fetch resource by ID
      .addCase(fetchResourceById.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchResourceById.fulfilled, (state, action) => {
        state.isLoading = false;
        state.currentResource = action.payload;
        state.error = null;
      })
      .addCase(fetchResourceById.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Create resource
      .addCase(createResource.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(createResource.fulfilled, (state, action) => {
        state.isLoading = false;
        state.resources.unshift(action.payload);
        state.pagination.total += 1;
        state.error = null;
      })
      .addCase(createResource.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Update resource
      .addCase(updateResource.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(updateResource.fulfilled, (state, action) => {
        state.isLoading = false;
        const index = state.resources.findIndex(r => r.id === action.payload.id);
        if (index > -1) {
          state.resources[index] = action.payload;
        }
        if (state.currentResource?.id === action.payload.id) {
          state.currentResource = action.payload;
        }
        state.error = null;
      })
      .addCase(updateResource.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Delete resource
      .addCase(deleteResource.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(deleteResource.fulfilled, (state, action) => {
        state.isLoading = false;
        state.resources = state.resources.filter(r => r.id !== action.payload);
        state.selectedResources = state.selectedResources.filter(id => id !== action.payload);
        if (state.currentResource?.id === action.payload) {
          state.currentResource = null;
        }
        state.pagination.total -= 1;
        state.error = null;
      })
      .addCase(deleteResource.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Fetch metrics
      .addCase(fetchResourceMetrics.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchResourceMetrics.fulfilled, (state, action) => {
        state.isLoading = false;
        state.metrics = action.payload.metrics;
        state.error = null;
      })
      .addCase(fetchResourceMetrics.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Test resource
      .addCase(testResource.fulfilled, (state, action) => {
        const resource = state.resources.find(r => r.id === action.payload.id);
        if (resource) {
          // Update resource based on test result
          resource.is_active = action.payload.result.success;
        }
      })
      // Bulk update
      .addCase(bulkUpdateResources.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(bulkUpdateResources.fulfilled, (state, action) => {
        state.isLoading = false;
        action.payload.forEach(updatedResource => {
          const index = state.resources.findIndex(r => r.id === updatedResource.id);
          if (index > -1) {
            state.resources[index] = updatedResource;
          }
        });
        state.error = null;
      })
      .addCase(bulkUpdateResources.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });
  },
});

export const {
  clearError,
  setCurrentResource,
  setFilters,
  updateFilter,
  clearFilters,
  setPagination,
  setSelectedResources,
  toggleResourceSelection,
  selectAllResources,
  clearSelection,
  setMetricsTimeRange,
  addMetric,
  clearMetrics,
  updateResourceStatus,
} = resourceSlice.actions;

export default resourceSlice.reducer;