import { ApiService } from './api';
import type {
  User,
  LoginCredentials,
  LoginResponse,
  RefreshTokenResponse,
  ChangePasswordRequest,
  ResetPasswordRequest,
  ResetPasswordConfirmRequest,
  UpdateProfileRequest
} from '../types/auth';

export type {
  User,
  LoginCredentials,
  LoginResponse,
  RefreshTokenResponse,
  ChangePasswordRequest,
  ResetPasswordRequest,
  ResetPasswordConfirmRequest,
  UpdateProfileRequest
};

class AuthService extends ApiService {
  constructor() {
    super('/auth');
  }

  /**
   * Authenticate user with username and password
   */
  async login(credentials: LoginCredentials): Promise<LoginResponse> {
    const response = await this.post<LoginResponse>('/login', credentials);
    return response;
  }

  /**
   * Logout user and invalidate tokens
   */
  async logout(): Promise<void> {
    try {
      await this.post('/logout');
    } catch (error) {
      // Even if logout fails on server, we should clear local tokens
      console.warn('Logout request failed:', error);
    }
  }

  /**
   * Refresh access token using refresh token
   */
  async refreshToken(refreshToken: string): Promise<RefreshTokenResponse> {
    const response = await this.post<RefreshTokenResponse>('/refresh', {
      refresh_token: refreshToken,
    });
    return response;
  }

  /**
   * Get current user information
   */
  async getCurrentUser(): Promise<User> {
    const response = await this.get<User>('/me');
    return response;
  }

  /**
   * Update user profile
   */
  async updateProfile(data: UpdateProfileRequest): Promise<User> {
    const response = await this.patch<User>('/me', data);
    return response;
  }

  /**
   * Change user password
   */
  async changePassword(data: ChangePasswordRequest): Promise<void> {
    await this.post('/change-password', data);
  }

  /**
   * Request password reset
   */
  async requestPasswordReset(data: ResetPasswordRequest): Promise<void> {
    await this.post('/reset-password', data);
  }

  /**
   * Confirm password reset with token
   */
  async confirmPasswordReset(data: ResetPasswordConfirmRequest): Promise<void> {
    await this.post('/reset-password/confirm', data);
  }

  /**
   * Verify email address
   */
  async verifyEmail(token: string): Promise<void> {
    await this.post('/verify-email', { token });
  }

  /**
   * Resend email verification
   */
  async resendEmailVerification(): Promise<void> {
    await this.post('/verify-email/resend');
  }

  /**
   * Enable two-factor authentication
   */
  async enableTwoFactor(): Promise<{ qr_code: string; secret: string }> {
    const response = await this.post<{ qr_code: string; secret: string }>('/2fa/enable');
    return response;
  }

  /**
   * Confirm two-factor authentication setup
   */
  async confirmTwoFactor(code: string): Promise<{ backup_codes: string[] }> {
    const response = await this.post<{ backup_codes: string[] }>('/2fa/confirm', { code });
    return response;
  }

  /**
   * Disable two-factor authentication
   */
  async disableTwoFactor(password: string): Promise<void> {
    await this.post('/2fa/disable', { password });
  }

  /**
   * Generate new backup codes for 2FA
   */
  async generateBackupCodes(): Promise<{ backup_codes: string[] }> {
    const response = await this.post<{ backup_codes: string[] }>('/2fa/backup-codes');
    return response;
  }

  /**
   * Verify two-factor authentication code
   */
  async verifyTwoFactor(code: string): Promise<LoginResponse> {
    const response = await this.post<LoginResponse>('/2fa/verify', { code });
    return response;
  }

  /**
   * Get user sessions
   */
  async getSessions(): Promise<Array<{
    id: string;
    ip_address: string;
    user_agent: string;
    created_at: string;
    last_activity: string;
    is_current: boolean;
  }>> {
    const response = await this.get('/sessions');
    return response;
  }

  /**
   * Revoke a specific session
   */
  async revokeSession(sessionId: string): Promise<void> {
    await this.delete(`/sessions/${sessionId}`);
  }

  /**
   * Revoke all other sessions (keep current)
   */
  async revokeAllOtherSessions(): Promise<void> {
    await this.post('/sessions/revoke-all');
  }

  /**
   * Get user permissions
   */
  async getPermissions(): Promise<string[]> {
    const response = await this.get<string[]>('/permissions');
    return response;
  }

  /**
   * Check if user has specific permission
   */
  async hasPermission(permission: string): Promise<boolean> {
    try {
      const response = await this.get<{ has_permission: boolean }>(`/permissions/check/${permission}`);
      return response.has_permission;
    } catch (error) {
      return false;
    }
  }

  /**
   * Get user audit log
   */
  async getAuditLog(params: {
    page?: number;
    pageSize?: number;
    action?: string;
    start_date?: string;
    end_date?: string;
  } = {}) {
    return this.getPaginated('/audit-log', params);
  }

  /**
   * Update user preferences
   */
  async updatePreferences(preferences: Record<string, any>): Promise<User> {
    const response = await this.patch<User>('/preferences', { preferences });
    return response;
  }

  /**
   * Upload user avatar
   */
  async uploadAvatar(file: File): Promise<User> {
    const response = await this.uploadFile<User>('/avatar', file);
    return response;
  }

  /**
   * Delete user avatar
   */
  async deleteAvatar(): Promise<User> {
    const response = await this.delete<User>('/avatar');
    return response;
  }

  /**
   * Get user activity summary
   */
  async getActivitySummary(days: number = 30): Promise<{
    login_count: number;
    last_login: string;
    actions_count: number;
    servers_accessed: number;
    resources_monitored: number;
  }> {
    const response = await this.get(`/activity/summary?days=${days}`);
    return response;
  }

  /**
   * Export user data (GDPR compliance)
   */
  async exportUserData(): Promise<void> {
    await this.downloadFile('/export', 'user-data.json');
  }

  /**
   * Delete user account
   */
  async deleteAccount(password: string): Promise<void> {
    await this.post('/delete-account', { password });
  }
}

// Create and export service instance
export const authService = new AuthService();
export default authService;