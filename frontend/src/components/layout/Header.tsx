import { Menu, ArrowLeft, ChevronRight } from 'lucide-react';
import { useNavigate, useLocation } from 'react-router-dom';
import Breadcrumb from './Breadcrumb';
import { useUIStore } from '@/stores/useUIStore';
import GlobalSearch from '@/components/search/GlobalSearch';
import { useState, useEffect } from 'react';

interface HeaderProps {
  title?: string;
  subtitle?: string;
  actions?: React.ReactNode;
  showMenuButton?: boolean;
  onBack?: () => void;
}

function Header({ title, subtitle, actions, showMenuButton = true, onBack }: HeaderProps) {
  const { openMobileSidebar } = useUIStore();
  const navigate = useNavigate();
  const location = useLocation();
  const [scrolled, setScrolled] = useState(false);

  // 监听滚动，添加阴影效果
  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 0);
    };
    const mainElement = document.querySelector('main');
    if (mainElement) {
      mainElement.addEventListener('scroll', handleScroll);
      return () => mainElement.removeEventListener('scroll', handleScroll);
    }
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  // 获取当前页面对应的面包屑标签（移动端简化显示）
  const getMobilePageLabel = () => {
    const pathname = location.pathname;
    if (pathname === '/home') return '首页';
    if (pathname.startsWith('/dashboard')) return '指标看板';
    if (pathname.startsWith('/conflict')) return '冲突检测';
    if (pathname.startsWith('/chat')) return '智能对话';
    if (pathname === '/reports') return '报告列表';
    if (pathname.match(/^\/reports\/[^/]+$/)) return '财务分析报告';
    if (pathname.match(/^\/reports\/[^/]+\/risk$/)) return '风险分析报告';
    return '';
  };

  const mobilePageLabel = getMobilePageLabel();

  return (
    <header
      className={`bg-white/80 backdrop-blur-md border-b border-slate-200 sticky top-0 z-30 transition-shadow duration-200 ${
        scrolled ? 'shadow-sm' : ''
      }`}
    >
      <div className="px-3 sm:px-4 md:px-6 py-2.5 sm:py-3 md:py-4">
        <div className="flex items-center justify-between gap-2">
          {/* 左侧：菜单按钮 + 标题/面包屑 */}
          <div className="flex items-center gap-2 min-w-0 flex-1">
            {showMenuButton && (
              <button
                onClick={openMobileSidebar}
                className="p-2 -ml-1.5 sm:-ml-2 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100 transition-colors md:hidden flex-shrink-0 min-w-10 min-h-10 flex items-center justify-center active:scale-95"
                aria-label="打开菜单"
              >
                <Menu className="w-5 h-5" />
              </button>
            )}
            {onBack && (
              <button
                onClick={onBack}
                className="p-2 -ml-1.5 sm:-ml-2 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100 transition-colors flex-shrink-0 min-w-10 min-h-10 flex items-center justify-center active:scale-95"
                title="返回"
                aria-label="返回"
              >
                <ArrowLeft className="w-5 h-5" />
              </button>
            )}

            <div className="min-w-0 flex-1">
              {/* 标题区域 */}
              {title && (
                <h1 className="text-base sm:text-lg md:text-xl font-semibold text-slate-900 truncate">
                  {title}
                </h1>
              )}

              {/* 副标题或面包屑 */}
              {subtitle ? (
                <p className="text-xs text-slate-500 truncate mt-0.5">{subtitle}</p>
              ) : (
                <div className="mt-0.5">
                  {/* 桌面端：完整面包屑 */}
                  <div className="hidden sm:block">
                    <Breadcrumb />
                  </div>
                  {/* 移动端：简化面包屑（首页 > 当前页） */}
                  <div className="sm:hidden flex items-center gap-1 text-xs text-slate-400">
                    <button
                      onClick={() => navigate('/home')}
                      className="hover:text-primary-600 transition-colors"
                    >
                      首页
                    </button>
                    {mobilePageLabel && (
                      <>
                        <ChevronRight className="w-3 h-3 flex-shrink-0" />
                        <span className="text-slate-600 font-medium truncate">
                          {mobilePageLabel}
                        </span>
                      </>
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* 右侧：操作按钮 */}
          <div className="flex items-center gap-1 sm:gap-2 md:gap-3 flex-shrink-0">
            <div className="hidden sm:block">
              <GlobalSearch />
            </div>
            {/* 移动端搜索按钮 */}
            <button
              onClick={() => {
                const searchInput = document.querySelector('[data-global-search-input]') as HTMLInputElement;
                if (searchInput) {
                  searchInput.focus();
                }
              }}
              className="sm:hidden p-2 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100 transition-colors min-w-10 min-h-10 flex items-center justify-center active:scale-95"
              aria-label="搜索"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                width="20"
                height="20"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <circle cx="11" cy="11" r="8" />
                <path d="m21 21-4.3-4.3" />
              </svg>
            </button>
            {actions && (
              <div className="flex items-center gap-1 sm:gap-2">
                {actions}
              </div>
            )}
          </div>
        </div>

        {/* 移动端搜索框（展开时显示） */}
        <div className="sm:hidden mt-2 hidden" data-mobile-search>
          <GlobalSearch />
        </div>
      </div>
    </header>
  );
}

export default Header;
