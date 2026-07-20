import { PanelLeft, MoreHorizontal } from 'lucide-react';

interface ChatHeaderProps {
  title?: string;
  sidebarCollapsed: boolean;
  onToggleSidebar?: () => void;
}

function ChatHeader({ title, sidebarCollapsed, onToggleSidebar }: ChatHeaderProps) {
  return (
    <div className="h-12 px-4 border-b border-slate-100 flex items-center justify-between bg-white flex-shrink-0">
      {/* Left: title */}
      <div className="flex items-center gap-2">
        <h1 className="text-sm font-medium text-slate-800 truncate">
          {title || '新对话'}
        </h1>
      </div>

      {/* Right: actions */}
      <div className="flex items-center gap-1">
        <button
          onClick={onToggleSidebar}
          className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors"
          title={sidebarCollapsed ? '展开对话列表' : '收起对话列表'}
        >
          <PanelLeft className="w-4 h-4" />
        </button>
        <button
          className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors"
          title="更多操作"
        >
          <MoreHorizontal className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}

export default ChatHeader;
