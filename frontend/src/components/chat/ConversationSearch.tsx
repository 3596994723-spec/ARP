import { useState, useRef, useEffect, useCallback } from 'react';
import { Search, MessageSquare, ChevronRight } from 'lucide-react';
import { searchConversations, type SearchConversationResult } from '@/api/chat';
import { formatRelativeTime } from '@/utils/format';

interface ConversationSearchProps {
  isOpen: boolean;
  onClose: () => void;
  onSelect: (conversationId: number) => void;
}

function ConversationSearch({ isOpen, onClose, onSelect }: ConversationSearchProps) {
  const [keyword, setKeyword] = useState('');
  const [results, setResults] = useState<SearchConversationResult[]>([]);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [loading, setLoading] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout>>();

  useEffect(() => {
    if (isOpen) {
      setTimeout(() => inputRef.current?.focus(), 50);
      setKeyword('');
      setResults([]);
      setSelectedIndex(0);
    }
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) return;
    const handleGlobalKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        onClose();
      }
    };
    document.addEventListener('keydown', handleGlobalKeyDown);
    return () => document.removeEventListener('keydown', handleGlobalKeyDown);
  }, [isOpen, onClose]);

  const doSearch = useCallback(
    async (kw: string) => {
      if (!kw.trim()) {
        setResults([]);
        return;
      }
      setLoading(true);
      try {
        const data = await searchConversations(kw);
        setResults(data);
        setSelectedIndex(0);
      } catch (error) {
        console.error('搜索对话失败:', error);
        setResults([]);
      } finally {
        setLoading(false);
      }
    },
    []
  );

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setKeyword(val);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => doSearch(val), 300);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex((prev) => Math.min(prev + 1, results.length - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex((prev) => Math.max(prev - 1, 0));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (results.length > 0 && results[selectedIndex]) {
        handleSelect(results[selectedIndex].id);
      }
    } else if (e.key === 'Escape') {
      onClose();
    }
  };

  const handleSelect = (conversationId: number) => {
    onSelect(conversationId);
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-[15vh]">
      <div className="absolute inset-0 bg-black/30" onClick={onClose} />

      <div className="relative w-full max-w-[520px] mx-4 bg-white rounded-xl shadow-2xl border border-slate-200 overflow-hidden">
        <div className="flex items-center gap-3 px-4 py-3 border-b border-slate-100">
          <Search className="w-5 h-5 text-slate-400 flex-shrink-0" />
          <input
            ref={inputRef}
            type="text"
            value={keyword}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
            placeholder="搜索对话内容..."
            className="flex-1 text-sm text-slate-700 bg-transparent focus:outline-none placeholder:text-slate-400"
          />
          {keyword && (
            <button
              onClick={() => {
                setKeyword('');
                setResults([]);
                inputRef.current?.focus();
              }}
              className="text-xs text-slate-400 hover:text-slate-600 px-2 py-0.5 rounded"
            >
              清除
            </button>
          )}
          <kbd
            onClick={onClose}
            className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded text-[10px] font-medium text-slate-400 bg-slate-100 border border-slate-200 cursor-pointer hover:bg-slate-200 hover:text-slate-600 transition-colors select-none"
            title="关闭搜索 (ESC)"
          >
            ESC
          </kbd>
        </div>

        <div className="max-h-[380px] overflow-y-auto">
          {loading ? (
            <div className="flex flex-col items-center justify-center py-12 text-slate-400">
              <div className="w-6 h-6 border-2 border-slate-200 border-t-blue-500 rounded-full animate-spin mb-3" />
              <p className="text-sm">搜索中...</p>
            </div>
          ) : keyword.trim() && results.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-slate-400">
              <Search className="w-8 h-8 mb-3 opacity-50" />
              <p className="text-sm">未找到匹配的对话内容</p>
              <p className="text-xs mt-1">尝试使用不同的关键词</p>
            </div>
          ) : !keyword.trim() ? (
            <div className="flex flex-col items-center justify-center py-12 text-slate-400">
              <MessageSquare className="w-8 h-8 mb-3 opacity-50" />
              <p className="text-sm">输入关键词搜索对话内容</p>
            </div>
          ) : (
            <div className="py-1">
              {results.map((item, index) => (
                <button
                  key={item.id}
                  onClick={() => handleSelect(item.id)}
                  className={`
                    w-full flex items-start gap-3 px-4 py-3 text-left transition-colors
                    ${index === selectedIndex ? 'bg-slate-50' : 'hover:bg-slate-50/50'}
                  `}
                >
                  <div className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center flex-shrink-0 mt-0.5">
                    <MessageSquare className="w-4 h-4 text-slate-500" />
                  </div>

                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-medium text-slate-800 truncate">
                        {item.title}
                      </p>
                      {item.match_count > 1 && (
                        <span className="text-[10px] text-slate-400 bg-slate-100 px-1.5 py-0.5 rounded-full flex-shrink-0">
                          {item.match_count}条匹配
                        </span>
                      )}
                    </div>

                    {item.matched_messages && item.matched_messages.length > 0 && (
                      <div className="mt-1 space-y-0.5">
                        {item.matched_messages.slice(0, 2).map((msg) => (
                          <p
                            key={msg.id}
                            className="text-xs text-slate-500 truncate"
                          >
                            {highlightKeyword(msg.content, keyword)}
                          </p>
                        ))}
                      </div>
                    )}

                    {item.last_message_time && (
                      <p className="text-[10px] text-slate-400 mt-1">
                        {formatRelativeTime(item.last_message_time)}
                      </p>
                    )}
                  </div>

                  <ChevronRight className="w-4 h-4 text-slate-300 flex-shrink-0 mt-1" />
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function highlightKeyword(content: string, keyword: string): React.ReactNode {
  if (!keyword.trim()) return content;
  
  const lowerContent = content.toLowerCase();
  const lowerKw = keyword.toLowerCase();
  const idx = lowerContent.indexOf(lowerKw);
  
  if (idx === -1) return content.slice(0, 80) + (content.length > 80 ? '...' : '');
  
  const start = Math.max(0, idx - 20);
  const end = Math.min(content.length, idx + keyword.length + 40);
  const before = content.slice(start, idx);
  const match = content.slice(idx, idx + keyword.length);
  const after = content.slice(idx + keyword.length, end);
  
  return (
    <>
      {start > 0 && '...'}
      {before}
      <mark className="bg-yellow-100 text-yellow-800 rounded px-0.5">{match}</mark>
      {after}
      {end < content.length && '...'}
    </>
  );
}

export default ConversationSearch;