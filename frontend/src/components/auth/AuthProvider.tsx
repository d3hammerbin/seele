import React, { useEffect } from 'react';
import type { ReactNode } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import type { AppDispatch } from '../../store';
import type { RootState } from '../../store';
import { getCurrentUser, refreshToken } from '../../store/slices/authSlice';
import LoadingSpinner from '../../components/common/LoadingSpinner';

interface AuthProviderProps {
  children: ReactNode;
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
  const dispatch = useDispatch<AppDispatch>();
  const { token, refreshToken: refreshTokenValue, isLoading, isInitialized } = useSelector(
    (state: RootState) => state.auth
  );

  useEffect(() => {
    const initializeAuth = async () => {
      // If we have a token, try to get current user
      if (token) {
        try {
          await dispatch(getCurrentUser()).unwrap();
        } catch (error) {
          // If getting current user fails, try to refresh token
          if (refreshTokenValue) {
            try {
              await dispatch(refreshToken()).unwrap();
              // After successful refresh, get current user again
              await dispatch(getCurrentUser()).unwrap();
            } catch (refreshError) {
              // Both current user and refresh failed, user needs to login
              console.warn('Authentication initialization failed:', refreshError);
            }
          }
        }
      }
    };

    if (!isInitialized) {
      initializeAuth();
    }
  }, [dispatch, token, refreshTokenValue, isInitialized]);

  // Set up token refresh interval
  useEffect(() => {
    if (!token || !refreshTokenValue) return;

    // Refresh token 5 minutes before expiration
    const refreshInterval = setInterval(async () => {
      try {
        await dispatch(refreshToken()).unwrap();
      } catch (error) {
        console.warn('Automatic token refresh failed:', error);
        // The error will be handled by the auth slice
      }
    }, 25 * 60 * 1000); // 25 minutes

    return () => clearInterval(refreshInterval);
  }, [dispatch, token, refreshTokenValue]);

  // Show loading spinner while initializing authentication
  if (!isInitialized && isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900">
        <div className="text-center">
          <LoadingSpinner size="lg" />
          <p className="mt-4 text-gray-600 dark:text-gray-400">Initializing application...</p>
        </div>
      </div>
    );
  }

  return <>{children}</>;
};

export default AuthProvider;