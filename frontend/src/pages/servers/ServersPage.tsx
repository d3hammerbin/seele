import React, { useEffect } from 'react';
import { useDispatch } from 'react-redux';
import { setBreadcrumbs, setPageTitle } from '../../store/slices/uiSlice';
import { ServerIcon } from '@heroicons/react/24/outline';

const ServersPage: React.FC = () => {
  const dispatch = useDispatch();

  useEffect(() => {
    dispatch(setPageTitle('Servers'));
    dispatch(setBreadcrumbs([
      { label: 'Dashboard', href: '/dashboard' },
      { label: 'Servers', href: '/servers' }
    ]));
  }, [dispatch]);

  return (
    <div className="space-y-6">
      <div className="bg-white dark:bg-gray-800 shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <div className="flex items-center">
            <ServerIcon className="h-8 w-8 text-primary-600 dark:text-primary-400 mr-3" />
            <div>
              <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">
                Servers
              </h1>
              <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
                Manage and monitor your server infrastructure
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="bg-white dark:bg-gray-800 shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <div className="text-center py-12">
            <ServerIcon className="mx-auto h-12 w-12 text-gray-400 dark:text-gray-500" />
            <h3 className="mt-2 text-sm font-medium text-gray-900 dark:text-gray-100">
              Server Management
            </h3>
            <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              This page is under development. Server management features will be available soon.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ServersPage;