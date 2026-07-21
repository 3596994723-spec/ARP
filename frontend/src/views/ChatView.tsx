import { useEffect } from 'react';
import ChatSidebar from '@/components/chat/ChatSidebar';
import ChatPanel from '@/components/chat/ChatPanel';
import { useChatStore } from '@/stores/useChatStore';

function ChatView() {
  const { initConversations } = useChatStore();

  useEffect(() => {
    initConversations();
  }, [initConversations]);

  return (
    <div className="h-full flex bg-white">
      <ChatSidebar />
      <ChatPanel />
    </div>
  );
}

export default ChatView;
