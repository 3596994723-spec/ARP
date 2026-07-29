import { useState, useRef, useEffect, useCallback } from 'react';
import { PanelLeft, MoreHorizontal, Menu, Sparkles, Bot, ChevronDown, Check, Search, Pencil, Trash2, X } from 'lucide-react';
import { useChatStore } from '@/stores/useChatStore';
import { useSystemStore } from '@/stores/useSystemStore';
import { useUIStore } from '@/stores/useUIStore';
import type { ChatEngine } from '@/types';
import clsx from 'clsx';

interface ChatHeaderProps {
  title?: string;
  sidebarCollapsed: boolean;
  onToggleSidebar?: () => void;
  onOpenMobileSidebar?: () => void;
  onSearchOpen?: () => void;
  showAgentBadge?: boolean;
}

const engineOptions: { value: ChatEngine; label: string; icon: typeof Sparkles; color: string; desc: string }[] = [
  { value: 'local', label: 'TRAE智能体', icon: Sparkles, color: 'from-primary-50 to-accent-50 border-primary-100 text-primary-600', desc: '本地运行，数据安全，专业财务分析' },
  { value: 'coze', label: '扣子智能体', icon: Bot, color: 'from-violet-50 to-indigo-50 border-violet-200 text-violet-600', desc: '云端引擎，通用知识，多模态能力' },
];

function ChatHeader({ title, sidebarCollapsed, onToggleSidebar, onOpenMobileSidebar, onSearchOpen, showAgentBadge = true }: ChatHeaderProps) {
  const { currentEngine, switchEngine, activeConversationId, renameConversation, deleteConversation } = useChatStore();
  const { config } = useSystemStore();
  const { showToast } = useUIStore();
  const [moreMenuOpen, setMoreMenuOpen] = useState(false);
  const moreMenuRef = useRef<HTMLDivElement>(null);
  const [editingTitle, setEditingTitle] = useState(false);
  const [editTitleValue, setEditTitleValue] = useState('');
  const [savingTitle, setSavingTitle] = useState(false);
  const titleInputRef = useRef<HTMLInputElement>(null);

  const cozeEnabled = config?.coze_enabled ?? false;
  const currentOption = engineOptions.find((o) => o.value === currentEngine) || engineOptions[0];

  // 点击外部关闭更多菜单
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (moreMenuRef.current && !moreMenuRef.current.contains(event.target as Node)) {
        setMoreMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // 编辑标题时自动聚焦
  useEffect(() => {
    if (editingTitle) {
      setTimeout(() => titleInputRef.current?.focus(), 50);
    }
  }, [editingTitle]);

  const handleEngineChange = (engine: ChatEngine) => {
    switchEngine(engine);
    setMoreMenuOpen(false);
  };

  // 开始编辑标题
  const handleStartEditTitle = useCallback(() => {
    setEditTitleValue(title || '');
    setEditingTitle(true);
    setMoreMenuOpen(false);
  }, [title]);

  // 保存标题
  const handleSaveTitle = useCallback(async () => {
    if (!activeConversationId || !editTitleValue.trim()) return;
    setSavingTitle(true);
    try {
      const success = await renameConversation(activeConversationId, editTitleValue.trim());
      if (success) {
        showToast('对话名称已更新', 'success');
        setEditingTitle(false);
      } else {
        showToast('保存失败，请重试', 'error');
      }
    } catch {
      showToast('保存失败，请重试', 'error');
    } finally {
      setSavingTitle(false);
    }
  }, [activeConversationId, editTitleValue, renameConversation, showToast]);

  // 取消编辑标题
  const handleCancelEditTitle = useCallback(() => {
    setEditingTitle(false);
    setEditTitleValue('');
  }, []);

  // 删除当前对话
  const handleDeleteConversation = useCallback(() => {
    if (!activeConversationId) return;
    if (confirm('确定要删除这个对话吗？此操作不可撤销。')) {
      deleteConversation(activeConversationId);
      showToast('对话已删除', 'success');
      setMoreMenuOpen(false);
    }
  }, [activeConversationId, deleteConversation, showToast]);

  // 标题编辑框键盘事件
  const handleTitleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      handleSaveTitle();
    } else if (e.key === 'Escape') {
      e.preventDefault();
      handleCancelEditTitle();
    }
  };

  return (
    <div className="h-14 px-3 md:px-4 border-b border-slate-100 flex items-center justify-between bg-white flex-shrink-0">
      <div className="flex items-center gap-2 min-w-0 flex-1">
        {/* 移动端菜单按钮 */}
        <button
          onClick={onOpenMobileSidebar}
          className="w-10 h-10 rounded-lg flex items-center justify-center text-slate-500 hover:text-slate-700 hover:bg-slate-100 transition-colors md:hidden flex-shrink-0"
          title="对话列表"
        >
          <Menu className="w-5 h-5" />
        </button>
        <div className="flex items-center gap-2 min-w-0 flex-1">
          {editingTitle ? (
            <div className="flex items-center gap-2 flex-1 min-w-0">
              <input
                ref={titleInputRef}
                type="text"
                value={editTitleValue}
                onChange={(e) => setEditTitleValue(e.target.value)}
                onKeyDown={handleTitleKeyDown}
                onBlur={handleSaveTitle}
                className="flex-1 min-w-0 px-3 py-1.5 text-sm md:text-base font-medium border border-primary-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500 bg-white"
                maxLength={200}
                disabled={savingTitle}
              />
              <button
                onClick={handleSaveTitle}
                disabled={savingTitle || !editTitleValue.trim()}
                className="p-1.5 text-green-600 hover:bg-green-50 rounded-lg transition-colors disabled:opacity-50 flex-shrink-0"
                title="保存"
              >
                <Check className="w-4 h-4" />
              </button>
              <button
                onClick={handleCancelEditTitle}
                className="p-1.5 text-slate-400 hover:bg-slate-100 rounded-lg transition-colors flex-shrink-0"
                title="取消"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <button
              onClick={handleStartEditTitle}
              className="flex items-center gap-2 min-w-0 group"
              title="点击修改对话名称"
            >
              <h1 className="text-sm md:text-base font-medium text-slate-800 truncate">
                {title || '新对话'}
              </h1>
              <Pencil className="w-3.5 h-3.5 text-slate-300 group-hover:text-slate-500 transition-colors flex-shrink-0" />
            </button>
          )}
        </div>
      </div>

      <div className="flex items-center gap-1 flex-shrink-0">
        <button
          onClick={onSearchOpen}
          className="w-11 h-11 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors"
          title="搜索对话内容 (Ctrl+K)"
        >
          <Search className="w-5 h-5" />
        </button>
        <button
          onClick={onToggleSidebar}
          className="w-11 h-11 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors hidden md:flex"
          title={sidebarCollapsed ? '展开对话列表' : '收起对话列表'}
        >
          <PanelLeft className="w-5 h-5" />
        </button>
        {/* 更多操作按钮 */}
        <div className="relative flex-shrink-0" ref={moreMenuRef}>
          <button
            onClick={() => setMoreMenuOpen(!moreMenuOpen)}
            className={clsx(
              'w-11 h-11 rounded-lg flex items-center justify-center transition-colors',
              moreMenuOpen
                ? 'bg-slate-100 text-slate-600'
                : 'text-slate-400 hover:text-slate-600 hover:bg-slate-50'
            )}
            title="更多操作"
          >
            <MoreHorizontal className="w-5 h-5" />
          </button>

          {/* 下拉菜单 */}
          {moreMenuOpen && (
            <div className="absolute top-full right-0 mt-1 w-56 bg-white rounded-lg shadow-lg border border-slate-200 py-1 z-50 overflow-hidden">
              {/* 智能体引擎切换区域 */}
              {showAgentBadge && cozeEnabled && (
                <>
                  <div className="px-3 py-2 border-b border-slate-100">
                    <div className="text-xs font-medium text-slate-500">切换智能体引擎</div>
                  </div>
                  {engineOptions.map((option) => {
                    const OptionIcon = option.icon;
                    const isActive = currentEngine === option.value;
                    return (
                      <button
                        key={option.value}
                        onClick={() => handleEngineChange(option.value)}
                        className={clsx(
                          'w-full px-3 py-2.5 flex items-start gap-2.5 text-left transition-colors',
                          isActive ? 'bg-slate-50' : 'hover:bg-slate-50'
                        )}
                      >
                        <div className={clsx(
                          'w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0',
                          option.value === 'local' ? 'bg-primary-50' : 'bg-violet-50'
                        )}>
                          <OptionIcon className={clsx(
                            'w-4 h-4',
                            option.value === 'local' ? 'text-primary-500' : 'text-violet-500'
                          )} />
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className={clsx(
                            'text-sm font-medium',
                            isActive ? 'text-slate-800' : 'text-slate-700'
                          )}>
                            {option.label}
                          </div>
                          <div className="text-xs text-slate-500 mt-0.5 line-clamp-2">
                            {option.desc}
                          </div>
                        </div>
                        {isActive && <Check className="w-4 h-4 text-primary-500 flex-shrink-0 mt-1" />}
                      </button>
                    );
                  })}
                  <div className="px-3 py-2 border-t border-b border-slate-100 bg-slate-50/50">
                    <div className="text-[11px] text-slate-400 leading-relaxed">
                      核心财务分析建议使用 TRAE 智能体，确保数据安全
                    </div>
                  </div>
                </>
              )}

              {/* 单引擎模式：显示当前引擎标签 */}
              {showAgentBadge && !cozeEnabled && (
                <div className="px-3 py-2 border-b border-slate-100">
                  <div className="flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-primary-500" />
                    <span className="text-sm text-slate-700">TRAE智能体</span>
                  </div>
                </div>
              )}

              {/* 重命名对话 */}
              <button
                onClick={handleStartEditTitle}
                className="w-full px-3 py-2 flex items-center gap-2.5 text-left text-sm text-slate-700 hover:bg-slate-50 transition-colors"
              >
                <Pencil className="w-4 h-4 text-slate-400" />
                <span>重命名对话</span>
              </button>

              {/* 删除对话 */}
              <button
                onClick={handleDeleteConversation}
                className="w-full px-3 py-2 flex items-center gap-2.5 text-left text-sm text-red-600 hover:bg-red-50 transition-colors"
              >
                <Trash2 className="w-4 h-4" />
                <span>删除对话</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default ChatHeader;
