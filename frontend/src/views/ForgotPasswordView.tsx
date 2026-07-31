import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Mail, Lock, Sparkles, Building2, User, CheckCircle2, ArrowLeft, ShieldCheck } from 'lucide-react';
import Button from '@/components/common/Button';
import CaptchaField from '@/components/auth/CaptchaField';
import { forgotPassword, resetPassword } from '@/api/auth';

type Step = 1 | 2 | 3;

function ForgotPasswordView() {
  const navigate = useNavigate();
  const [step, setStep] = useState<Step>(1);
  const [email, setEmail] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [captchaCode, setCaptchaCode] = useState('');
  const [captchaId, setCaptchaId] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // 步骤1：发送重置邮件
  const handleSendEmail = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!email) {
      setError('请输入邮箱地址');
      return;
    }

    const emailRegex = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
    if (!emailRegex.test(email)) {
      setError('请输入有效的邮箱地址');
      return;
    }

    setLoading(true);
    try {
      const result = await forgotPassword({ email });
      // 开发环境下，如果返回了 reset_token，直接跳到步骤2
      if (result?.reset_token) {
        setResetToken(result.reset_token);
        setStep(2);
      } else {
        // 生产环境：显示邮件已发送提示
        setStep(3);
      }
    } catch (err: any) {
      setError(err.message || '发送失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  // 步骤2：重置密码
  const handleResetPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!newPassword) {
      setError('请输入新密码');
      return;
    }

    if (newPassword.length < 6) {
      setError('密码长度不能少于6位');
      return;
    }

    if (newPassword !== confirmPassword) {
      setError('两次输入的密码不一致');
      return;
    }

    if (!captchaCode) {
      setError('请输入验证码');
      return;
    }

    if (!captchaId) {
      setError('验证码加载失败，请刷新页面重试');
      return;
    }

    setLoading(true);
    try {
      await resetPassword({
        token: resetToken,
        new_password: newPassword,
        captcha_id: captchaId,
        captcha_code: captchaCode,
      });
      setStep(3);
    } catch (err: any) {
      setError(err.message || '重置失败，请稍后重试');
      // 重置失败时刷新验证码
      setCaptchaCode('');
    } finally {
      setLoading(false);
    }
  };

  const goToLogin = () => {
    navigate('/login');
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
              找回您的账号
              <br />
              <span className="text-white/80">安全重置密码</span>
            </h1>
            <p className="text-white/70 text-lg max-w-md leading-relaxed">
              通过注册邮箱快速重置密码，保障您的账号安全。我们将发送重置链接到您的邮箱。
            </p>

            {/* 特性列表 */}
            <div className="space-y-4">
              {[
                { icon: ShieldCheck, text: '安全加密的密码重置流程' },
                { icon: Building2, text: '企业级数据安全保障' },
                { icon: User, text: '多账号独立管理' },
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
            {/* 返回登录 */}
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-primary-600 transition-colors"
            >
              <ArrowLeft className="w-4 h-4" />
              返回登录
            </Link>

            {/* 步骤指示器 */}
            {step !== 3 && (
              <div className="flex items-center gap-2">
                {[1, 2].map((s) => (
                  <div key={s} className="flex items-center gap-2 flex-1">
                    <div
                      className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-medium transition-all ${
                        step >= s
                          ? 'bg-primary-500 text-white'
                          : 'bg-slate-100 text-slate-400'
                      }`}
                    >
                      {step > s ? <CheckCircle2 className="w-4 h-4" /> : s}
                    </div>
                    {s < 2 && (
                      <div
                        className={`flex-1 h-0.5 rounded-full transition-colors ${
                          step > s ? 'bg-primary-500' : 'bg-slate-200'
                        }`}
                      />
                    )}
                  </div>
                ))}
              </div>
            )}

            {/* 标题 */}
            <div className="space-y-2">
              <h2 className="text-2xl font-bold text-slate-900">
                {step === 1 && '忘记密码'}
                {step === 2 && '重置密码'}
                {step === 3 && '重置成功'}
              </h2>
              <p className="text-slate-500">
                {step === 1 && '输入您的注册邮箱，我们将发送密码重置链接'}
                {step === 2 && '请设置您的新密码'}
                {step === 3 && '您的密码已成功重置，可以使用新密码登录了'}
              </p>
            </div>

            {/* 错误提示 */}
            {error && (
              <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-600">
                {error}
              </div>
            )}

            {/* 步骤1：输入邮箱 */}
            {step === 1 && (
              <form onSubmit={handleSendEmail} className="space-y-5">
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-700">邮箱地址</label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                    <input
                      type="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="请输入注册邮箱"
                      className="w-full pl-10 pr-4 py-3 text-sm border border-slate-200 rounded-xl focus:outline-none focus:border-primary-300 focus:ring-4 focus:ring-primary-500/10 transition-all placeholder:text-slate-400"
                    />
                  </div>
                </div>

                <Button type="submit" fullWidth size="lg" loading={loading}>
                  {loading ? '发送中...' : '发送重置邮件'}
                </Button>
              </form>
            )}

            {/* 步骤2：重置密码 */}
            {step === 2 && (
              <form onSubmit={handleResetPassword} className="space-y-4">
                {/* 新密码 */}
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-700">
                    新密码 <span className="text-red-500">*</span>
                  </label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      placeholder="请输入新密码（至少6位）"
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

                {/* 确认新密码 */}
                <div className="space-y-2">
                  <label className="text-sm font-medium text-slate-700">
                    确认新密码 <span className="text-red-500">*</span>
                  </label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                    <input
                      type={showConfirmPassword ? 'text' : 'password'}
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder="请再次输入新密码"
                      className="w-full pl-10 pr-12 py-3 text-sm border border-slate-200 rounded-xl focus:outline-none focus:border-primary-300 focus:ring-4 focus:ring-primary-500/10 transition-all placeholder:text-slate-400"
                    />
                    <button
                      type="button"
                      onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                    >
                      {showConfirmPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                    </button>
                  </div>
                </div>

                {/* 验证码 */}
                <CaptchaField
                  value={captchaCode}
                  onChange={setCaptchaCode}
                  captchaId={captchaId}
                  onCaptchaIdChange={setCaptchaId}
                />

                <Button type="submit" fullWidth size="lg" loading={loading} className="mt-2">
                  {loading ? '重置中...' : '确认重置'}
                </Button>
              </form>
            )}

            {/* 步骤3：成功 */}
            {step === 3 && (
              <div className="space-y-6">
                <div className="flex flex-col items-center py-8">
                  <div className="w-20 h-20 rounded-full bg-emerald-50 flex items-center justify-center mb-4">
                    <CheckCircle2 className="w-12 h-12 text-emerald-500" />
                  </div>
                  <p className="text-slate-600 text-center">
                    {resetToken
                      ? '密码已成功重置，请使用新密码登录'
                      : `重置链接已发送至 ${email}，请查收邮件并按照提示完成重置`}
                  </p>
                </div>

                <Button type="button" fullWidth size="lg" onClick={goToLogin}>
                  返回登录
                </Button>
              </div>
            )}

            {/* 登录链接 */}
            {step !== 3 && (
              <p className="text-center text-sm text-slate-500">
                想起密码了？
                <Link to="/login" className="text-primary-600 hover:text-primary-700 font-medium ml-1">
                  立即登录
                </Link>
              </p>
            )}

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

export default ForgotPasswordView;
