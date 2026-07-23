import { useState, useEffect } from 'react';
import { Loader2, AlertCircle, ExternalLink, RefreshCw } from 'lucide-react';

// ====================== 配置区 ======================
// 请将下面的 URL 替换为你的 TRAE 智能体对话页面 URL
// 例如：https://console.enterprise.trae.cn/agent/xxx 或其他对话页面地址
const TRAE_AGENT_URL = '';
// ===================================================

function AgentChatView() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [iframeKey, setIframeKey] = useState(0);

  useEffect(() => {
    if (!TRAE_AGENT_URL) {
      setError(true);
      setLoading(false);
      return;
    }

    const timer = setTimeout(() => {
      // 如果 8 秒后还在加载，可能是 iframe 被禁止或网络慢
      // 不强制设为 error，只是提示可能较慢
    }, 8000);

    return () => clearTimeout(timer);
  }, [iframeKey]);

  const handleIframeLoad = () => {
    setLoading(false);
    setError(false);
  };

  const handleIframeError = () => {
    setLoading(false);
    setError(true);
  };

  const handleRefresh = () => {
    setLoading(true);
    setError(false);
    setIframeKey((prev) => prev + 1);
  };

  const handleOpenNewTab = () => {
    if (TRAE_AGENT_URL) {
      window.open(TRAE_AGENT_URL, '_blank');
    }
  };

  // 未配置 URL 的提示
  if (!TRAE_AGENT_URL) {
    return (
      <div className="h-full flex items-center justify-center bg-slate-50">
        <div className="text-center max-w-md mx-auto p-8">
          <div className="w-16 h-16 rounded-2xl bg-amber-100 flex items-center justify-center mx-auto mb-4">
            <AlertCircle className="w-8 h-8 text-amber-600" />
          </div>
          <h2 className="text-lg font-semibold text-slate-800 mb-2">
            智能体未配置
          </h2>
          <p className="text-sm text-slate-500 mb-6">
            请先在 <code className="px-1.5 py-0.5 bg-slate-200 rounded text-xs">
              frontend/src/views/AgentChatView.tsx
            </code> 中配置 TRAE 智能体的对话页面 URL。
          </p>
          <div className="bg-white border border-slate-200 rounded-lg p-4 text-left mb-6">
            <p className="text-xs text-slate-600 mb-2 font-medium">配置步骤：</p>
            <ol className="text-xs text-slate-500 space-y-1 list-decimal list-inside">
              <li>在 TRAE 中打开智能体对话页面</li>
              <li>复制浏览器地址栏的 URL</li>
              <li>粘贴到 <code className="bg-slate-100 px-1 rounded">TRAE_AGENT_URL</code> 变量中</li>
            </ol>
          </div>
          <button
            onClick={handleOpenNewTab}
            disabled
            className="inline-flex items-center gap-2 px-4 py-2 bg-primary-500 text-white text-sm font-medium rounded-lg hover:bg-primary-600 transition-colors opacity-50 cursor-not-allowed"
          >
            <ExternalLink className="w-4 h-4" />
            在新窗口打开
          </button>
        </div>
      </div>
    );
  }

  // 加载失败提示
  if (error) {
    return (
      <div className="h-full flex items-center justify-center bg-slate-50">
        <div className="text-center max-w-md mx-auto p-8">
          <div className="w-16 h-16 rounded-2xl bg-red-100 flex items-center justify-center mx-auto mb-4">
            <AlertCircle className="w-8 h-8 text-red-600" />
          </div>
          <h2 className="text-lg font-semibold text-slate-800 mb-2">
            加载失败
          </h2>
          <p className="text-sm text-slate-500 mb-6">
            智能体页面无法加载，可能是 TRAE 平台禁止了 iframe 嵌入。
          </p>
          <div className="flex gap-3 justify-center">
            <button
              onClick={handleRefresh}
              className="inline-flex items-center gap-2 px-4 py-2 bg-white border border-slate-200 text-slate-700 text-sm font-medium rounded-lg hover:bg-slate-50 transition-colors"
            >
              <RefreshCw className="w-4 h-4" />
              重试
            </button>
            <button
              onClick={handleOpenNewTab}
              className="inline-flex items-center gap-2 px-4 py-2 bg-primary-500 text-white text-sm font-medium rounded-lg hover:bg-primary-600 transition-colors"
            >
              <ExternalLink className="w-4 h-4" />
              在新窗口打开
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col bg-white">
      {/* 顶部标题栏 */}
      <div className="flex items-center justify-between px-6 py-3 border-b border-slate-100 bg-white">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center shadow-sm">
            <span className="text-white text-sm font-bold">审</span>
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-semibold text-slate-800">
                审报通 · 财务分析助手
              </h1>
              <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-full bg-gradient-to-r from-primary-50 to-accent-50 border border-primary-100">
                <svg viewBox="0 0 24 24" className="w-2.5 h-2.5 text-primary-500" fill="currentColor">
                  <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
                <span className="text-[10px] font-medium text-primary-600">TRAE智能体</span>
              </span>
            </div>
            <p className="text-xs text-slate-400">
              基于 TRAE 智能体平台 · MCP 协议 · 多 Agent 协作
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleRefresh}
            className="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
            title="刷新"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <button
            onClick={handleOpenNewTab}
            className="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
            title="在新窗口打开"
          >
            <ExternalLink className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* iframe 容器 */}
      <div className="flex-1 relative bg-slate-50">
        {/* 加载中 */}
        {loading && (
          <div className="absolute inset-0 flex items-center justify-center bg-slate-50 z-10">
            <div className="text-center">
              <Loader2 className="w-8 h-8 text-primary-500 animate-spin mx-auto mb-3" />
              <p className="text-sm text-slate-500">正在加载智能体...</p>
            </div>
          </div>
        )}

        <iframe
          key={iframeKey}
          src={TRAE_AGENT_URL}
          className="w-full h-full border-0"
          onLoad={handleIframeLoad}
          onError={handleIframeError}
          allow="clipboard-read; clipboard-write; fullscreen"
          title="审报通财务分析助手"
        />
      </div>
    </div>
  );
}

export default AgentChatView;
