import { useNavigate, useLocation } from 'react-router-dom';
import { Home, ArrowLeft, Search, Sparkles } from 'lucide-react';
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
