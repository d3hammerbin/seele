import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import type { PayloadAction } from '@reduxjs/toolkit';
import { serverService } from '../../services/serverService';
import type {
  Server,
  ServerState,
  CreateServerRequest,
  UpdateServerRequest,
  FetchServersParams,
  BulkUpdateServersParams
} from '../../types/server';

const initialState: ServerState = {
  servers: [],
  currentServer: null,
  isLoading: false,
  error: null,
  filters: {},
  pagination: {
    page: 1,
    pageSize: 20,
    total: 0,
  },
  selectedServers: [],
};

// Async thunks
export const fetchServers = createAsyncThunk(
  'servers/fetchServers',
  async (params: FetchServersParams = {}, { rejectWithValue }) => {
    try {
      const response = await serverService.getServers(params);
      return response;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch servers');
    }
  }
);

export const fetchServerById = createAsyncThunk(
  'servers/fetchServerById',
  async (id: number, { rejectWithValue }) => {
    try {
      const server = await serverService.getServerById(id);
      return server;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch server');
    }
  }
);

export const createServer = createAsyncThunk(
  'servers/createServer',
  async (serverData: CreateServerRequest, { rejectWithValue }) => {
    try {
      const server = await serverService.createServer(serverData);
      return server;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to create server');
    }
  }
);

export const updateServer = createAsyncThunk(
  'servers/updateServer',
  async ({ id, data }: { id: number; data: UpdateServerRequest }, { rejectWithValue }) => {
    try {
      const server = await serverService.updateServer(id, data);
      return server;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to update server');
    }
  }
);

export const deleteServer = createAsyncThunk(
  'servers/deleteServer',
  async (id: number, { rejectWithValue }) => {
    try {
      await serverService.deleteServer(id);
      return id;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to delete server');
    }
  }
);

export const testServerConnection = createAsyncThunk(
  'servers/testConnection',
  async (id: number, { rejectWithValue }) => {
    try {
      const result = await serverService.testConnection(id);
      return { id, result };
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Connection test failed');
    }
  }
);

export const bulkUpdateServers = createAsyncThunk(
  'servers/bulkUpdate',
  async ({ ids, data }: BulkUpdateServersParams, { rejectWithValue }) => {
    try {
      const servers = await serverService.bulkUpdateServers(ids, data);
      return servers;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to update servers');
    }
  }
);

const serverSlice = createSlice({
  name: 'servers',
  initialState,
  reducers: {
    clearError: (state) => {
      state.error = null;
    },
    setCurrentServer: (state, action: PayloadAction<Server | null>) => {
      state.currentServer = action.payload;
    },
    setFilters: (state, action: PayloadAction<ServerState['filters']>) => {
      state.filters = action.payload;
    },
    updateFilter: (state, action: PayloadAction<{ key: string; value: any }>) => {
      state.filters = { ...state.filters, [action.payload.key]: action.payload.value };
    },
    clearFilters: (state) => {
      state.filters = {};
    },
    setPagination: (state, action: PayloadAction<Partial<ServerState['pagination']>>) => {
      state.pagination = { ...state.pagination, ...action.payload };
    },
    setSelectedServers: (state, action: PayloadAction<number[]>) => {
      state.selectedServers = action.payload;
    },
    toggleServerSelection: (state, action: PayloadAction<number>) => {
      const serverId = action.payload;
      const index = state.selectedServers.indexOf(serverId);
      if (index > -1) {
        state.selectedServers.splice(index, 1);
      } else {
        state.selectedServers.push(serverId);
      }
    },
    selectAllServers: (state) => {
      state.selectedServers = state.servers.map(server => server.id);
    },
    clearSelection: (state) => {
      state.selectedServers = [];
    },
    updateServerStatus: (state, action: PayloadAction<{ id: number; status: Server['status'] }>) => {
      const server = state.servers.find(s => s.id === action.payload.id);
      if (server) {
        server.status = action.payload.status;
        server.last_seen = new Date().toISOString();
      }
      if (state.currentServer?.id === action.payload.id) {
        state.currentServer.status = action.payload.status;
        state.currentServer.last_seen = new Date().toISOString();
      }
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch servers
      .addCase(fetchServers.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchServers.fulfilled, (state, action) => {
        state.isLoading = false;
        state.servers = action.payload.items;
        state.pagination.total = action.payload.total;
        state.pagination.page = action.payload.page;
        state.pagination.pageSize = action.payload.pageSize;
        state.error = null;
      })
      .addCase(fetchServers.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Fetch server by ID
      .addCase(fetchServerById.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchServerById.fulfilled, (state, action) => {
        state.isLoading = false;
        state.currentServer = action.payload;
        state.error = null;
      })
      .addCase(fetchServerById.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Create server
      .addCase(createServer.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(createServer.fulfilled, (state, action) => {
        state.isLoading = false;
        state.servers.unshift(action.payload);
        state.pagination.total += 1;
        state.error = null;
      })
      .addCase(createServer.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Update server
      .addCase(updateServer.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(updateServer.fulfilled, (state, action) => {
        state.isLoading = false;
        const index = state.servers.findIndex(s => s.id === action.payload.id);
        if (index > -1) {
          state.servers[index] = action.payload;
        }
        if (state.currentServer?.id === action.payload.id) {
          state.currentServer = action.payload;
        }
        state.error = null;
      })
      .addCase(updateServer.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Delete server
      .addCase(deleteServer.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(deleteServer.fulfilled, (state, action) => {
        state.isLoading = false;
        state.servers = state.servers.filter(s => s.id !== action.payload);
        state.selectedServers = state.selectedServers.filter(id => id !== action.payload);
        if (state.currentServer?.id === action.payload) {
          state.currentServer = null;
        }
        state.pagination.total -= 1;
        state.error = null;
      })
      .addCase(deleteServer.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      })
      // Test connection
      .addCase(testServerConnection.fulfilled, (state, action) => {
        const server = state.servers.find(s => s.id === action.payload.id);
        if (server) {
          server.status = action.payload.result.success ? 'online' : 'error';
          server.last_seen = new Date().toISOString();
        }
      })
      // Bulk update
      .addCase(bulkUpdateServers.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(bulkUpdateServers.fulfilled, (state, action) => {
        state.isLoading = false;
        action.payload.forEach(updatedServer => {
          const index = state.servers.findIndex(s => s.id === updatedServer.id);
          if (index > -1) {
            state.servers[index] = updatedServer;
          }
        });
        state.error = null;
      })
      .addCase(bulkUpdateServers.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });
  },
});

export const {
  clearError,
  setCurrentServer,
  setFilters,
  updateFilter,
  clearFilters,
  setPagination,
  setSelectedServers,
  toggleServerSelection,
  selectAllServers,
  clearSelection,
  updateServerStatus,
} = serverSlice.actions;

export default serverSlice.reducer;