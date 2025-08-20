export type ServerStatus = 'online' | 'offline' | 'maintenance' | 'error';
export type ServerType = 'linux' | 'windows' | 'docker' | 'kubernetes' | 'other';

export interface Server {
  id: number;
  name: string;
  hostname: string;
  ip_address: string;
  port: number;
  description?: string;
  status: ServerStatus;
  server_type?: ServerType;
  os_type?: string;
  os_version?: string;
  tags?: string[];
  connection_config?: Record<string, any>;
  monitoring_config?: Record<string, any>;
  last_seen?: string;
  created_by: number;
  created_at: string;
  updated_at: string;
}

export interface CreateServerRequest {
  name: string;
  hostname: string;
  ip_address: string;
  port?: number;
  description?: string;
  server_type: ServerType;
  connection_type: 'ssh' | 'winrm' | 'api' | 'snmp';
  credentials: {
    username?: string;
    password?: string;
    private_key?: string;
    api_key?: string;
    community_string?: string;
  };
  tags?: string[];
  config?: Record<string, any>;
  monitoring_enabled?: boolean;
}

export interface UpdateServerRequest {
  name?: string;
  hostname?: string;
  ip_address?: string;
  port?: number;
  description?: string;
  server_type?: ServerType;
  connection_type?: 'ssh' | 'winrm' | 'api' | 'snmp';
  credentials?: {
    username?: string;
    password?: string;
    private_key?: string;
    api_key?: string;
    community_string?: string;
  };
  tags?: string[];
  config?: Record<string, any>;
  monitoring_enabled?: boolean;
}

export interface ServerFilters {
  status?: string;
  server_type?: string;
  tags?: string[];
  search?: string;
}

export interface ServerPagination {
  page: number;
  pageSize: number;
  total: number;
}

export interface ServerState {
  servers: Server[];
  currentServer: Server | null;
  isLoading: boolean;
  error: string | null;
  filters: ServerFilters;
  pagination: ServerPagination;
  selectedServers: number[];
}

export interface FetchServersParams {
  page?: number;
  pageSize?: number;
  filters?: Record<string, any>;
}

export interface BulkUpdateServersParams {
  ids: number[];
  data: UpdateServerRequest;
}