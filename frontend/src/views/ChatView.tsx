import ChatSidebar from '@/components/chat/ChatSidebar';
import ChatPanel from '@/components/chat/ChatPanel';

function ChatView() {
  return (
    <div className="h-full flex bg-white">
      <ChatSidebar />
      <ChatPanel />
    </div>
  );
}

export default ChatView;
