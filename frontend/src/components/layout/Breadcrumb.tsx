import { useLocation, Link } from 'react-router-dom';
import { ChevronRight, Home } from 'lucide-react';

interface BreadcrumbItem {
  label: string;
  path?: string;
}

function Breadcrumb() {
  const location = useLocation();
  const pathname = location.pathname;

  // 根据路径动态生成面包屑
  const getBreadcrumbItems = (): BreadcrumbItem[] => {
    // 首页
    if (pathname === '/home') return [{ label: '首页' }];

    // 指标看板
    if (pathname.startsWith('/dashboard')) return [{ label: '指标看板' }];

    // 冲突检测
    if (pathname.startsWith('/conflict')) return [{ label: '冲突检测' }];

    // 智能对话
    if (pathname.startsWith('/chat')) return [{ label: '智能对话' }];

    // 报告列表
    if (pathname === '/reports') return [{ label: '报告列表' }];

    // 报告详情 - 财务分析
    if (pathname.match(/^\/reports\/[^/]+$/)) {
      return [
        { label: '报告列表', path: '/reports' },
        { label: '财务分析报告' },
      ];
    }

    // 报告详情 - 风险分析
    if (pathname.match(/^\/reports\/[^/]+\/risk$/)) {
      return [
        { label: '报告列表', path: '/reports?type=risk' },
        { label: '风险分析报告' },
      ];
    }

    // 默认：报告列表
    if (pathname.startsWith('/reports')) {
      return [
        { label: '报告列表', path: '/reports' },
        { label: '报告详情' },
      ];
    }

    return [];
  };

  const items = getBreadcrumbItems();

  if (items.length === 0) return null;

  return (
    <nav
      className="flex items-center gap-1 text-sm text-slate-500"
      aria-label="面包屑导航"
    >
      <Link
        to="/home"
        className="flex items-center gap-1 hover:text-primary-600 transition-colors flex-shrink-0"
        aria-label="返回首页"
      >
        <Home className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
      </Link>
      {items.map((item, index) => (
        <div key={index} className="flex items-center gap-1 min-w-0">
          <ChevronRight className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-slate-300 flex-shrink-0" />
          {item.path ? (
            <Link
              to={item.path}
              className="hover:text-primary-600 transition-colors truncate max-w-[120px] sm:max-w-none"
            >
              {item.label}
            </Link>
          ) : (
            <span className="text-slate-700 font-medium truncate max-w-[150px] sm:max-w-none">
              {item.label}
            </span>
          )}
        </div>
      ))}
    </nav>
  );
}

export default Breadcrumb;
