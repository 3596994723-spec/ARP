import { useState, useEffect, useRef, useCallback, forwardRef, useImperativeHandle } from 'react';
import { RefreshCw } from 'lucide-react';

interface CaptchaFieldProps {
  value: string;
  onChange: (value: string) => void;
  captchaId: string;
  onCaptchaIdChange: (id: string) => void;
  placeholder?: string;
}

export interface CaptchaFieldRef {
  refreshCaptcha: () => void;
}

const CaptchaField = forwardRef<CaptchaFieldRef, CaptchaFieldProps>(function CaptchaField({
  value,
  onChange,
  captchaId,
  onCaptchaIdChange,
  placeholder = '请输入验证码',
}: CaptchaFieldProps, ref) {
  const [imageUrl, setImageUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const abortControllerRef = useRef<AbortController | null>(null);

  const refreshCaptcha = useCallback(async () => {
    // 取消上一个请求
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    abortControllerRef.current = new AbortController();

    setLoading(true);
    try {
      const response = await fetch('/api/v1/auth/captcha', {
        method: 'GET',
        signal: abortControllerRef.current.signal,
      });

      if (response.ok) {
        const newCaptchaId = response.headers.get('X-Captcha-Id') || '';
        onCaptchaIdChange(newCaptchaId);

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        setImageUrl((prev) => {
          if (prev) {
            URL.revokeObjectURL(prev);
          }
          return url;
        });
      }
    } catch (err) {
      // 请求被取消或失败，忽略
      if ((err as any).name !== 'AbortError') {
        console.error('Failed to load captcha:', err);
      }
    } finally {
      setLoading(false);
    }
  }, [onCaptchaIdChange]);

  // 暴露 refreshCaptcha 给父组件
  useImperativeHandle(ref, () => ({
    refreshCaptcha,
  }), [refreshCaptcha]);

  useEffect(() => {
    refreshCaptcha();

    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
      if (imageUrl) {
        URL.revokeObjectURL(imageUrl);
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleClick = () => {
    if (!loading) {
      refreshCaptcha();
    }
  };

  return (
    <div className="space-y-2">
      <label className="text-sm font-medium text-slate-700">
        验证码 <span className="text-red-500">*</span>
      </label>
      <div className="flex gap-3">
        <div className="relative flex-1">
          <input
            type="text"
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder={placeholder}
            maxLength={6}
            className="w-full px-4 py-3 text-sm border border-slate-200 rounded-xl focus:outline-none focus:border-primary-300 focus:ring-4 focus:ring-primary-500/10 transition-all placeholder:text-slate-400"
          />
        </div>
        <button
          type="button"
          onClick={handleClick}
          disabled={loading}
          className="relative w-28 h-12 rounded-xl border border-slate-200 overflow-hidden bg-slate-50 hover:bg-slate-100 transition-all flex-shrink-0 group"
          title="点击刷新验证码"
        >
          {imageUrl && !loading ? (
            <img
              src={imageUrl}
              alt="验证码"
              className="w-full h-full object-cover"
            />
          ) : (
            <div className="w-full h-full flex items-center justify-center">
              <RefreshCw className={`w-5 h-5 text-slate-400 ${loading ? 'animate-spin' : ''}`} />
            </div>
          )}
          {!loading && imageUrl && (
            <div className="absolute inset-0 bg-slate-900/0 group-hover:bg-slate-900/10 transition-all flex items-center justify-center opacity-0 group-hover:opacity-100">
              <RefreshCw className="w-4 h-4 text-white" />
            </div>
          )}
        </button>
      </div>
    </div>
  );
});

export default CaptchaField;
