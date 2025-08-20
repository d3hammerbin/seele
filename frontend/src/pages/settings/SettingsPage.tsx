import React, { useEffect } from 'react';
import { useDispatch } from 'react-redux';
import { setBreadcrumbs, setPageTitle } from '../../store/slices/uiSlice';
import { Cog6ToothIcon } from '@heroicons/react/24/outline';

const SettingsPage: React.FC = () => {
  const dispatch = useDispatch();

  useEffect(() => {
    dispatch(setPageTitle('Settings'));
    dispatch(setBreadcrumbs([
      { label: 'Dashboard', href: '/dashboard' },
      { label: 'Settings', href: '/settings' }
    ]));
  }, [dispatch]);

  return (
    <div className="space-y-6">
      <div className="bg-white dark:bg-gray-800 shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <div className="flex items-center">
            <Cog6ToothIcon className="h-8 w-8 text-primary-600 dark:text-primary-400 mr-3" />
            <div>
              <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">
                Settings
              </h1>
              <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
                Configure application settings and preferences
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="bg-white dark:bg-gray-800 shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <div className="text-center py-12">
            <Cog6ToothIcon className="mx-auto h-12 w-12 text-gray-400 dark:text-gray-500" />
            <h3 className="mt-2 text-sm font-medium text-gray-900 dark:text-gray-100">
              Application Settings
            </h3>
            <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              This page is under development. Settings configuration will be available soon.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SettingsPage;