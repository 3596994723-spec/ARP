import { useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { MessageSquare, FileText, AlertTriangle, Home, User, Plus } from 'lucide-react';
import clsx from 'clsx';

interface MobileBottomNavProps {
  onNewChat?: () => void;
}

function MobileBottomNav({ onNewChat }: MobileBottomNavProps) {
  const location = useLocation();
  const [isFloatingVisible, setIsFloatingVisible] = useState(true);

  const navItems = [
    { path: '/dashboard', icon: Home, label: '首页' },
    { path: '/chat', icon: MessageSquare, label: '对话' },
    { path: '/reports', icon: FileText, label: '报告' },
    { path: '/conflict', icon: AlertTriangle, label: '冲突' },
    { path: '/profile', icon: User, label: '我的' },
  ];

  const isActive = (path: string) => {
    return location.pathname.startsWith(path);
  };

  return (
    <>
      {/* 底部导航栏 - 仅移动端显示 */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 z-30 bg-white/95 backdrop-blur-md border-t border-slate-200">
        <div className="flex items-center justify-around px-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = isActive(item.path);
            return (
              <NavLink
                key={item.path}
                to={item.path}
                className={clsx(
                  'flex flex-col items-center justify-center py-1.5 px-2 min-w-0 flex-1 transition-colors',
                  active ? 'text-primary-600' : 'text-slate-400'
                )}
              >
                <Icon className={clsx('w-5 h-5 mb-0.5', active && 'scale-110')} />
                <span className="text-[10px] font-medium">{item.label}</span>
              </NavLink>
            );
          })}
        </div>
        {/* iOS 安全区域 */}
        <div className="h-[env(safe-area-inset-bottom,0)]" />
      </nav>

      {/* 浮动新建按钮 - 对话页专用 */}
      {isActive('/chat') && onNewChat && isFloatingVisible && (
        <button
          onClick={onNewChat}
          className="md:hidden fixed right-4 bottom-20 z-40 w-12 h-12 rounded-full bg-primary-500 text-white shadow-lg shadow-primary-500/30 flex items-center justify-center active:scale-95 transition-transform"
          style={{ bottom: 'calc(5rem + env(safe-area-inset-bottom,0px))' }}
        >
          <Plus className="w-5 h-5" />
        </button>
      )}
    </>
  );
}

export default MobileBottomNav;
