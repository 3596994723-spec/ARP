import { useLocation, Link } from 'react-router-dom';
import { ChevronRight, Home } from 'lucide-react';

interface BreadcrumbItem {
  label: string;
  path?: string;
}

const pageMap: Record<string, BreadcrumbItem[]> = {
  '/home': [{ label: '首页' }],
  '/dashboard': [{ label: '指标看板' }],
  '/reports': [{ label: '报告列表' }],
  '/reports/': [{ label: '报告列表', path: '/reports' }, { label: '报告详情' }],
  '/conflict': [{ label: '冲突检测' }],
  '/chat': [{ label: '智能对话' }],
};

function Breadcrumb() {
  const location = useLocation();
  
  // 匹配路径
  let items: BreadcrumbItem[] = [];
  for (const [key, value] of Object.entries(pageMap)) {
    if (location.pathname.startsWith(key)) {
      items = value;
      break;
    }
  }

  return (
    <nav className="flex items-center gap-1.5 text-sm text-slate-500">
      <Link to="/home" className="flex items-center gap-1 hover:text-primary-600 transition-colors">
        <Home className="w-4 h-4" />
      </Link>
      {items.map((item, index) => (
        <div key={index} className="flex items-center gap-1.5">
          <ChevronRight className="w-4 h-4 text-slate-300" />
          {item.path ? (
            <Link to={item.path} className="hover:text-primary-600 transition-colors">
              {item.label}
            </Link>
          ) : (
            <span className="text-slate-700 font-medium">{item.label}</span>
          )}
        </div>
      ))}
    </nav>
  );
}

export default Breadcrumb;
