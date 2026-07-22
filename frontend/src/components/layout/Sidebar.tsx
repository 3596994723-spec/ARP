import { NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  Home,
  BarChart3,
  FileText,
  AlertTriangle,
  MessageSquare,
  Bot,
  ChevronLeft,
  ChevronRight,
  Sparkles,
  LogOut,
  Building2,
} from 'lucide-react';
import { useUIStore } from '@/stores/useUIStore';
import { useAuthStore } from '@/stores/useAuthStore';
import clsx from 'clsx';

const navItems = [
  { path: '/home', label: '首页', icon: Home },
  { path: '/dashboard', label: '指标看板', icon: BarChart3 },
  { path: '/reports', label: '报告列表', icon: FileText },
  { path: '/conflict', label: '冲突检测', icon: AlertTriangle },
  { path: '/chat', label: '智能对话', icon: MessageSquare },
  { path: '/agent-chat', label: 'TRAE智能体', icon: Bot },
];

function Sidebar() {
  const { sidebarCollapsed, toggleSidebar, closeMobileSidebar } = useUIStore();
  const { user, logout } = useAuthStore();
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    closeMobileSidebar();
    navigate('/login');
  };

  const handleNavClick = () => {
    closeMobileSidebar();
  };

  return (
    <aside
      className={clsx(
        'relative flex flex-col h-full bg-white border-r border-slate-200 transition-all duration-300 ease-in-out shadow-sidebar w-full md:w-auto',
        sidebarCollapsed ? 'md:w-16' : 'md:w-60'
      )}
    >
      {/* Logo */}
      <div className="flex items-center h-16 px-4 border-b border-slate-100 bg-gradient-to-r from-primary-500/5 to-accent-500/5">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center flex-shrink-0 shadow-md">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          {!sidebarCollapsed && (
            <span className="font-bold text-lg bg-gradient-to-r from-primary-600 to-accent-600 bg-clip-text text-transparent whitespace-nowrap">
              审报通
            </span>
          )}
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 py-4 px-2 space-y-1 overflow-y-auto">
        {/* 分组标题 */}
        {!sidebarCollapsed && (
          <div className="px-3 py-2 text-xs font-semibold text-slate-400 uppercase tracking-wider">
            主导航
          </div>
        )}
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = location.pathname.startsWith(item.path);
          return (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={handleNavClick}
              className={clsx(
                'relative flex items-center gap-3 px-3 py-2.5 text-sm font-medium transition-all duration-200 rounded-lg',
                isActive
                  ? 'bg-primary-50 text-primary-700 shadow-sm'
                  : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900 hover:pl-4',
                sidebarCollapsed && 'justify-center px-3'
              )}
              title={sidebarCollapsed ? item.label : undefined}
            >
              {isActive && (
                <span className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-gradient-to-b from-primary-500 to-accent-500 rounded-r-full" />
              )}
              <Icon className={clsx('w-5 h-5 flex-shrink-0', isActive && 'text-primary-600')} />
              {!sidebarCollapsed && <span>{item.label}</span>}
            </NavLink>
          );
        })}
      </nav>

      {/* Collapse button - 内嵌底部式 */}
      <div className="border-t border-slate-200 hidden md:block">
        <button
          onClick={toggleSidebar}
          className={clsx(
            'w-full flex items-center py-2.5 text-sm text-slate-500 hover:text-slate-700 hover:bg-slate-50 transition-all duration-200',
            sidebarCollapsed ? 'justify-center px-2' : 'justify-start px-3 gap-2'
          )}
          title={sidebarCollapsed ? '展开侧边栏' : '收起侧边栏'}
        >
          <div className="transition-transform duration-300">
            {sidebarCollapsed ? (
              <ChevronRight className="w-4 h-4" />
            ) : (
              <ChevronLeft className="w-4 h-4" />
            )}
          </div>
          {!sidebarCollapsed && <span className="text-xs font-medium">收起侧边栏</span>}
        </button>
      </div>

      {/* User section */}
      <div className="border-t border-slate-200 bg-slate-50/50">
        {user ? (
          <div className="p-3">
            <div
              onClick={() => navigate('/profile')}
              className={clsx(
                'flex items-center gap-3 p-2 rounded-lg hover:bg-white transition-colors cursor-pointer border border-transparent hover:border-slate-200',
                sidebarCollapsed && 'justify-center'
              )}
              title={sidebarCollapsed ? '个人中心' : undefined}
            >
              <div className="w-9 h-9 rounded-full bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center flex-shrink-0 shadow-sm">
                <span className="text-white text-sm font-medium">
                  {user.username.charAt(0).toUpperCase()}
                </span>
              </div>
              {!sidebarCollapsed && (
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-slate-800 truncate">{user.nickname || user.username}</p>
                  <p className="text-xs text-slate-500 truncate flex items-center gap-1">
                    <Building2 className="w-3 h-3 inline" />
                    {user.company || '未设置公司'}
                  </p>
                </div>
              )}
            </div>
            {!sidebarCollapsed && (
              <button
                onClick={handleLogout}
                className="w-full mt-2 flex items-center gap-2 px-3 py-2 text-sm text-slate-500 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
              >
                <LogOut className="w-4 h-4" />
                <span>退出登录</span>
              </button>
            )}
          </div>
        ) : (
          <div className="p-3">
            <NavLink
              to="/login"
              className={clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium text-slate-600 hover:bg-white hover:text-slate-900 transition-all border border-transparent hover:border-slate-200',
                sidebarCollapsed && 'justify-center'
              )}
            >
              <LogOut className="w-5 h-5" />
              {!sidebarCollapsed && <span>登录</span>}
            </NavLink>
          </div>
        )}
      </div>
    </aside>
  );
}

export default Sidebar;
