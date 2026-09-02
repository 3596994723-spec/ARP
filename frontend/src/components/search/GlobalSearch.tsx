import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Search,
  FileText,
  BarChart3,
  AlertTriangle,
  FolderOpen,
  Loader2,
  X,
  CornerDownLeft,
} from 'lucide-react';
import clsx from 'clsx';
import { globalSearch, type SearchResult } from '@/api/search';

const TYPE_ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  task: FolderOpen,
  report: FileText,
  metric: BarChart3,
  conflict: AlertTriangle,
};

const TYPE_ICON_COLORS: Record<string, string> = {
  task: 'text-blue-500 bg-blue-50',
  report: 'text-violet-500 bg-violet-50',
  metric: 'text-emerald-500 bg-emerald-50',
  conflict: 'text-amber-500 bg-amber-50',
};

const SEARCH_GUIDE_KEY = 'sbt_search_guide_shown';

function GlobalSearch() {
  const [open, setOpen] = useState(false);
  const [keyword, setKeyword] = useState('');
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [total, setTotal] = useState(0);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [showGuide, setShowGuide] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout>>();
  const navigate = useNavigate();

  // 首次访问时显示搜索引导（3 秒后自动消失，或点击后永久隐藏）
  useEffect(() => {
    const hasSeen = localStorage.getItem(SEARCH_GUIDE_KEY);
    if (!hasSeen) {
      const timer = setTimeout(() => {
        setShowGuide(true);
        // 引导提示 5 秒后自动隐藏
        const hideTimer = setTimeout(() => {
          setShowGuide(false);
        }, 5000);
        return () => clearTimeout(hideTimer);
      }, 2000);
      return () => clearTimeout(timer);
    }
  }, []);

  const handleSearchClick = () => {
    setOpen(true);
    if (showGuide) {
      setShowGuide(false);
      localStorage.setItem(SEARCH_GUIDE_KEY, '1');
    }
  };

  // 快捷键打开/关闭
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        setOpen((prev) => !prev);
      }
      if (e.key === 'Escape' && open) {
        setOpen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [open]);

  // 打开时聚焦输入框
  useEffect(() => {
    if (open) {
      setTimeout(() => inputRef.current?.focus(), 50);
    } else {
      setKeyword('');
      setResults([]);
      setTotal(0);
      setActiveIndex(-1);
    }
  }, [open]);

  // 防抖搜索
  const doSearch = useCallback(async (kw: string) => {
    if (!kw.trim()) {
      setResults([]);
      setTotal(0);
      return;
    }
    setLoading(true);
    try {
      const data = await globalSearch(kw.trim());
      setResults(data.results);
      setTotal(data.total);
    } catch {
      setResults([]);
      setTotal(0);
    } finally {
      setLoading(false);
    }
  }, []);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setKeyword(val);
    setActiveIndex(-1);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => doSearch(val), 300);
  };

  // 键盘导航
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setActiveIndex((prev) => Math.min(prev + 1, results.length - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActiveIndex((prev) => Math.max(prev - 1, -1));
    } else if (e.key === 'Enter' && activeIndex >= 0 && results[activeIndex]) {
      e.preventDefault();
      handleSelect(results[activeIndex]);
    }
  };

  const handleSelect = (item: SearchResult) => {
    setOpen(false);
    navigate(item.link);
  };

  // 按类型分组
  const grouped = results.reduce(
    (acc, item) => {
      if (!acc[item.type]) acc[item.type] = [];
      acc[item.type].push(item);
      return acc;
    },
    {} as Record<string, SearchResult[]>
  );

  return (
    <>
      {/* 搜索触发按钮 */}
      <div className="relative">
        <button
          onClick={handleSearchClick}
          className={clsx(
            "flex items-center gap-2 px-3 py-2 text-sm text-slate-400 bg-slate-50 hover:bg-slate-100 border border-slate-200 rounded-lg transition-colors min-w-[200px] relative",
            showGuide && "ring-2 ring-primary-400/50 ring-offset-1"
          )}
        >
          <Search className={clsx("w-4 h-4", showGuide && "text-primary-500")} />
          <span className="hidden sm:inline">搜索...</span>
          <kbd className="hidden sm:inline-flex items-center gap-0.5 px-1.5 py-0.5 text-xs text-slate-400 bg-white border border-slate-200 rounded font-mono ml-auto">
            <span className="text-xs">Ctrl</span>+K
          </kbd>
          {showGuide && (
            <span className="absolute -top-1 -right-1 w-2 h-2 bg-primary-500 rounded-full animate-ping" />
          )}
        </button>

        {/* 引导气泡 */}
        {showGuide && (
          <div className="absolute top-full mt-2 right-0 sm:left-0 w-64 p-3 bg-white rounded-xl shadow-xl border border-primary-100 z-50 animate-fade-in">
            <div className="flex items-start gap-2">
              <div className="w-7 h-7 rounded-lg bg-primary-50 flex items-center justify-center flex-shrink-0">
                <Search className="w-3.5 h-3.5 text-primary-500" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-slate-800 mb-0.5">全局搜索</p>
                <p className="text-xs text-slate-500 leading-relaxed">
                  按 <kbd className="px-1 py-0.5 text-[10px] bg-slate-100 rounded font-mono">Ctrl</kbd> + <kbd className="px-1 py-0.5 text-[10px] bg-slate-100 rounded font-mono">K</kbd> 快速搜索报表、指标、冲突等内容。
                </p>
              </div>
              <button
                onClick={() => {
                  setShowGuide(false);
                  localStorage.setItem(SEARCH_GUIDE_KEY, '1');
                }}
                className="text-slate-300 hover:text-slate-500 flex-shrink-0"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* 搜索弹窗 */}
      {open && (
        <div className="fixed inset-0 z-50">
          {/* 遮罩层 */}
          <div
            className="absolute inset-0 bg-black/30 backdrop-blur-sm"
            onClick={() => setOpen(false)}
          />

          {/* 搜索面板 */}
          <div className="absolute top-[15%] left-1/2 -translate-x-1/2 w-full max-w-lg">
            <div className="bg-white rounded-xl shadow-2xl border border-slate-200 overflow-hidden">
              {/* 输入框 */}
              <div className="flex items-center gap-3 px-4 py-3 border-b border-slate-100">
                {loading ? (
                  <Loader2 className="w-5 h-5 text-primary-500 animate-spin flex-shrink-0" />
                ) : (
                  <Search className="w-5 h-5 text-slate-400 flex-shrink-0" />
                )}
                <input
                  ref={inputRef}
                  type="text"
                  value={keyword}
                  onChange={handleInputChange}
                  onKeyDown={handleKeyDown}
                  placeholder="搜索报表、报告、指标、冲突..."
                  className="flex-1 text-base text-slate-900 placeholder-slate-400 bg-transparent border-none outline-none"
                />
                {keyword && (
                  <button
                    onClick={() => {
                      setKeyword('');
                      setResults([]);
                      inputRef.current?.focus();
                    }}
                    className="p-1 rounded hover:bg-slate-100 flex-shrink-0"
                  >
                    <X className="w-4 h-4 text-slate-400" />
                  </button>
                )}
                <button
                  onClick={() => setOpen(false)}
                  className="flex-shrink-0 px-1.5 py-0.5 text-xs text-slate-400 bg-slate-100 rounded font-mono hover:bg-slate-200 hover:text-slate-600 transition-colors cursor-pointer select-none"
                  title="关闭搜索 (ESC)"
                >
                  ESC
                </button>
              </div>

              {/* 结果列表 */}
              <div className="max-h-80 overflow-y-auto">
                {loading && results.length === 0 && (
                  <div className="flex items-center justify-center py-12">
                    <Loader2 className="w-6 h-6 text-primary-500 animate-spin" />
                  </div>
                )}

                {!loading && keyword && results.length === 0 && (
                  <div className="flex flex-col items-center justify-center py-12 text-slate-400">
                    <Search className="w-8 h-8 mb-2" />
                    <p className="text-sm">未找到相关结果</p>
                  </div>
                )}

                {!loading && results.length > 0 && (
                  <div className="py-2">
                    {Object.entries(grouped).map(([type, items]) => (
                      <div key={type}>
                        <div className="px-4 py-1.5 text-xs font-medium text-slate-400 uppercase tracking-wider">
                          {items[0].type_label}
                        </div>
                        {items.map((item, idx) => {
                          const globalIdx = results.indexOf(item);
                          const Icon = TYPE_ICONS[type] || FileText;
                          const colorClass = TYPE_ICON_COLORS[type] || '';
                          return (
                            <button
                              key={`${type}-${idx}`}
                              onClick={() => handleSelect(item)}
                              className={clsx(
                                'w-full flex items-center gap-3 px-4 py-2.5 text-left transition-colors',
                                activeIndex === globalIdx
                                  ? 'bg-primary-50'
                                  : 'hover:bg-slate-50'
                              )}
                            >
                              <div
                                className={clsx(
                                  'w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0',
                                  colorClass
                                )}
                              >
                                <Icon className="w-4 h-4" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-sm font-medium text-slate-800 truncate">
                                  {item.title}
                                </p>
                                <p className="text-xs text-slate-500 truncate">
                                  {item.description}
                                </p>
                              </div>
                              <CornerDownLeft className="w-3.5 h-3.5 text-slate-300 flex-shrink-0" />
                            </button>
                          );
                        })}
                      </div>
                    ))}
                  </div>
                )}

                {/* 结果统计 */}
                {total > 0 && (
                  <div className="px-4 py-2 border-t border-slate-100 text-xs text-slate-400">
                    共找到 <span className="font-medium text-slate-600">{total}</span> 条结果
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}

export default GlobalSearch;