import { useEffect } from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';
import clsx from 'clsx';
import { X, CheckCircle2, AlertCircle, Info, AlertTriangle } from 'lucide-react';
import { useUIStore } from '@/stores/useUIStore';
import type { ToastType } from '@/stores/useUIStore';
import { useSystemStore } from '@/stores/useSystemStore';
import { OnboardingProvider } from '@/components/onboarding';

const toastIconMap: Record<ToastType, React.ElementType> = {
  success: CheckCircle2,
  error: AlertCircle,
  info: Info,
  warning: AlertTriangle,
};

const toastColorMap: Record<ToastType, string> = {
  success: 'bg-emerald-500 text-white',
  error: 'bg-red-500 text-white',
  info: 'bg-slate-800 text-white',
  warning: 'bg-amber-500 text-white',
};

function AppLayout() {
  const { mobileSidebarOpen, closeMobileSidebar, sidebarCollapsed, setSidebarCollapsed, toast, showToast, clearToast } = useUIStore();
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

  // 监听自定义 toast 事件（来自 export.ts 等工具函数）
  useEffect(() => {
    const handler = (e: Event) => {
      const { message, type } = (e as CustomEvent).detail || {};
      if (message) showToast(message, type || 'success');
    };
    window.addEventListener('toast', handler);
    return () => window.removeEventListener('toast', handler);
  }, [showToast]);

  const ToastIcon = toast ? toastIconMap[toast.type] : null;

  return (
    <OnboardingProvider>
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
          <Outlet />
        </main>

        {/* Toast 通知 */}
        {toast && ToastIcon && (
          <div className="fixed bottom-6 right-6 z-50 animate-slide-up">
            <div
              className={clsx(
                'px-4 py-3 rounded-lg shadow-lg text-sm font-medium flex items-center gap-2 cursor-pointer',
                toastColorMap[toast.type]
              )}
              onClick={clearToast}
            >
              <ToastIcon className="w-4 h-4 flex-shrink-0" />
              <span>{toast.message}</span>
            </div>
          </div>
        )}
      </div>
    </OnboardingProvider>
  );
}

export default AppLayout;
