import { useEffect, useState } from 'react';
import ChatSidebar from '@/components/chat/ChatSidebar';
import ChatPanel from '@/components/chat/ChatPanel';
import { useChatStore } from '@/stores/useChatStore';
import { useUIStore } from '@/stores/useUIStore';
import { X } from 'lucide-react';
import clsx from 'clsx';

function ChatView() {
  const { initConversations } = useChatStore();
  const { chatSidebarCollapsed, toggleChatSidebar } = useUIStore();
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);

  useEffect(() => {
    initConversations();
  }, [initConversations]);

  const handleNavClick = () => {
    setMobileSidebarOpen(false);
  };

  return (
    <div className="h-full flex bg-white relative overflow-hidden">
      {/* 桌面端侧边栏 */}
      <div className="hidden md:block h-full flex-shrink-0">
        <ChatSidebar />
      </div>

      {/* 移动端侧边栏抽屉 */}
      <>
        <div
          className={clsx(
            'fixed inset-0 z-40 bg-slate-900/50 backdrop-blur-sm transition-opacity duration-300 md:hidden',
            mobileSidebarOpen ? 'opacity-100' : 'opacity-0 pointer-events-none'
          )}
          onClick={() => setMobileSidebarOpen(false)}
        />
        <div
          className={clsx(
            'fixed top-0 left-0 z-50 h-full w-72 max-w-[85vw] bg-white shadow-2xl transition-transform duration-300 ease-out md:hidden',
            mobileSidebarOpen ? 'translate-x-0' : '-translate-x-full'
          )}
        >
          <div className="relative h-full">
            <button
              onClick={() => setMobileSidebarOpen(false)}
              className="absolute top-3 right-3 z-10 p-2 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors min-w-10 min-h-10 flex items-center justify-center"
            >
              <X className="w-5 h-5" />
            </button>
            <div onClick={handleNavClick}>
              <ChatSidebar alwaysShow />
            </div>
          </div>
        </div>
      </>

      {/* 主内容区 */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <ChatPanel onOpenMobileSidebar={() => setMobileSidebarOpen(true)} />
      </div>
    </div>
  );
}

export default ChatView;
