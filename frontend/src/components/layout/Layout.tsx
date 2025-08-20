import React from 'react';
import { Outlet } from 'react-router-dom';
import { useSelector } from 'react-redux';
import type { RootState } from '../../store';
import Sidebar from './Sidebar';
import Header from './Header';
import Breadcrumbs from './Breadcrumbs';
import { clsx } from 'clsx';

const Layout: React.FC = () => {
  const { sidebarOpen } = useSelector((state: RootState) => state.ui as { sidebarOpen: boolean });

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      {/* Sidebar */}
      <Sidebar />
      
      {/* Main content */}
      <div className={clsx(
        'transition-all duration-300 ease-in-out',
        sidebarOpen ? 'lg:pl-64' : 'lg:pl-16'
      )}>
        {/* Header */}
        <Header />
        
        {/* Page content */}
        <main className="py-6">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            {/* Breadcrumbs */}
            <Breadcrumbs />
            
            {/* Page content */}
            <div className="mt-6">
              <Outlet />
            </div>
          </div>
        </main>
      </div>
      
      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div 
          className="fixed inset-0 z-40 bg-gray-600 bg-opacity-75 lg:hidden"
          onClick={() => {
            // This will be handled by the sidebar component
          }}
        />
      )}
    </div>
  );
};

export { Layout };
export default Layout;