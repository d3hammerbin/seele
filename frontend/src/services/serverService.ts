import { ApiService, type PaginatedResponse } from './api';
import type { Server } from '../types/server';

export interface CreateServerRequest {
  name: string;
  hostname: string;
  ip_address: string;
  port?: number;
  description?: string;
  server_type: 'linux' | 'windows' | 'docker' | 'kubernetes' | 'other';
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

export interface UpdateServerRequest extends Partial<CreateServerRequest> {
  id: number;
}

export interface ServerConnectionTest {
  success: boolean;
  message: string;
  response_time?: number;
  details?: Record<string, any>;
}

export interface ServerMetrics {
  cpu_usage: number;
  memory_usage: number;
  disk_usage: number;
  network_in: number;
  network_out: number;
  uptime: number;
  load_average: number[];
  processes: number;
  timestamp: string;
}

export interface ServerStats {
  total_servers: number;
  online_servers: number;
  offline_servers: number;
  warning_servers: number;
  critical_servers: number;
  by_type: Record<string, number>;
  by_status: Record<string, number>;
}

export interface ServerHealth {
  server_id: number;
  status: 'online' | 'offline' | 'warning' | 'critical';
  last_check: string;
  response_time: number;
  issues: Array<{
    type: 'cpu' | 'memory' | 'disk' | 'network' | 'service';
    severity: 'low' | 'medium' | 'high' | 'critical';
    message: string;
    value?: number;
    threshold?: number;
  }>;
  metrics: ServerMetrics;
}

class ServerService extends ApiService {
  constructor() {
    super('/servers');
  }

  /**
   * Get all servers with pagination and filters
   */
  async getServers(params: {
    page?: number;
    pageSize?: number;
    search?: string;
    server_type?: string;
    status?: string;
    tags?: string[];
    sort_by?: string;
    sort_order?: 'asc' | 'desc';
  } = {}): Promise<PaginatedResponse<Server>> {
    return this.getPaginated('', params);
  }

  /**
   * Get server by ID
   */
  async getServerById(id: number): Promise<Server> {
    return this.get(`/${id}`);
  }

  /**
   * Create new server
   */
  async createServer(data: CreateServerRequest): Promise<Server> {
    return this.post('', data);
  }

  /**
   * Update existing server
   */
  async updateServer(id: number, data: Partial<UpdateServerRequest>): Promise<Server> {
    return this.patch(`/${id}`, data);
  }

  /**
   * Delete server
   */
  async deleteServer(id: number): Promise<void> {
    await this.delete(`/${id}`);
  }

  /**
   * Test server connection
   */
  async testConnection(id: number): Promise<ServerConnectionTest> {
    return this.post(`/${id}/test-connection`);
  }

  /**
   * Test server connection with new credentials (before saving)
   */
  async testConnectionWithCredentials(data: CreateServerRequest): Promise<ServerConnectionTest> {
    return this.post('/test-connection', data);
  }

  /**
   * Get server metrics
   */
  async getServerMetrics(id: number, params: {
    start?: string;
    end?: string;
    interval?: string;
  } = {}): Promise<ServerMetrics[]> {
    return this.get(`/${id}/metrics`, { params });
  }

  /**
   * Get current server metrics
   */
  async getCurrentMetrics(id: number): Promise<ServerMetrics> {
    return this.get(`/${id}/metrics/current`);
  }

  /**
   * Get server health status
   */
  async getServerHealth(id: number): Promise<ServerHealth> {
    return this.get(`/${id}/health`);
  }

  /**
   * Get health status for all servers
   */
  async getAllServersHealth(): Promise<ServerHealth[]> {
    return this.get('/health');
  }

  /**
   * Get server statistics
   */
  async getServerStats(): Promise<ServerStats> {
    return this.get('/stats');
  }

  /**
   * Enable/disable monitoring for server
   */
  async toggleMonitoring(id: number, enabled: boolean): Promise<Server> {
    return this.patch(`/${id}/monitoring`, { monitoring_enabled: enabled });
  }

  /**
   * Bulk update servers
   */
  async bulkUpdateServers(ids: number[], data: Partial<UpdateServerRequest>): Promise<Server[]> {
    return this.patch('/bulk', { server_ids: ids, ...data });
  }

  /**
   * Bulk delete servers
   */
  async bulkDeleteServers(ids: number[]): Promise<void> {
    await this.delete('/bulk', { data: { server_ids: ids } });
  }

  /**
   * Get server logs
   */
  async getServerLogs(id: number, params: {
    page?: number;
    pageSize?: number;
    level?: string;
    start_date?: string;
    end_date?: string;
    search?: string;
  } = {}) {
    return this.getPaginated(`/${id}/logs`, params);
  }

  /**
   * Get server processes
   */
  async getServerProcesses(id: number): Promise<Array<{
    pid: number;
    name: string;
    cpu_percent: number;
    memory_percent: number;
    status: string;
    user: string;
    command: string;
  }>> {
    return this.get(`/${id}/processes`);
  }

  /**
   * Get server services
   */
  async getServerServices(id: number): Promise<Array<{
    name: string;
    status: 'running' | 'stopped' | 'failed';
    enabled: boolean;
    description?: string;
  }>> {
    return this.get(`/${id}/services`);
  }

  /**
   * Control server service
   */
  async controlService(id: number, serviceName: string, action: 'start' | 'stop' | 'restart'): Promise<{
    success: boolean;
    message: string;
  }> {
    return this.post(`/${id}/services/${serviceName}/${action}`);
  }

  /**
   * Get server disk usage
   */
  async getDiskUsage(id: number): Promise<Array<{
    device: string;
    mountpoint: string;
    total: number;
    used: number;
    free: number;
    percent: number;
    fstype: string;
  }>> {
    return this.get(`/${id}/disk-usage`);
  }

  /**
   * Get server network interfaces
   */
  async getNetworkInterfaces(id: number): Promise<Array<{
    name: string;
    ip_address: string;
    netmask: string;
    broadcast: string;
    mac_address: string;
    status: 'up' | 'down';
    bytes_sent: number;
    bytes_recv: number;
    packets_sent: number;
    packets_recv: number;
  }>> {
    return this.get(`/${id}/network-interfaces`);
  }

  /**
   * Execute command on server
   */
  async executeCommand(id: number, command: string, params: {
    timeout?: number;
    working_directory?: string;
    environment?: Record<string, string>;
  } = {}): Promise<{
    stdout: string;
    stderr: string;
    exit_code: number;
    execution_time: number;
  }> {
    return this.post(`/${id}/execute`, { command, ...params });
  }

  /**
   * Upload file to server
   */
  async uploadFileToServer(id: number, file: File, remotePath: string): Promise<{
    success: boolean;
    message: string;
    file_path: string;
  }> {
    return super.uploadFile(`/${id}/upload`, file, { remote_path: remotePath });
  }

  /**
   * Download file from server
   */
  async downloadFileFromServer(id: number, remotePath: string, filename?: string): Promise<void> {
    await super.downloadFile(`/${id}/download?path=${encodeURIComponent(remotePath)}`, filename);
  }

  /**
   * Get server file system
   */
  async getFileSystem(id: number, path: string = '/'): Promise<Array<{
    name: string;
    path: string;
    type: 'file' | 'directory';
    size: number;
    modified: string;
    permissions: string;
    owner: string;
    group: string;
  }>> {
    return this.get(`/${id}/filesystem`, { params: { path } });
  }

  /**
   * Get available server tags
   */
  async getAvailableTags(): Promise<string[]> {
    return this.get('/tags');
  }

  /**
   * Get server templates
   */
  async getServerTemplates(): Promise<Array<{
    id: number;
    name: string;
    description: string;
    server_type: string;
    connection_type: string;
    default_config: Record<string, any>;
  }>> {
    return this.get('/templates');
  }

  /**
   * Create server from template
   */
  async createFromTemplate(templateId: number, data: {
    name: string;
    hostname: string;
    ip_address: string;
    credentials: Record<string, any>;
    overrides?: Record<string, any>;
  }): Promise<Server> {
    return this.post(`/templates/${templateId}/create`, data);
  }

  /**
   * Export server configuration
   */
  async exportConfiguration(id: number): Promise<void> {
    await super.downloadFile(`/${id}/export`, `server-${id}-config.json`);
  }

  /**
   * Import server configuration
   */
  async importConfiguration(file: File): Promise<Server> {
    return super.uploadFile('/import', file);
  }

  /**
   * Get server alerts
   */
  async getServerAlerts(id: number, params: {
    page?: number;
    pageSize?: number;
    severity?: string;
    status?: string;
    start_date?: string;
    end_date?: string;
  } = {}) {
    return this.getPaginated(`/${id}/alerts`, params);
  }

  /**
   * Acknowledge server alert
   */
  async acknowledgeAlert(id: number, alertId: number, message?: string): Promise<void> {
    await this.post(`/${id}/alerts/${alertId}/acknowledge`, { message });
  }

  /**
   * Get server backup status
   */
  async getBackupStatus(id: number): Promise<{
    last_backup: string;
    next_backup: string;
    backup_size: number;
    status: 'success' | 'failed' | 'in_progress';
    retention_days: number;
  }> {
    return this.get(`/${id}/backup/status`);
  }

  /**
   * Trigger server backup
   */
  async triggerBackup(id: number, type: 'full' | 'incremental' = 'incremental'): Promise<{
    backup_id: string;
    message: string;
  }> {
    return this.post(`/${id}/backup/trigger`, { type });
  }
}

// Create and export service instance
export const serverService = new ServerService();
export default serverService;