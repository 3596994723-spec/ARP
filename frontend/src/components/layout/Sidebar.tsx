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
  Info,
} from 'lucide-react';
import { useUIStore } from '@/stores/useUIStore';
import { useAuthStore } from '@/stores/useAuthStore';
import clsx from 'clsx';
import { useState } from 'react';
import AboutModal from '@/components/common/AboutModal';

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
  const [aboutOpen, setAboutOpen] = useState(false);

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
        'relative flex flex-col h-full bg-white/95 backdrop-blur-sm border-r border-slate-200/70 transition-all duration-300 ease-in-out shadow-sidebar w-full',
        sidebarCollapsed ? 'md:w-16' : 'md:w-70'
      )}
    >
      {/* Logo */}
      <div className="flex items-center h-16 px-6 border-b border-slate-200/60 bg-gradient-to-r from-primary-500/5 to-accent-500/5">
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
      <nav className="flex-1 py-6 px-4 space-y-1.5 overflow-y-auto scrollbar-thin">
        {/* 分组标题 */}
        {!sidebarCollapsed && (
          <div className="px-5 pt-1 pb-2.5 text-xs font-semibold text-slate-400 uppercase tracking-wider">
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
                'relative flex items-center gap-4 px-5 py-3.5 text-sm font-medium transition-all duration-200 rounded-xl group',
                isActive
                  ? 'bg-primary-50 text-primary-700 shadow-inner-soft'
                  : 'text-slate-600 hover:bg-slate-100/60 hover:text-slate-900',
                sidebarCollapsed && 'justify-center px-2.5'
              )}
              title={sidebarCollapsed ? item.label : undefined}
            >
              {isActive && (
                <span className="absolute left-0 top-1/2 -translate-y-1/2 w-2 h-8 bg-gradient-to-b from-primary-500 to-accent-500 rounded-r-full shadow-sm shadow-primary-500/30" />
              )}
              <Icon className={clsx('w-5 h-5 flex-shrink-0 transition-colors', isActive ? 'text-primary-600' : 'text-slate-500 group-hover:text-slate-700')} />
              {!sidebarCollapsed && <span>{item.label}</span>}
            </NavLink>
          );
        })}
      </nav>

      {/* Collapse button - 内嵌底部式 */}
      <div className="border-t border-slate-200/60 hidden md:block">
        <button
          onClick={toggleSidebar}
          className={clsx(
            'w-full flex items-center py-3.5 text-sm text-slate-500 hover:text-slate-700 hover:bg-slate-100/60 transition-all duration-200',
            sidebarCollapsed ? 'justify-center px-2' : 'justify-start px-5 gap-3'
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

      {/* 关于入口 */}
      <div className="border-t border-slate-200/60">
        <button
          onClick={() => {
            setAboutOpen(true);
            closeMobileSidebar();
          }}
          className={clsx(
            'w-full flex items-center py-3 text-xs text-slate-400 hover:text-slate-600 hover:bg-slate-50/60 transition-all duration-200',
            sidebarCollapsed ? 'justify-center px-2' : 'justify-start px-5 gap-3'
          )}
          title={sidebarCollapsed ? '关于审报通' : undefined}
        >
          <Info className="w-4 h-4 flex-shrink-0" />
          {!sidebarCollapsed && (
            <div className="flex items-center gap-2">
              <span>关于审报通</span>
              <span className="px-1.5 py-0.5 rounded bg-primary-50 text-primary-500 text-[10px] font-medium">
                TRAE
              </span>
            </div>
          )}
        </button>
      </div>

      {/* User section */}
      <div className="border-t border-slate-200/60 bg-gradient-to-t from-slate-50/80 to-transparent">
        {user ? (
          <div className="p-4">
            <div
              onClick={() => navigate('/profile')}
              className={clsx(
                'flex items-center gap-3.5 p-3 rounded-xl hover:bg-white transition-all cursor-pointer border border-transparent hover:border-slate-200/70 hover:shadow-sm',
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
                className="w-full mt-2.5 flex items-center gap-3 px-4 py-2.5 text-sm text-slate-500 hover:text-red-600 hover:bg-red-50 rounded-xl transition-colors"
              >
                <LogOut className="w-4 h-4" />
                <span>退出登录</span>
              </button>
            )}
          </div>
        ) : (
          <div className="p-4">
            <NavLink
              to="/login"
              className={clsx(
                'flex items-center gap-4 px-5 py-3.5 rounded-xl text-sm font-medium text-slate-600 hover:bg-slate-100/60 hover:text-slate-900 transition-all border border-transparent hover:border-slate-200/70',
                sidebarCollapsed && 'justify-center px-2.5'
              )}
            >
              <LogOut className="w-5 h-5" />
              {!sidebarCollapsed && <span>登录</span>}
            </NavLink>
          </div>
        )}
      </div>

      {/* 关于模态框 */}
      <AboutModal open={aboutOpen} onClose={() => setAboutOpen(false)} />
    </aside>
  );
}

export default Sidebar;
