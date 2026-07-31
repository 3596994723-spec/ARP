import { Plus, MessageSquare, Trash2, Search, Info, Sparkles, Pin, PinOff } from 'lucide-react';
import { useChatStore } from '@/stores/useChatStore';
import { useUIStore } from '@/stores/useUIStore';
import { useUploadStore } from '@/stores/useUploadStore';
import { formatRelativeTime } from '@/utils/format';
import clsx from 'clsx';
import { useState, useMemo } from 'react';
import AboutModal from '@/components/common/AboutModal';

interface ChatSidebarProps {
  alwaysShow?: boolean;
}

function ChatSidebar({ alwaysShow = false }: ChatSidebarProps) {
  const { conversations, activeConversationId, createConversation, selectConversation, deleteConversation, pinConversation, unpinConversation } = useChatStore();
  const { currentTaskId } = useUploadStore();
  const { chatSidebarCollapsed } = useUIStore();
  const [searchQuery, setSearchQuery] = useState('');
  const [aboutOpen, setAboutOpen] = useState(false);

  const handleNewConversation = () => {
    createConversation(currentTaskId ?? undefined);
  };

  const handleTogglePin = (convId: number, isPinned: boolean, e: React.MouseEvent) => {
    e.stopPropagation();
    if (isPinned) {
      unpinConversation(convId);
    } else {
      pinConversation(convId);
    }
  };

  const filteredConversations = useMemo(() => {
    const filtered = conversations.filter((c) => {
      const query = searchQuery.toLowerCase();
      return (
        c.title.toLowerCase().includes(query) ||
        (c.last_message && c.last_message.toLowerCase().includes(query))
      );
    });
    // 置顶的对话排在前面
    return filtered.sort((a, b) => {
      if ((a as any).is_pinned && !(b as any).is_pinned) return -1;
      if (!(a as any).is_pinned && (b as any).is_pinned) return 1;
      return 0;
    });
  }, [conversations, searchQuery]);

  return (
    <div
      className={clsx(
        'bg-white border-r border-slate-200 flex flex-col h-full transition-all duration-300 ease-in-out flex-shrink-0',
        alwaysShow ? 'flex' : 'hidden md:flex',
        chatSidebarCollapsed ? 'w-16' : 'w-72'
      )}
    >
      {/* New chat button */}
      <div className={clsx('border-b border-slate-200', chatSidebarCollapsed ? 'p-3' : 'p-4')}>
        {chatSidebarCollapsed ? (
          <button
            onClick={handleNewConversation}
            className="w-10 h-10 mx-auto flex items-center justify-center bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-colors"
            title="新建对话"
          >
            <Plus className="w-5 h-5" />
          </button>
        ) : (
          <button
            onClick={handleNewConversation}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-white border border-slate-200 text-slate-700 rounded-lg hover:bg-slate-50 hover:border-slate-300 transition-colors font-medium text-sm"
          >
            <Plus className="w-4 h-4" />
            新建对话
          </button>
        )}
      </div>

      {/* Search - hidden when collapsed */}
      {!chatSidebarCollapsed && (
        <div className="p-2">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="搜索对话..."
              className="w-full pl-9 pr-3 py-2 text-sm bg-white border border-slate-200 rounded-lg focus:outline-none focus:border-primary-300 focus:ring-2 focus:ring-primary-500/10 transition-all"
            />
          </div>
        </div>
      )}

      {/* Conversation list */}
      <div className="flex-1 overflow-y-auto min-h-0">
        <div className="px-2 py-2">
        {filteredConversations.length === 0 ? (
          <div className={clsx('text-center text-sm text-slate-400', chatSidebarCollapsed ? 'py-4' : 'py-8')}>
            {chatSidebarCollapsed ? '—' : '暂无对话记录'}
          </div>
        ) : (
          <div className={clsx('space-y-0.5', chatSidebarCollapsed && 'flex flex-col items-center')}>
            {filteredConversations.map((conv) => {
              const isActive = activeConversationId === conv.id;
              return (
                <div
                  key={conv.id}
                  className={clsx(
                    'group relative cursor-pointer transition-colors duration-150',
                    chatSidebarCollapsed
                      ? 'w-10 h-10 flex items-center justify-center rounded-lg'
                      : 'rounded-lg',
                    isActive
                      ? chatSidebarCollapsed
                        ? 'bg-primary-500 text-white'
                        : 'bg-slate-50 border-l-2 border-primary-500 pl-[10px]'
                      : chatSidebarCollapsed
                        ? 'hover:bg-slate-100 text-slate-500'
                        : 'hover:bg-slate-50 border-l-2 border-transparent pl-3'
                  )}
                  onClick={() => selectConversation(conv.id)}
                  title={chatSidebarCollapsed ? conv.title : undefined}
                >
                  {chatSidebarCollapsed ? (
                    <MessageSquare className={clsx('w-5 h-5', isActive ? 'text-white' : 'text-slate-500')} />
                  ) : (
                    <>
                      <div className="flex items-start gap-3 py-2.5 pr-3">
                        <div
                          className={clsx(
                            'w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0',
                            isActive
                              ? 'bg-primary-100 text-primary-600'
                              : 'bg-slate-100 text-slate-500'
                          )}
                        >
                          <MessageSquare className="w-4 h-4" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-1">
                            {(conv as any).is_pinned && (
                              <Pin className="w-3 h-3 text-amber-500 flex-shrink-0" />
                            )}
                            <p className="text-sm font-medium text-slate-800 truncate">{conv.title}</p>
                          </div>
                          <p className="text-xs text-slate-500 truncate mt-0.5">{conv.last_message}</p>
                          <p className="text-xs text-slate-400 mt-1">
                            {formatRelativeTime(conv.last_message_time)}
                          </p>
                        </div>
                      </div>

                      {/* Actions */}
                      <div className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity flex items-center gap-0.5">
                        <button
                          onClick={(e) => handleTogglePin(conv.id, (conv as any).is_pinned, e)}
                          className={clsx(
                            'p-1.5 rounded-md transition-colors',
                            (conv as any).is_pinned
                              ? 'text-amber-500 hover:bg-amber-50'
                              : 'text-slate-400 hover:text-amber-500 hover:bg-amber-50'
                          )}
                          title={(conv as any).is_pinned ? '取消置顶' : '置顶对话'}
                        >
                          {(conv as any).is_pinned ? <PinOff className="w-3.5 h-3.5" /> : <Pin className="w-3.5 h-3.5" />}
                        </button>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            deleteConversation(conv.id);
                          }}
                          className="p-1.5 rounded-md text-slate-400 hover:text-red-500 hover:bg-red-50 transition-colors"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </>
                  )}
                </div>
              );
            })}
          </div>
        )}
        </div>
      </div>

      {/* Footer */}
      <div className="border-t border-slate-200">
        {chatSidebarCollapsed ? (
          <div className="p-3 flex flex-col items-center gap-2">
            <button
              onClick={() => setAboutOpen(true)}
              className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center text-slate-400 hover:bg-slate-200 hover:text-slate-600 transition-colors"
              title="关于审报通"
            >
              <Info className="w-4 h-4" />
            </button>
            <div className="w-8 h-8 rounded-lg bg-slate-50 flex items-center justify-center text-slate-300" title={`共 ${conversations.length} 个对话`}>
              <MessageSquare className="w-4 h-4" />
            </div>
          </div>
        ) : (
          <div className="p-3 space-y-2">
            {/* 关于入口 */}
            <button
              onClick={() => setAboutOpen(true)}
              className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs text-slate-500 hover:bg-slate-50 hover:text-slate-700 transition-colors"
            >
              <div className="w-6 h-6 rounded-md bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center flex-shrink-0">
                <Sparkles className="w-3 h-3 text-white" />
              </div>
              <div className="flex-1 text-left min-w-0">
                <div className="font-medium text-slate-600">关于审报通</div>
                <div className="text-[10px] text-slate-400">Powered by TRAE</div>
              </div>
              <Info className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
            </button>
            {/* 对话统计 */}
            <div className="text-xs text-slate-400 text-center pt-1 border-t border-slate-100">
              共 <span className="font-medium text-slate-500">{conversations.length}</span> 个对话
            </div>
          </div>
        )}
      </div>

      {/* 关于模态框 */}
      <AboutModal open={aboutOpen} onClose={() => setAboutOpen(false)} />
    </div>
  );
}

export default ChatSidebar;
