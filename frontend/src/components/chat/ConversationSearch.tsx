import { useState, useRef, useEffect, useCallback } from 'react';
import { Search, MessageSquare, ChevronRight } from 'lucide-react';
import { useChatStore } from '@/stores/useChatStore';
import { formatRelativeTime } from '@/utils/format';
import type { ChatMessage } from '@/types';

interface SearchResultItem {
  conversationId: number;
  title: string;
  lastMessageTime: string | null;
  matchedMessages: { id: number; content: string }[];
  matchCount: number;
}

interface ConversationSearchProps {
  isOpen: boolean;
  onClose: () => void;
  onSelect: (conversationId: number) => void;
}

function ConversationSearch({ isOpen, onClose, onSelect }: ConversationSearchProps) {
  const [keyword, setKeyword] = useState('');
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout>>();
  const { conversations, messages } = useChatStore();

  // 打开时聚焦输入框 + 全局 ESC 监听
  useEffect(() => {
    if (isOpen) {
      setTimeout(() => inputRef.current?.focus(), 50);
      setKeyword('');
      setResults([]);
      setSelectedIndex(0);
    }
  }, [isOpen]);

  // 全局键盘监听：确保 ESC 在任何焦点状态下都能关闭搜索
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
    (kw: string) => {
      if (!kw.trim()) {
        setResults([]);
        return;
      }

      const lowerKw = kw.toLowerCase();
      const items: SearchResultItem[] = [];

      for (const conv of conversations) {
        // 搜索对话标题
        const titleMatch = conv.title.toLowerCase().includes(lowerKw);
        const lastMsgMatch = conv.last_message?.toLowerCase().includes(lowerKw);

        // 搜索当前对话的完整消息
        const matchedMsgs = messages
          .filter((m: ChatMessage) => m.content.toLowerCase().includes(lowerKw))
          .map((m: ChatMessage) => ({ id: m.id, content: truncateContent(m.content, lowerKw) }));

        const matchCount = matchedMsgs.length + (titleMatch ? 1 : 0) + (lastMsgMatch ? 1 : 0);

        if (matchCount > 0) {
          items.push({
            conversationId: conv.id,
            title: conv.title,
            lastMessageTime: conv.last_message_time,
            matchedMessages: matchedMsgs.slice(0, 3),
            matchCount,
          });
        }
      }

      setResults(items);
      setSelectedIndex(0);
    },
    [conversations, messages]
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
        handleSelect(results[selectedIndex].conversationId);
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
      {/* 遮罩 */}
      <div className="absolute inset-0 bg-black/30" onClick={onClose} />

      {/* 搜索面板 */}
      <div className="relative w-full max-w-[520px] mx-4 bg-white rounded-xl shadow-2xl border border-slate-200 overflow-hidden">
        {/* 搜索输入框 */}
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

        {/* 搜索结果 */}
        <div className="max-h-[380px] overflow-y-auto">
          {keyword.trim() && results.length === 0 ? (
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
                  key={item.conversationId}
                  onClick={() => handleSelect(item.conversationId)}
                  className={`
                    w-full flex items-start gap-3 px-4 py-3 text-left transition-colors
                    ${index === selectedIndex ? 'bg-slate-50' : 'hover:bg-slate-50/50'}
                  `}
                >
                  {/* 对话图标 */}
                  <div className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center flex-shrink-0 mt-0.5">
                    <MessageSquare className="w-4 h-4 text-slate-500" />
                  </div>

                  {/* 内容 */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-medium text-slate-800 truncate">
                        {item.title}
                      </p>
                      {item.matchCount > 1 && (
                        <span className="text-[10px] text-slate-400 bg-slate-100 px-1.5 py-0.5 rounded-full flex-shrink-0">
                          {item.matchCount}条匹配
                        </span>
                      )}
                    </div>

                    {/* 匹配的消息预览 */}
                    {item.matchedMessages.length > 0 && (
                      <div className="mt-1 space-y-0.5">
                        {item.matchedMessages.map((msg) => (
                          <p
                            key={msg.id}
                            className="text-xs text-slate-500 truncate"
                            dangerouslySetInnerHTML={{ __html: msg.content }}
                          />
                        ))}
                      </div>
                    )}

                    {/* 时间 */}
                    {item.lastMessageTime && (
                      <p className="text-[10px] text-slate-400 mt-1">
                        {formatRelativeTime(item.lastMessageTime)}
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

/** 截取关键词周围的文本内容 */
function truncateContent(content: string, keyword: string): string {
  const lowerContent = content.toLowerCase();
  const idx = lowerContent.indexOf(keyword);
  if (idx === -1) return content.slice(0, 80);

  const start = Math.max(0, idx - 20);
  const end = Math.min(content.length, idx + keyword.length + 40);
  let preview = content.slice(start, end);

  // 高亮关键词
  const lowerPreview = preview.toLowerCase();
  const kwIdx = lowerPreview.indexOf(keyword);
  if (kwIdx >= 0) {
    preview =
      preview.slice(0, kwIdx) +
      `<mark class="bg-yellow-100 text-yellow-800 rounded px-0.5">${preview.slice(kwIdx, kwIdx + keyword.length)}</mark>` +
      preview.slice(kwIdx + keyword.length);
  }

  return (start > 0 ? '...' : '') + preview + (end < content.length ? '...' : '');
}

export default ConversationSearch;