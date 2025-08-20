import React, { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import type { RootState, AppDispatch } from '../../store';
import { setBreadcrumbs, setPageTitle } from '../../store/slices/uiSlice';
import { fetchServers } from '../../store/slices/serverSlice';
import { fetchResources } from '../../store/slices/resourceSlice';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import {
  ServerIcon,
  CpuChipIcon,
  CircleStackIcon,
  ExclamationTriangleIcon,
  CheckCircleIcon,
  ClockIcon,
} from '@heroicons/react/24/outline';
import { clsx } from 'clsx';

interface StatCardProps {
  title: string;
  value: string | number;
  change?: string;
  changeType?: 'increase' | 'decrease' | 'neutral';
  icon: React.ComponentType<{ className?: string }>;
  color: 'blue' | 'green' | 'yellow' | 'red' | 'purple';
}

const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  change,
  changeType,
  icon: Icon,
  color,
}) => {
  const colorClasses = {
    blue: 'bg-blue-500 dark:bg-blue-600',
    green: 'bg-green-500 dark:bg-green-600',
    yellow: 'bg-yellow-500 dark:bg-yellow-600',
    red: 'bg-red-500 dark:bg-red-600',
    purple: 'bg-purple-500 dark:bg-purple-600',
  };

  const changeColorClasses = {
    increase: 'text-green-600 dark:text-green-400',
    decrease: 'text-red-600 dark:text-red-400',
    neutral: 'text-gray-600 dark:text-gray-400',
  };

  return (
    <div className="bg-white dark:bg-gray-800 overflow-hidden shadow rounded-lg">
      <div className="p-5">
        <div className="flex items-center">
          <div className="flex-shrink-0">
            <div className={clsx('p-3 rounded-md', colorClasses[color])}>
              <Icon className="h-6 w-6 text-white" aria-hidden="true" />
            </div>
          </div>
          <div className="ml-5 w-0 flex-1">
            <dl>
              <dt className="text-sm font-medium text-gray-500 dark:text-gray-400 truncate">
                {title}
              </dt>
              <dd className="text-lg font-medium text-gray-900 dark:text-gray-100">
                {value}
              </dd>
            </dl>
          </div>
        </div>
        {change && changeType && (
          <div className="mt-4">
            <div className={clsx('text-sm', changeColorClasses[changeType])}>
              {change}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

interface RecentActivityItem {
  id: string;
  type: 'server' | 'resource' | 'alert';
  title: string;
  description: string;
  timestamp: string;
  status: 'success' | 'warning' | 'error' | 'info';
}

const RecentActivity: React.FC<{ activities: RecentActivityItem[] }> = ({ activities }) => {
  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'success':
        return <CheckCircleIcon className="h-5 w-5 text-green-500" />;
      case 'warning':
        return <ExclamationTriangleIcon className="h-5 w-5 text-yellow-500" />;
      case 'error':
        return <ExclamationTriangleIcon className="h-5 w-5 text-red-500" />;
      default:
        return <ClockIcon className="h-5 w-5 text-blue-500" />;
    }
  };

  return (
    <div className="bg-white dark:bg-gray-800 shadow rounded-lg">
      <div className="px-4 py-5 sm:p-6">
        <h3 className="text-lg leading-6 font-medium text-gray-900 dark:text-gray-100">
          Recent Activity
        </h3>
        <div className="mt-6 flow-root">
          <ul role="list" className="-mb-8">
            {activities.map((activity, activityIdx) => (
              <li key={activity.id}>
                <div className="relative pb-8">
                  {activityIdx !== activities.length - 1 ? (
                    <span
                      className="absolute top-4 left-4 -ml-px h-full w-0.5 bg-gray-200 dark:bg-gray-700"
                      aria-hidden="true"
                    />
                  ) : null}
                  <div className="relative flex space-x-3">
                    <div className="flex h-8 w-8 items-center justify-center">
                      {getStatusIcon(activity.status)}
                    </div>
                    <div className="flex min-w-0 flex-1 justify-between space-x-4 pt-1.5">
                      <div>
                        <p className="text-sm text-gray-900 dark:text-gray-100">
                          {activity.title}
                        </p>
                        <p className="text-sm text-gray-500 dark:text-gray-400">
                          {activity.description}
                        </p>
                      </div>
                      <div className="whitespace-nowrap text-right text-sm text-gray-500 dark:text-gray-400">
                        {activity.timestamp}
                      </div>
                    </div>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
};

const DashboardPage: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const { servers, isLoading: serversLoading } = useSelector((state: RootState) => state.servers);
  const { resources, isLoading: resourcesLoading } = useSelector((state: RootState) => state.resources);
  const { user } = useSelector((state: RootState) => state.auth);

  useEffect(() => {
    dispatch(setPageTitle('Dashboard'));
    dispatch(setBreadcrumbs([{ label: 'Dashboard', href: '/dashboard' }]));
    
    // Fetch initial data
    dispatch(fetchServers({ page: 1, pageSize: 10 }));
    dispatch(fetchResources({ page: 1, pageSize: 10 }));
  }, [dispatch]);

  // Calculate statistics
  const totalServers = servers.length;
  const onlineServers = servers.filter((s: any) => s.status === 'online').length;
  const totalResources = resources.length;
  const healthyResources = resources.filter((r: any) => r.status === 'healthy').length;
  const alertsCount = resources.filter((r: any) => r.status === 'critical' || r.status === 'warning').length;

  // Mock recent activities
  const recentActivities: RecentActivityItem[] = [
    {
      id: '1',
      type: 'server',
      title: 'Server web-01 came online',
      description: 'Connection restored successfully',
      timestamp: '2 minutes ago',
      status: 'success',
    },
    {
      id: '2',
      type: 'alert',
      title: 'High CPU usage detected',
      description: 'Database server CPU at 85%',
      timestamp: '5 minutes ago',
      status: 'warning',
    },
    {
      id: '3',
      type: 'resource',
      title: 'Disk space alert resolved',
      description: 'Storage cleanup completed',
      timestamp: '10 minutes ago',
      status: 'success',
    },
    {
      id: '4',
      type: 'server',
      title: 'New server added',
      description: 'api-03 successfully configured',
      timestamp: '1 hour ago',
      status: 'info',
    },
  ];

  if (serversLoading || resourcesLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Welcome message */}
      <div className="bg-white dark:bg-gray-800 shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">
            Welcome back, {user?.full_name || user?.username}!
          </h1>
          <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
            Here's what's happening with your infrastructure today.
          </p>
        </div>
      </div>

      {/* Statistics */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Total Servers"
          value={totalServers}
          change={`${onlineServers} online`}
          changeType="neutral"
          icon={ServerIcon}
          color="blue"
        />
        <StatCard
          title="Online Servers"
          value={onlineServers}
          change={`${Math.round((onlineServers / totalServers) * 100) || 0}% uptime`}
          changeType={onlineServers === totalServers ? 'increase' : 'decrease'}
          icon={CheckCircleIcon}
          color="green"
        />
        <StatCard
          title="Resources"
          value={totalResources}
          change={`${healthyResources} healthy`}
          changeType="neutral"
          icon={CpuChipIcon}
          color="purple"
        />
        <StatCard
          title="Active Alerts"
          value={alertsCount}
          change={alertsCount > 0 ? 'Needs attention' : 'All clear'}
          changeType={alertsCount > 0 ? 'decrease' : 'increase'}
          icon={ExclamationTriangleIcon}
          color={alertsCount > 0 ? 'red' : 'green'}
        />
      </div>

      {/* Main content grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Recent Activity */}
        <RecentActivity activities={recentActivities} />

        {/* Quick Actions */}
        <div className="bg-white dark:bg-gray-800 shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <h3 className="text-lg leading-6 font-medium text-gray-900 dark:text-gray-100">
              Quick Actions
            </h3>
            <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
              <button className="btn btn-primary">
                <ServerIcon className="h-5 w-5 mr-2" />
                Add Server
              </button>
              <button className="btn btn-secondary">
                <CpuChipIcon className="h-5 w-5 mr-2" />
                Monitor Resource
              </button>
              <button className="btn btn-secondary">
                <CircleStackIcon className="h-5 w-5 mr-2" />
                View Reports
              </button>
              <button className="btn btn-secondary">
                <ExclamationTriangleIcon className="h-5 w-5 mr-2" />
                Check Alerts
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;