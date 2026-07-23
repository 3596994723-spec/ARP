import { useState, useRef, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useChatStore } from '@/stores/useChatStore';
import { useUIStore } from '@/stores/useUIStore';
import ChatHeader from './ChatHeader';
import WelcomeScreen from './WelcomeScreen';
import MessageBubble from './MessageBubble';
import ChatInput from './ChatInput';
import TypingIndicator from './TypingIndicator';
import type { SuggestedAction } from '@/types/chat';

interface ChatPanelProps {
  onOpenMobileSidebar?: () => void;
}

function ChatPanel({ onOpenMobileSidebar }: ChatPanelProps) {
  const { messages, isLoading, sendMessage, activeConversationId, conversations } = useChatStore();
  const { chatSidebarCollapsed, toggleChatSidebar } = useUIStore();
  const navigate = useNavigate();
  const [inputValue, setInputValue] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const activeConversation = useMemo(() => {
    return conversations.find((c) => c.id === activeConversationId);
  }, [conversations, activeConversationId]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSubmit = () => {
    if (!inputValue.trim() || isLoading) return;
    sendMessage(inputValue.trim());
    setInputValue('');
  };

  const handleQuestionClick = (question: string) => {
    sendMessage(question);
  };

  const handleCitationClick = (citationId: number) => {
    console.log('Citation clicked:', citationId);
  };

  const handleActionClick = (action: SuggestedAction) => {
    console.log('[ChatPanel] 建议操作被点击:', action);
    if (action.type === 'navigate' && action.path) {
      navigate(action.path);
    }
  };

  return (
    <div className="flex flex-col h-full bg-white flex-1 overflow-hidden">
      {/* Header */}
      <ChatHeader
        title={activeConversation?.title}
        sidebarCollapsed={chatSidebarCollapsed}
        onToggleSidebar={toggleChatSidebar}
        onOpenMobileSidebar={onOpenMobileSidebar}
      />

      {/* Messages area */}
      <div className="flex-1 overflow-y-auto">
        <div className="max-w-3xl mx-auto py-4 md:py-8 px-4 md:px-6 space-y-5">
          {messages.length === 0 ? (
            <WelcomeScreen onQuestionClick={handleQuestionClick} />
          ) : (
            <>
              {messages.map((message) => (
                <MessageBubble
                  key={message.id}
                  role={message.role as 'user' | 'assistant'}
                  content={message.content}
                  timestamp={message.timestamp}
                  citations={message.citations}
                  suggestedActions={message.suggested_actions}
                  onCitationClick={handleCitationClick}
                  onActionClick={handleActionClick}
                />
              ))}

              {isLoading && <TypingIndicator />}

              <div ref={messagesEndRef} />
            </>
          )}
        </div>
      </div>

      {/* Input area */}
      <ChatInput
        value={inputValue}
        onChange={setInputValue}
        onSubmit={handleSubmit}
        isLoading={isLoading}
        placeholder="输入您的问题，按 Enter 发送，Shift+Enter 换行..."
      />
    </div>
  );
}

export default ChatPanel;
