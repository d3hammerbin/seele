import { ApiService, type PaginatedResponse } from './api';
import type { Resource, ResourceMetric } from '../store/slices/resourceSlice';

export interface CreateResourceRequest {
  name: string;
  resource_type: 'cpu' | 'memory' | 'disk' | 'network' | 'process' | 'service' | 'custom';
  description?: string;
  server_id: number;
  path?: string;
  command?: string;
  config?: Record<string, any>;
  thresholds?: {
    warning?: number;
    critical?: number;
    unit?: string;
  };
  monitoring_interval?: number;
  is_active?: boolean;
}

export interface UpdateResourceRequest extends Partial<CreateResourceRequest> {
  id: number;
}

export interface ResourceTestResult {
  success: boolean;
  message: string;
  value?: number;
  unit?: string;
  execution_time?: number;
  details?: Record<string, any>;
}

export interface ResourceAlert {
  id: number;
  resource_id: number;
  severity: 'warning' | 'critical';
  message: string;
  value: number;
  threshold: number;
  status: 'active' | 'acknowledged' | 'resolved';
  created_at: string;
  acknowledged_at?: string;
  acknowledged_by?: number;
  resolved_at?: string;
}

export interface ResourceStats {
  total_resources: number;
  active_resources: number;
  inactive_resources: number;
  warning_resources: number;
  critical_resources: number;
  by_type: Record<string, number>;
  by_server: Record<string, number>;
  by_status: Record<string, number>;
}

export interface MetricAggregation {
  avg: number;
  min: number;
  max: number;
  sum: number;
  count: number;
  percentile_95: number;
  percentile_99: number;
}

class ResourceService extends ApiService {
  constructor() {
    super('/resources');
  }

  /**
   * Get all resources with pagination and filters
   */
  async getResources(params: {
    page?: number;
    pageSize?: number;
    search?: string;
    resource_type?: string;
    server_id?: number;
    is_active?: boolean;
    status?: string;
    sort_by?: string;
    sort_order?: 'asc' | 'desc';
  } = {}): Promise<PaginatedResponse<Resource>> {
    return this.getPaginated('', params);
  }

  /**
   * Get resource by ID
   */
  async getResourceById(id: number): Promise<Resource> {
    return this.get(`/${id}`);
  }

  /**
   * Create new resource
   */
  async createResource(data: CreateResourceRequest): Promise<Resource> {
    return this.post('', data);
  }

  /**
   * Update existing resource
   */
  async updateResource(id: number, data: Partial<UpdateResourceRequest>): Promise<Resource> {
    return this.patch(`/${id}`, data);
  }

  /**
   * Delete resource
   */
  async deleteResource(id: number): Promise<void> {
    await this.delete(`/${id}`);
  }

  /**
   * Test resource monitoring
   */
  async testResource(id: number): Promise<ResourceTestResult> {
    return this.post(`/${id}/test`);
  }

  /**
   * Test resource configuration before saving
   */
  async testResourceConfig(data: CreateResourceRequest): Promise<ResourceTestResult> {
    return this.post('/test', data);
  }

  /**
   * Get resource metrics
   */
  async getResourceMetrics(params: {
    resourceId: number;
    start: string;
    end: string;
    interval?: string;
    aggregation?: 'avg' | 'min' | 'max' | 'sum';
  }): Promise<ResourceMetric[]> {
    const { resourceId, ...queryParams } = params;
    return this.get(`/${resourceId}/metrics`, { params: queryParams });
  }

  /**
   * Get current resource value
   */
  async getCurrentValue(id: number): Promise<{
    value: number;
    unit: string;
    status: 'normal' | 'warning' | 'critical';
    timestamp: string;
  }> {
    return this.get(`/${id}/current`);
  }

  /**
   * Get resource statistics
   */
  async getResourceStats(): Promise<ResourceStats> {
    return this.get('/stats');
  }

  /**
   * Get metric aggregations
   */
  async getMetricAggregations(id: number, params: {
    start: string;
    end: string;
    interval?: string;
  }): Promise<MetricAggregation> {
    return this.get(`/${id}/metrics/aggregations`, { params });
  }

  /**
   * Enable/disable resource monitoring
   */
  async toggleMonitoring(id: number, enabled: boolean): Promise<Resource> {
    return this.patch(`/${id}/monitoring`, { is_active: enabled });
  }

  /**
   * Bulk update resources
   */
  async bulkUpdateResources(ids: number[], data: Partial<UpdateResourceRequest>): Promise<Resource[]> {
    return this.patch('/bulk', { resource_ids: ids, ...data });
  }

  /**
   * Bulk delete resources
   */
  async bulkDeleteResources(ids: number[]): Promise<void> {
    await this.delete('/bulk', { data: { resource_ids: ids } });
  }

  /**
   * Get resource alerts
   */
  async getResourceAlerts(id: number, params: {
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
   * Get all alerts
   */
  async getAllAlerts(params: {
    page?: number;
    pageSize?: number;
    severity?: string;
    status?: string;
    resource_id?: number;
    server_id?: number;
    start_date?: string;
    end_date?: string;
  } = {}) {
    return this.getPaginated('/alerts', params);
  }

  /**
   * Acknowledge alert
   */
  async acknowledgeAlert(alertId: number, message?: string): Promise<void> {
    await this.post(`/alerts/${alertId}/acknowledge`, { message });
  }

  /**
   * Resolve alert
   */
  async resolveAlert(alertId: number, message?: string): Promise<void> {
    await this.post(`/alerts/${alertId}/resolve`, { message });
  }

  /**
   * Get resource templates
   */
  async getResourceTemplates(serverType?: string): Promise<Array<{
    id: number;
    name: string;
    description: string;
    resource_type: string;
    server_types: string[];
    default_config: Record<string, any>;
    default_thresholds: Record<string, any>;
  }>> {
    return this.get('/templates', { params: { server_type: serverType } });
  }

  /**
   * Create resource from template
   */
  async createFromTemplate(templateId: number, data: {
    name: string;
    server_id: number;
    overrides?: Record<string, any>;
  }): Promise<Resource> {
    return this.post(`/templates/${templateId}/create`, data);
  }

  /**
   * Get resource history
   */
  async getResourceHistory(id: number, params: {
    page?: number;
    pageSize?: number;
    action?: string;
    start_date?: string;
    end_date?: string;
  } = {}) {
    return this.getPaginated(`/${id}/history`, params);
  }

  /**
   * Export resource metrics
   */
  async exportMetrics(id: number, params: {
    start: string;
    end: string;
    format: 'csv' | 'json' | 'xlsx';
  }): Promise<void> {
    const { format, ...queryParams } = params;
    await this.downloadFile(
      `/${id}/metrics/export?${new URLSearchParams(queryParams).toString()}`,
      `resource-${id}-metrics.${format}`
    );
  }

  /**
   * Get resource dependencies
   */
  async getResourceDependencies(id: number): Promise<Array<{
    id: number;
    name: string;
    resource_type: string;
    dependency_type: 'depends_on' | 'required_by';
    server_name: string;
  }>> {
    return this.get(`/${id}/dependencies`);
  }

  /**
   * Add resource dependency
   */
  async addDependency(id: number, dependsOnId: number): Promise<void> {
    await this.post(`/${id}/dependencies`, { depends_on_id: dependsOnId });
  }

  /**
   * Remove resource dependency
   */
  async removeDependency(id: number, dependsOnId: number): Promise<void> {
    await this.delete(`/${id}/dependencies/${dependsOnId}`);
  }

  /**
   * Get resource performance report
   */
  async getPerformanceReport(id: number, params: {
    start: string;
    end: string;
    include_predictions?: boolean;
  }): Promise<{
    summary: {
      avg_value: number;
      min_value: number;
      max_value: number;
      trend: 'increasing' | 'decreasing' | 'stable';
      availability: number;
    };
    violations: Array<{
      timestamp: string;
      value: number;
      threshold: number;
      severity: string;
      duration: number;
    }>;
    predictions?: Array<{
      timestamp: string;
      predicted_value: number;
      confidence: number;
    }>;
  }> {
    return this.get(`/${id}/performance-report`, { params });
  }

  /**
   * Get resource recommendations
   */
  async getRecommendations(id: number): Promise<Array<{
    type: 'threshold' | 'interval' | 'configuration';
    priority: 'low' | 'medium' | 'high';
    title: string;
    description: string;
    current_value: any;
    recommended_value: any;
    impact: string;
  }>> {
    return this.get(`/${id}/recommendations`);
  }

  /**
   * Apply recommendation
   */
  async applyRecommendation(id: number, recommendationId: string): Promise<Resource> {
    return this.post(`/${id}/recommendations/${recommendationId}/apply`);
  }

  /**
   * Get resource comparison
   */
  async compareResources(resourceIds: number[], params: {
    start: string;
    end: string;
    metric?: string;
  }): Promise<{
    resources: Array<{
      id: number;
      name: string;
      server_name: string;
      metrics: ResourceMetric[];
      statistics: MetricAggregation;
    }>;
    correlation_matrix: number[][];
  }> {
    return this.post('/compare', { resource_ids: resourceIds, ...params });
  }

  /**
   * Get resource health score
   */
  async getHealthScore(id: number, days: number = 7): Promise<{
    score: number;
    grade: 'A' | 'B' | 'C' | 'D' | 'F';
    factors: Array<{
      name: string;
      score: number;
      weight: number;
      description: string;
    }>;
    trend: 'improving' | 'declining' | 'stable';
  }> {
    return this.get(`/${id}/health-score`, { params: { days } });
  }

  /**
   * Schedule resource maintenance
   */
  async scheduleMaintenance(id: number, data: {
    start_time: string;
    end_time: string;
    description: string;
    disable_alerts?: boolean;
  }): Promise<{
    maintenance_id: string;
    message: string;
  }> {
    return this.post(`/${id}/maintenance`, data);
  }

  /**
   * Get scheduled maintenance
   */
  async getScheduledMaintenance(id: number): Promise<Array<{
    id: string;
    start_time: string;
    end_time: string;
    description: string;
    status: 'scheduled' | 'active' | 'completed' | 'cancelled';
    created_by: string;
  }>> {
    return this.get(`/${id}/maintenance`);
  }

  /**
   * Cancel scheduled maintenance
   */
  async cancelMaintenance(id: number, maintenanceId: string): Promise<void> {
    await this.delete(`/${id}/maintenance/${maintenanceId}`);
  }
}

// Create and export service instance
export const resourceService = new ResourceService();
export default resourceService;