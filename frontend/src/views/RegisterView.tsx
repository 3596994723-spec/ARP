import { useState, useRef } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { Eye, EyeOff, Mail, Lock, Sparkles, Building2, User, CheckCircle2, Shield } from 'lucide-react';
import clsx from 'clsx';
import { useAuthStore } from '@/stores/useAuthStore';
import Button from '@/components/common/Button';
import CaptchaField, { type CaptchaFieldRef } from '@/components/auth/CaptchaField';

function RegisterView() {
  const navigate = useNavigate();
  const location = useLocation();
  const { register } = useAuthStore();
  const captchaRef = useRef<CaptchaFieldRef>(null);
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    company: '',
    password: '',
    confirmPassword: '',
  });
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [agreed, setAgreed] = useState(false);
  const [captchaCode, setCaptchaCode] = useState('');
  const [captchaId, setCaptchaId] = useState('');
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  const from = (location.state as any)?.from || '/home';

  const handleChange = (field: string) => (e: React.ChangeEvent<HTMLInputElement>) => {
    setFormData((prev) => ({ ...prev, [field]: e.target.value }));
    setError('');
    // 清除字段级错误
    if (fieldErrors[field]) {
      setFieldErrors((prev) => {
        const next = { ...prev };
        delete next[field];
        return next;
      });
    }
  };

  // 实时校验字段
  const handleBlur = (field: string) => () => {
    const value = formData[field as keyof typeof formData];
    let fieldError = '';

    switch (field) {
      case 'username':
        if (value && value.length < 3) {
          fieldError = '用户名至少需要3个字符';
        } else if (value && value.length > 50) {
          fieldError = '用户名不能超过50个字符';
        } else if (value && !/^[a-zA-Z0-9_]+$/.test(value)) {
          fieldError = '用户名只能包含字母、数字和下划线';
        }
        break;
      case 'email':
        if (value && !/^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/.test(value)) {
          fieldError = '请输入有效的邮箱地址';
        }
        break;
      case 'confirmPassword':
        if (value && formData.password && value !== formData.password) {
          fieldError = '两次输入的密码不一致';
        }
        break;
    }

    setFieldErrors((prev) => {
      if (fieldError) {
        return { ...prev, [field]: fieldError };
      }
      const next = { ...prev };
      delete next[field];
      return next;
    });
  };

  // 密码强度检测
  const getPasswordStrength = () => {
    const pwd = formData.password;
    if (!pwd) return { level: 0, label: '', color: '' };
    let score = 0;
    if (pwd.length >= 8) score++;
    if (pwd.length >= 12) score++;
    if (/[A-Z]/.test(pwd)) score++;
    if (/[a-z]/.test(pwd)) score++;
    if (/[0-9]/.test(pwd)) score++;
    if (/[^A-Za-z0-9]/.test(pwd)) score++;

    if (score <= 2) return { level: 1, label: '弱', color: 'bg-red-500' };
    if (score <= 4) return { level: 2, label: '中', color: 'bg-amber-500' };
    return { level: 3, label: '强', color: 'bg-emerald-500' };
  };

  const strength = getPasswordStrength();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    // 验证
    if (!formData.username || !formData.email || !formData.company || !formData.password || !formData.confirmPassword) {
      setError('请填写所有必填项');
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

    if (formData.password.length < 8) {
      setError('密码长度不能少于8位');
      return;
    }

    if (!/[A-Za-z]/.test(formData.password)) {
      setError('密码必须包含字母');
      return;
    }

    if (!/[0-9]/.test(formData.password)) {
      setError('密码必须包含数字');
      return;
    }

    if (!/[^A-Za-z0-9]/.test(formData.password)) {
      setError('密码必须包含至少一个特殊字符（如!@#$%^&*等）');
      return;
    }

    if (formData.password !== formData.confirmPassword) {
      setError('两次输入的密码不一致');
      return;
    }

    if (!agreed) {
      setError('请阅读并同意服务条款');
      return;
    }

    setLoading(true);
    try {
      const result = await register({
        ...formData,
        captcha_id: captchaId,
        captcha_code: captchaCode,
      });
      if (result.success) {
        navigate('/login', { 
          replace: true, 
          state: { 
            registered: true,
            username: formData.username,
            email: formData.email
          } 
        });
      } else {
        // 显示后端返回的具体错误信息
        setError(result.error || '注册失败，请稍后重试');
        // 自动刷新验证码
        setCaptchaCode('');
        setTimeout(() => captchaRef.current?.refreshCaptcha(), 100);
      }
    } catch {
      setError('网络异常，请检查网络后重试');
      setCaptchaCode('');
      setTimeout(() => captchaRef.current?.refreshCaptcha(), 100);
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
              开启智能财务分析
              <br />
              <span className="text-white/80">注册企业专属账号</span>
            </h1>
            <p className="text-white/70 text-lg max-w-md leading-relaxed">
              注册企业账号，享受完整的财务分析服务。多账号独立管理，数据安全隔离。
            </p>

            {/* 特性列表 */}
            <div className="space-y-4">
              {[
                { icon: Building2, text: '企业专属账号，数据独立存储' },
                { icon: Shield, text: '银行级加密，安全有保障' },
                { icon: CheckCircle2, text: '专业分析模板，即开即用' },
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
          <div className="text-white/50 text-sm">
            © 2025 审报通 · 财务分析报告智能生成系统
          </div>
        </div>
      </div>

      {/* 右侧表单区 */}
      <div className="w-full lg:w-1/2 flex items-center justify-center p-6 sm:p-12 overflow-y-auto">
        <div className="w-full max-w-md py-8">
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
              <h2 className="text-2xl font-bold text-slate-900">创建账号</h2>
              <p className="text-slate-500">填写企业信息，开启智能财务分析之旅</p>
            </div>

            {/* 错误提示 */}
            {error && (
              <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-600">
                {error}
              </div>
            )}

            {/* 表单 */}
            <form onSubmit={handleSubmit} className="space-y-4">
              {/* 企业名称 */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-slate-700">
                  企业名称 <span className="text-red-500">*</span>
                </label>
                <div className="relative">
                  <Building2 className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                  <input
                    type="text"
                    value={formData.company}
                    onChange={handleChange('company')}
                    placeholder="请输入企业名称（必填）"
                    className="w-full pl-10 pr-4 py-3 text-sm border border-slate-200 rounded-xl focus:outline-none focus:border-primary-300 focus:ring-4 focus:ring-primary-500/10 transition-all placeholder:text-slate-400"
                  />
                </div>
              </div>

              {/* 用户名 */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-slate-700">
                  用户名 <span className="text-red-500">*</span>
                </label>
                <div className="relative">
                  <User className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                  <input
                    type="text"
                    value={formData.username}
                    onChange={handleChange('username')}
                    onBlur={handleBlur('username')}
                    placeholder="3-50个字符，仅字母、数字、下划线"
                    className="w-full pl-10 pr-4 py-3 text-sm border border-slate-200 rounded-xl focus:outline-none focus:border-primary-300 focus:ring-4 focus:ring-primary-500/10 transition-all placeholder:text-slate-400"
                  />
                </div>
                {fieldErrors.username ? (
                  <p className="text-xs text-red-500 mt-1">{fieldErrors.username}</p>
                ) : formData.username && /^[a-zA-Z0-9_]{3,50}$/.test(formData.username) ? (
                  <p className="text-xs text-emerald-500 mt-1">✓ 用户名格式正确</p>
                ) : (
                  <p className="text-xs text-slate-400">3-50个字符，仅支持字母、数字、下划线</p>
                )}
              </div>

              {/* 邮箱 */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-slate-700">
                  邮箱地址 <span className="text-red-500">*</span>
                </label>
                <div className="relative">
                  <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                  <input
                    type="email"
                    value={formData.email}
                    onChange={handleChange('email')}
                    onBlur={handleBlur('email')}
                    placeholder="请输入有效的邮箱地址（必填）"
                    className="w-full pl-10 pr-4 py-3 text-sm border border-slate-200 rounded-xl focus:outline-none focus:border-primary-300 focus:ring-4 focus:ring-primary-500/10 transition-all placeholder:text-slate-400"
                  />
                </div>
                {fieldErrors.email ? (
                  <p className="text-xs text-red-500 mt-1">{fieldErrors.email}</p>
                ) : formData.email && /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/.test(formData.email) ? (
                  <p className="text-xs text-emerald-500 mt-1">✓ 邮箱格式正确</p>
                ) : null}
              </div>

              {/* 密码 */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-slate-700">
                  设置密码 <span className="text-red-500">*</span>
                </label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={formData.password}
                    onChange={handleChange('password')}
                    placeholder="至少8位，必须包含字母、数字和特殊字符"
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
                <p className="text-xs text-slate-400">至少8位，必须包含字母、数字和特殊字符</p>
                {/* 密码要求检查 */}
                {formData.password && (
                  <div className="grid grid-cols-2 gap-1.5 mt-2">
                    <div className={clsx(
                      'flex items-center gap-1.5 text-xs',
                      formData.password.length >= 8 ? 'text-emerald-500' : 'text-slate-400'
                    )}>
                      <CheckCircle2 className="w-3.5 h-3.5 flex-shrink-0" />
                      <span>至少8位字符</span>
                    </div>
                    <div className={clsx(
                      'flex items-center gap-1.5 text-xs',
                      /[A-Za-z]/.test(formData.password) ? 'text-emerald-500' : 'text-slate-400'
                    )}>
                      <CheckCircle2 className="w-3.5 h-3.5 flex-shrink-0" />
                      <span>包含字母</span>
                    </div>
                    <div className={clsx(
                      'flex items-center gap-1.5 text-xs',
                      /[0-9]/.test(formData.password) ? 'text-emerald-500' : 'text-slate-400'
                    )}>
                      <CheckCircle2 className="w-3.5 h-3.5 flex-shrink-0" />
                      <span>包含数字</span>
                    </div>
                    <div className={clsx(
                      'flex items-center gap-1.5 text-xs',
                      /[^A-Za-z0-9]/.test(formData.password) ? 'text-emerald-500' : 'text-slate-400'
                    )}>
                      <CheckCircle2 className="w-3.5 h-3.5 flex-shrink-0" />
                      <span>包含特殊字符</span>
                    </div>
                  </div>
                )}
                {/* 密码强度 */}
                {formData.password && (
                  <div className="flex items-center gap-2">
                    <div className="flex-1 flex gap-1">
                      {[1, 2, 3].map((level) => (
                        <div
                          key={level}
                          className={`h-1 flex-1 rounded-full transition-colors ${
                            level <= strength.level ? strength.color : 'bg-slate-200'
                          }`}
                        />
                      ))}
                    </div>
                    <span className="text-xs text-slate-500">强度：{strength.label}</span>
                  </div>
                )}
              </div>

              {/* 确认密码 */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-slate-700">
                  确认密码 <span className="text-red-500">*</span>
                </label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                  <input
                    type={showConfirmPassword ? 'text' : 'password'}
                    value={formData.confirmPassword}
                    onChange={handleChange('confirmPassword')}
                    onBlur={handleBlur('confirmPassword')}
                    placeholder="请再次输入密码"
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
                {fieldErrors.confirmPassword ? (
                  <p className="text-xs text-red-500 mt-1">{fieldErrors.confirmPassword}</p>
                ) : formData.confirmPassword && formData.confirmPassword === formData.password ? (
                  <p className="text-xs text-emerald-500 mt-1">✓ 密码一致</p>
                ) : null}
              </div>

              {/* 验证码 */}
              <CaptchaField
                ref={captchaRef}
                value={captchaCode}
                onChange={setCaptchaCode}
                captchaId={captchaId}
                onCaptchaIdChange={setCaptchaId}
              />

              {/* 服务条款 */}
              <div className="flex items-start gap-2 pt-1">
                <input
                  type="checkbox"
                  id="agree"
                  checked={agreed}
                  onChange={(e) => setAgreed(e.target.checked)}
                  className="w-4 h-4 mt-0.5 rounded border-slate-300 text-primary-500 focus:ring-primary-500"
                />
                <label htmlFor="agree" className="text-sm text-slate-600">
                  我已阅读并同意
                  <a href="#" className="text-primary-600 hover:text-primary-700">《服务条款》</a>
                  和
                  <a href="#" className="text-primary-600 hover:text-primary-700">《隐私政策》</a>
                </label>
              </div>

              {/* 注册按钮 */}
              <Button type="submit" fullWidth size="lg" loading={loading} className="mt-6">
                {loading ? '注册中...' : '创建账号'}
              </Button>
            </form>

            {/* 登录链接 */}
            <div className="flex items-center justify-center gap-3 pt-2">
              <span className="text-sm text-slate-500">已有账号？</span>
              <Link
                to="/login"
                className="px-4 py-1.5 text-sm font-medium text-primary-600 bg-primary-50 hover:bg-primary-100 rounded-lg transition-colors"
              >
                立即登录
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default RegisterView;
