import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { useSelector, useDispatch } from 'react-redux';
import type { RootState } from '../../store';
import { toggleSidebar } from '../../store/slices/uiSlice';
import { clsx } from 'clsx';
import {
  HomeIcon,
  ServerIcon,
  CpuChipIcon,
  ExclamationTriangleIcon,
  DocumentChartBarIcon,
  Cog6ToothIcon,
  ChevronLeftIcon,
  ChevronRightIcon,
} from '@heroicons/react/24/outline';

interface NavigationItem {
  name: string;
  href: string;
  icon: React.ComponentType<React.SVGProps<SVGSVGElement>>;
  badge?: number;
  permissions?: string[];
}

const navigation: NavigationItem[] = [
  { name: 'Dashboard', href: '/dashboard', icon: HomeIcon },
  { name: 'Servers', href: '/servers', icon: ServerIcon },
  { name: 'Resources', href: '/resources', icon: CpuChipIcon },
  { name: 'Alerts', href: '/alerts', icon: ExclamationTriangleIcon },
  { name: 'Reports', href: '/reports', icon: DocumentChartBarIcon },
  { name: 'Settings', href: '/settings', icon: Cog6ToothIcon, permissions: ['admin'] },
];

const Sidebar: React.FC = () => {
  const dispatch = useDispatch();
  const location = useLocation();
  const { sidebarOpen } = useSelector((state: RootState) => state.ui as { sidebarOpen: boolean });
  const { user } = useSelector((state: RootState) => state.auth);

  const handleToggleSidebar = () => {
    dispatch(toggleSidebar());
  };

  const hasPermission = (permissions?: string[]) => {
    if (!permissions || permissions.length === 0) return true;
    if (!user?.permissions) return false;
    return permissions.some(permission => user.permissions!.includes(permission));
  };

  const filteredNavigation = navigation.filter(item => hasPermission(item.permissions));

  return (
    <>
      {/* Desktop sidebar */}
      <div className={clsx(
        'hidden lg:fixed lg:inset-y-0 lg:z-50 lg:flex lg:flex-col transition-all duration-300 ease-in-out',
        sidebarOpen ? 'lg:w-64' : 'lg:w-16'
      )}>
        <div className="flex grow flex-col gap-y-5 overflow-y-auto bg-white dark:bg-gray-800 border-r border-gray-200 dark:border-gray-700">
          {/* Logo */}
          <div className="flex h-16 shrink-0 items-center px-4">
            <div className="flex items-center">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-600">
                <ServerIcon className="h-5 w-5 text-white" />
              </div>
              {sidebarOpen && (
                <span className="ml-3 text-xl font-bold text-gray-900 dark:text-white">
                  Seele
                </span>
              )}
            </div>
          </div>
          
          {/* Navigation */}
          <nav className="flex flex-1 flex-col px-4 pb-4">
            <ul role="list" className="flex flex-1 flex-col gap-y-7">
              <li>
                <ul role="list" className="-mx-2 space-y-1">
                  {filteredNavigation.map((item) => {
                    const isActive = location.pathname === item.href || 
                      (item.href !== '/dashboard' && location.pathname.startsWith(item.href));
                    
                    return (
                      <li key={item.name}>
                        <NavLink
                          to={item.href}
                          className={clsx(
                            'group flex gap-x-3 rounded-md p-2 text-sm leading-6 font-semibold transition-colors duration-200',
                            isActive
                              ? 'bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                              : 'text-gray-700 dark:text-gray-300 hover:text-primary-700 dark:hover:text-primary-300 hover:bg-gray-50 dark:hover:bg-gray-700'
                          )}
                          title={!sidebarOpen ? item.name : undefined}
                        >
                          <item.icon
                            className={clsx(
                              'h-6 w-6 shrink-0',
                              isActive
                                ? 'text-primary-700 dark:text-primary-300'
                                : 'text-gray-400 dark:text-gray-500 group-hover:text-primary-700 dark:group-hover:text-primary-300'
                            )}
                          />
                          {sidebarOpen && (
                            <>
                              <span className="truncate">{item.name}</span>
                              {item.badge && item.badge > 0 && (
                                <span className="ml-auto inline-flex items-center justify-center px-2 py-1 text-xs font-bold leading-none text-white bg-red-600 rounded-full">
                                  {item.badge > 99 ? '99+' : item.badge}
                                </span>
                              )}
                            </>
                          )}
                        </NavLink>
                      </li>
                    );
                  })}
                </ul>
              </li>
              
              {/* Sidebar toggle button */}
              <li className="mt-auto">
                <button
                  onClick={handleToggleSidebar}
                  className={clsx(
                    'group flex w-full gap-x-3 rounded-md p-2 text-sm leading-6 font-semibold text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700 hover:text-primary-700 dark:hover:text-primary-300 transition-colors duration-200',
                    !sidebarOpen && 'justify-center'
                  )}
                  title={sidebarOpen ? 'Collapse sidebar' : 'Expand sidebar'}
                >
                  {sidebarOpen ? (
                    <ChevronLeftIcon className="h-6 w-6 shrink-0" />
                  ) : (
                    <ChevronRightIcon className="h-6 w-6 shrink-0" />
                  )}
                  {sidebarOpen && <span>Collapse</span>}
                </button>
              </li>
            </ul>
          </nav>
        </div>
      </div>

      {/* Mobile sidebar */}
      <div className={clsx(
        'lg:hidden fixed inset-0 z-50 transition-transform duration-300 ease-in-out',
        sidebarOpen ? 'translate-x-0' : '-translate-x-full'
      )}>
        {/* Overlay */}
        <div 
          className="fixed inset-0 bg-gray-600 bg-opacity-75"
          onClick={handleToggleSidebar}
        />
        
        {/* Sidebar panel */}
        <div className="relative flex w-full max-w-xs flex-1 flex-col bg-white dark:bg-gray-800">
          <div className="absolute top-0 right-0 -mr-12 pt-2">
            <button
              type="button"
              className="ml-1 flex h-10 w-10 items-center justify-center rounded-full focus:outline-none focus:ring-2 focus:ring-inset focus:ring-white"
              onClick={handleToggleSidebar}
            >
              <span className="sr-only">Close sidebar</span>
              <ChevronLeftIcon className="h-6 w-6 text-white" aria-hidden="true" />
            </button>
          </div>
          
          <div className="flex grow flex-col gap-y-5 overflow-y-auto border-r border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 px-6 pb-4">
            {/* Logo */}
            <div className="flex h-16 shrink-0 items-center">
              <div className="flex items-center">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-600">
                  <ServerIcon className="h-5 w-5 text-white" />
                </div>
                <span className="ml-3 text-xl font-bold text-gray-900 dark:text-white">
                  Seele
                </span>
              </div>
            </div>
            
            {/* Navigation */}
            <nav className="flex flex-1 flex-col">
              <ul role="list" className="flex flex-1 flex-col gap-y-7">
                <li>
                  <ul role="list" className="-mx-2 space-y-1">
                    {filteredNavigation.map((item) => {
                      const isActive = location.pathname === item.href || 
                        (item.href !== '/dashboard' && location.pathname.startsWith(item.href));
                      
                      return (
                        <li key={item.name}>
                          <NavLink
                            to={item.href}
                            onClick={handleToggleSidebar}
                            className={clsx(
                              'group flex gap-x-3 rounded-md p-2 text-sm leading-6 font-semibold transition-colors duration-200',
                              isActive
                                ? 'bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                                : 'text-gray-700 dark:text-gray-300 hover:text-primary-700 dark:hover:text-primary-300 hover:bg-gray-50 dark:hover:bg-gray-700'
                            )}
                          >
                            <item.icon
                              className={clsx(
                                'h-6 w-6 shrink-0',
                                isActive
                                  ? 'text-primary-700 dark:text-primary-300'
                                  : 'text-gray-400 dark:text-gray-500 group-hover:text-primary-700 dark:group-hover:text-primary-300'
                              )}
                            />
                            <span className="truncate">{item.name}</span>
                            {item.badge && item.badge > 0 && (
                              <span className="ml-auto inline-flex items-center justify-center px-2 py-1 text-xs font-bold leading-none text-white bg-red-600 rounded-full">
                                {item.badge > 99 ? '99+' : item.badge}
                              </span>
                            )}
                          </NavLink>
                        </li>
                      );
                    })}
                  </ul>
                </li>
              </ul>
            </nav>
          </div>
        </div>
      </div>
    </>
  );
};

export default Sidebar;