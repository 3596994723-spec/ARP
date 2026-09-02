import { useNavigate, useLocation } from 'react-router-dom';
import { Home, ArrowLeft, Search, Sparkles, LayoutDashboard, FileText, MessageSquare, BookOpen } from 'lucide-react';
import Button from '@/components/common/Button';

function NotFoundView() {
  const navigate = useNavigate();
  const location = useLocation();

  const handleGoHome = () => {
    navigate('/home');
  };

  const handleGoBack = () => {
    navigate(-1);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-slate-50 flex items-center justify-center p-4">
      <div className="text-center max-w-md">
        {/* 装饰图标 */}
        <div className="relative inline-block mb-8">
          <div className="w-24 h-24 rounded-2xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center mx-auto shadow-lg shadow-primary-500/20">
            <Search className="w-12 h-12 text-white" />
          </div>
          <div className="absolute -top-2 -right-2 w-8 h-8 rounded-full bg-amber-400 flex items-center justify-center text-white text-sm font-bold shadow-md">
            ?
          </div>
        </div>

        {/* 404 数字 */}
        <h1 className="text-7xl font-bold bg-gradient-to-r from-primary-600 via-primary-500 to-accent-500 bg-clip-text text-transparent mb-2">
          404
        </h1>

        {/* 标题 */}
        <h2 className="text-xl font-semibold text-slate-800 mb-2">
          页面未找到
        </h2>

        {/* 描述 */}
        <p className="text-slate-500 mb-8">
          抱歉，您访问的页面不存在或已被移除。
          <br />
          <span className="text-xs text-slate-400 font-mono mt-2 inline-block">
            {location.pathname}
          </span>
        </p>

        {/* 操作按钮 */}
        <div className="flex items-center justify-center gap-3">
          <Button
            variant="secondary"
            onClick={handleGoBack}
            leftIcon={<ArrowLeft className="w-4 h-4" />}
          >
            返回上一页
          </Button>
          <Button
            variant="primary"
            onClick={handleGoHome}
            leftIcon={<Home className="w-4 h-4" />}
          >
            返回首页
          </Button>
        </div>

        {/* 热门页面推荐 */}
        <div className="mt-10">
          <p className="text-xs text-slate-400 mb-3">您可能想找：</p>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {[
              { icon: Home, label: '首页', path: '/home' },
              { icon: LayoutDashboard, label: '指标看板', path: '/dashboard' },
              { icon: FileText, label: '报告列表', path: '/reports' },
              { icon: MessageSquare, label: '智能对话', path: '/chat' },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.path}
                  onClick={() => navigate(item.path)}
                  className="flex flex-col items-center gap-1.5 p-3 rounded-xl hover:bg-white hover:shadow-sm border border-transparent hover:border-slate-100 transition-all group"
                >
                  <div className="w-9 h-9 rounded-lg bg-slate-100 group-hover:bg-primary-50 flex items-center justify-center transition-colors">
                    <Icon className="w-4 h-4 text-slate-500 group-hover:text-primary-600 transition-colors" />
                  </div>
                  <span className="text-xs text-slate-600 group-hover:text-slate-800 font-medium">
                    {item.label}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* 底部品牌 */}
        <div className="mt-12 flex items-center justify-center gap-2 text-slate-400">
          <Sparkles className="w-4 h-4 text-primary-400" />
          <span className="text-sm">审报通 · 智能财务报告生成系统</span>
        </div>
      </div>
    </div>
  );
}

export default NotFoundView;
