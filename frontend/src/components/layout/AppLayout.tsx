import { useEffect } from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';
import clsx from 'clsx';
import { X } from 'lucide-react';
import { useUIStore } from '@/stores/useUIStore';
import { useSystemStore } from '@/stores/useSystemStore';
import { OnboardingProvider } from '@/components/onboarding';

function AppLayout() {
  const { mobileSidebarOpen, closeMobileSidebar, sidebarCollapsed, setSidebarCollapsed } = useUIStore();
  const { fetchConfig, loaded } = useSystemStore();

  useEffect(() => {
    if (!loaded) {
      fetchConfig();
    }
  }, [loaded, fetchConfig]);

  useEffect(() => {
    const handleResize = () => {
      if (window.innerWidth < 768 && !sidebarCollapsed) {
        setSidebarCollapsed(true);
      }
    };

    handleResize();
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [sidebarCollapsed, setSidebarCollapsed]);

  return (
    <div className="flex h-screen w-full bg-slate-50 overflow-hidden overflow-x-hidden">
      {/* 桌面端侧边栏 */}
      <div className="hidden md:block h-full flex-shrink-0">
        <Sidebar />
      </div>

      {/* 移动端侧边栏抽屉 */}
      <>
        <div
          className={clsx(
            'fixed inset-0 z-40 bg-slate-900/50 backdrop-blur-sm transition-opacity duration-300 md:hidden',
            mobileSidebarOpen ? 'opacity-100' : 'opacity-0 pointer-events-none'
          )}
          onClick={closeMobileSidebar}
        />
        <div
          className={clsx(
            'fixed top-0 left-0 z-50 h-full w-70 max-w-[85vw] bg-white/95 backdrop-blur-md shadow-2xl transition-transform duration-300 ease-out md:hidden',
            mobileSidebarOpen ? 'translate-x-0' : '-translate-x-full'
          )}
        >
          <div className="relative h-full">
            <button
              onClick={closeMobileSidebar}
              className="absolute top-4 right-4 z-10 p-2 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors min-w-11 min-h-11 flex items-center justify-center"
            >
              <X className="w-5 h-5" />
            </button>
            <Sidebar />
          </div>
        </div>
      </>

      {/* 主内容区 */}
      <main className="flex-1 overflow-y-auto overflow-x-hidden min-w-0 w-full">
        <OnboardingProvider>
          <Outlet />
        </OnboardingProvider>
      </main>
    </div>
  );
}

export default AppLayout;
