import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';
import clsx from 'clsx';
import { X } from 'lucide-react';
import { useUIStore } from '@/stores/useUIStore';

function AppLayout() {
  const { mobileSidebarOpen, closeMobileSidebar } = useUIStore();

  return (
    <div className="flex h-screen w-full bg-slate-50 overflow-hidden">
      {/* 桌面端侧边栏 */}
      <div className="hidden md:block h-full">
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
            'fixed top-0 left-0 z-50 h-full bg-white shadow-2xl transition-transform duration-300 ease-out md:hidden',
            mobileSidebarOpen ? 'translate-x-0' : '-translate-x-full'
          )}
        >
          <div className="relative">
            <button
              onClick={closeMobileSidebar}
              className="absolute top-4 right-4 z-10 p-1.5 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
            <Sidebar />
          </div>
        </div>
      </>

      {/* 主内容区 */}
      <main className="flex-1 flex flex-col overflow-hidden">
        <Outlet />
      </main>
    </div>
  );
}

export default AppLayout;
