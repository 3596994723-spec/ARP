import { PanelLeft, MoreHorizontal, Menu, Sparkles } from 'lucide-react';

interface ChatHeaderProps {
  title?: string;
  sidebarCollapsed: boolean;
  onToggleSidebar?: () => void;
  onOpenMobileSidebar?: () => void;
  showAgentBadge?: boolean;
}

function ChatHeader({ title, sidebarCollapsed, onToggleSidebar, onOpenMobileSidebar, showAgentBadge = true }: ChatHeaderProps) {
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
        <div className="flex items-center gap-2 min-w-0">
          <h1 className="text-sm md:text-base font-medium text-slate-800 truncate">
            {title || '新对话'}
          </h1>
          {/* TRAE智能体标签 */}
          {showAgentBadge && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-gradient-to-r from-primary-50 to-accent-50 border border-primary-100 flex-shrink-0">
              <Sparkles className="w-3 h-3 text-primary-500" />
              <span className="text-[10px] font-medium text-primary-600">TRAE智能体</span>
            </span>
          )}
        </div>
      </div>

      <div className="flex items-center gap-1 flex-shrink-0">
        <button
          onClick={onToggleSidebar}
          className="w-11 h-11 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors hidden md:flex"
          title={sidebarCollapsed ? '展开对话列表' : '收起对话列表'}
        >
          <PanelLeft className="w-5 h-5" />
        </button>
        <button
          className="w-11 h-11 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors"
          title="更多操作"
        >
          <MoreHorizontal className="w-5 h-5" />
        </button>
      </div>
    </div>
  );
}

export default ChatHeader;
