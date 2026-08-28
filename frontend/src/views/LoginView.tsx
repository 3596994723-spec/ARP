import { useState, useEffect } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { Eye, EyeOff, User, Lock, Sparkles, Building2, CheckCircle2 } from 'lucide-react';
import { useAuthStore } from '@/stores/useAuthStore';
import Button from '@/components/common/Button';

function LoginView() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuthStore();
  const [account, setAccount] = useState('demo');
  const [password, setPassword] = useState('123456');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [showSuccess, setShowSuccess] = useState(false);

  const from = (location.state as any)?.from || '/home';
  const registered = (location.state as any)?.registered;
  const registeredUsername = (location.state as any)?.username;
  const registeredEmail = (location.state as any)?.email;

  useEffect(() => {
    if (registered) {
      setShowSuccess(true);
      if (registeredUsername) {
        setAccount(registeredUsername);
      } else if (registeredEmail) {
        setAccount(registeredEmail);
      }
      setPassword('');
    }
  }, [registered, registeredUsername, registeredEmail]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!account || !password) {
      setError('请填写用户名/邮箱和密码');
      return;
    }

    if (password.length < 6) {
      setError('密码长度不能少于6位');
      return;
    }

    setLoading(true);
    try {
      const isEmail = account.includes('@');
      const success = await login({
        username: isEmail ? undefined : account,
        email: isEmail ? account : undefined,
        password
      });
      if (success) {
        navigate(from, { replace: true });
      } else {
        setError('登录失败，请检查用户名/邮箱和密码');
      }
    } catch {
      setError('登录失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex">
      {/* 左侧品牌区 */}
      <div className="hidden lg:flex lg:w-1/2 bg-gradient-to-br from-primary-600 via-primary-500 to-accent-500 relative overflow-hidden">
        {/* 背景装饰 */}
        <div className="absolute inset-0 overflow-hidden">
          <div className="absolute -top-40 -right-40 w-80 h-80 bg-white/10 rounded-full blur-3xl" />
          <div className="absolute -bottom-40 -left-40 w-96 h-96 bg-white/10 rounded-full blur-3xl" />
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-white/5 rounded-full blur-3xl" />
        </div>

        {/* 网格背景 */}
        <div
          className="absolute inset-0 opacity-10"
          style={{
            backgroundImage: `
              linear-gradient(rgba(255,255,255,0.1) 1px, transparent 1px),
              linear-gradient(90deg, rgba(255,255,255,0.1) 1px, transparent 1px)
            `,
            backgroundSize: '40px 40px',
          }}
        />

        {/* 内容 */}
        <div className="relative z-10 flex flex-col justify-between p-12 w-full">
          {/* Logo */}
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-white/20 backdrop-blur flex items-center justify-center">
              <Sparkles className="w-7 h-7 text-white" />
            </div>
            <span className="text-2xl font-bold text-white">审报通</span>
          </div>

          {/* 标语 */}
          <div className="space-y-6">
            <h1 className="text-4xl font-bold text-white leading-tight">
              智能财务分析
              <br />
              <span className="text-white/80">让报告生成更高效</span>
            </h1>
            <p className="text-white/70 text-lg max-w-md leading-relaxed">
              基于大模型的财务报表智能分析平台，自动解析数据、计算指标、检测冲突，一键生成专业级财务分析报告。
            </p>

            {/* 特性列表 */}
            <div className="space-y-4">
              {[
                { icon: Building2, text: '支持多企业账号独立管理' },
                { icon: Sparkles, text: 'AI 驱动的智能分析引擎' },
                { icon: User, text: '数据安全加密存储' },
              ].map((item, index) => (
                <div key={index} className="flex items-center gap-3 text-white/80">
                  <div className="w-10 h-10 rounded-lg bg-white/10 flex items-center justify-center">
                    <item.icon className="w-5 h-5 text-white" />
                  </div>
                  <span>{item.text}</span>
                </div>
              ))}
            </div>
          </div>

          {/* 底部信息 */}
          <div className="space-y-3">
            <div className="text-white/50 text-sm">
              © 2025 审报通 · 财务分析报告智能生成系统
            </div>
            {/* Powered by TRAE */}
            <div className="flex items-center gap-2">
              <div className="w-5 h-5 rounded-md bg-white/15 flex items-center justify-center">
                <svg viewBox="0 0 24 24" className="w-3 h-3 text-white/80" fill="currentColor">
                  <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </div>
              <span className="text-white/60 text-xs">
                Powered by <span className="text-white/80 font-medium">TRAE</span> 智能体平台
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* 右侧表单区 */}
      <div className="w-full lg:w-1/2 flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md">
          {/* 移动端 Logo */}
          <div className="lg:hidden flex items-center justify-center gap-2 mb-8">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <span className="text-xl font-bold bg-gradient-to-r from-primary-600 to-accent-500 bg-clip-text text-transparent">
              审报通
            </span>
          </div>

          <div className="space-y-6">
            {/* 标题 */}
            <div className="space-y-2">
              <h2 className="text-2xl font-bold text-slate-900">欢迎回来</h2>
              <p className="text-slate-500">登录您的账号，继续使用财务分析服务</p>
            </div>

            {/* 错误提示 */}
            {error && (
              <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-600">
                {error}
              </div>
            )}

            {/* 注册成功提示 */}
            {showSuccess && (
              <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-lg flex items-start gap-2.5">
                <CheckCircle2 className="w-5 h-5 text-emerald-500 flex-shrink-0 mt-0.5" />
                <div className="text-sm text-emerald-700">
                  <p className="font-medium">注册成功！</p>
                  <p className="text-emerald-600 mt-0.5">请使用您的账号密码登录</p>
                </div>
              </div>
            )}

            {/* 表单 */}
            <form onSubmit={handleSubmit} className="space-y-5">
              {/* 用户名/邮箱 */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-slate-700">用户名/邮箱</label>
                <div className="relative">
                  <User className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                  <input
                    type="text"
                    value={account}
                    onChange={(e) => setAccount(e.target.value)}
                    placeholder="请输入用户名或邮箱"
                    className="w-full pl-10 pr-4 py-3 text-sm border border-slate-200 rounded-xl focus:outline-none focus:border-primary-300 focus:ring-4 focus:ring-primary-500/10 transition-all placeholder:text-slate-400"
                  />
                </div>
              </div>

              {/* 密码 */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <label className="text-sm font-medium text-slate-700">密码</label>
                  <Link to="/forgot-password" className="text-sm text-primary-600 hover:text-primary-700">
                    忘记密码？
                  </Link>
                </div>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="请输入密码"
                    className="w-full pl-10 pr-12 py-3 text-sm border border-slate-200 rounded-xl focus:outline-none focus:border-primary-300 focus:ring-4 focus:ring-primary-500/10 transition-all placeholder:text-slate-400"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                  >
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
              </div>

              {/* 记住我 */}
              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  id="remember"
                  className="w-4 h-4 rounded border-slate-300 text-primary-500 focus:ring-primary-500"
                />
                <label htmlFor="remember" className="text-sm text-slate-600">
                  记住登录状态
                </label>
              </div>

              {/* 登录按钮 */}
              <Button type="submit" fullWidth size="lg" loading={loading}>
                {loading ? '登录中...' : '登录'}
              </Button>
            </form>

            {/* 分隔线 */}
            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-slate-200" />
              </div>
              <div className="relative flex justify-center text-sm">
                <span className="px-4 bg-white text-slate-400">或使用以下方式</span>
              </div>
            </div>

            {/* 第三方登录 */}
            <div className="grid grid-cols-3 gap-3">
              {['企业微信', '钉钉', '飞书'].map((provider) => (
                <button
                  key={provider}
                  type="button"
                  className="py-2.5 text-sm text-slate-600 border border-slate-200 rounded-xl hover:bg-slate-50 hover:border-slate-300 transition-all"
                >
                  {provider}
                </button>
              ))}
            </div>

            {/* 注册链接 */}
            <div className="flex items-center justify-center gap-3 pt-2">
              <span className="text-sm text-slate-500">还没有账号？</span>
              <Link
                to="/register"
                className="px-4 py-1.5 text-sm font-medium text-primary-600 bg-primary-50 hover:bg-primary-100 rounded-lg transition-colors"
              >
                立即注册
              </Link>
            </div>

            {/* Powered by TRAE - 移动端可见 */}
            <div className="pt-4 flex items-center justify-center gap-1.5 lg:hidden">
              <svg viewBox="0 0 24 24" className="w-3.5 h-3.5 text-primary-400" fill="currentColor">
                <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
              <span className="text-xs text-slate-400">
                Powered by <span className="text-slate-500 font-medium">TRAE</span>
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default LoginView;
