import { useState, useRef, useEffect, useMemo, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { HelpCircle, Search, Sparkles } from 'lucide-react';
import { useChatStore } from '@/stores/useChatStore';
import { useUIStore } from '@/stores/useUIStore';
import { useReportStore } from '@/stores/useReportStore';
import { useUploadStore } from '@/stores/useUploadStore';
import ChatHeader from './ChatHeader';
import WelcomeScreen from './WelcomeScreen';
import MessageBubble from './MessageBubble';
import ChatInput from './ChatInput';
import TypingIndicator from './TypingIndicator';
import ConversationSearch from './ConversationSearch';
import CitationDrawer from '@/components/report/CitationDrawer';
import type { SuggestedAction } from '@/types/chat';

interface ChatPanelProps {
  onOpenMobileSidebar?: () => void;
}

function ChatPanel({ onOpenMobileSidebar }: ChatPanelProps) {
  const { messages, isLoading, sendMessage, activeConversationId, conversations, selectConversation, currentThinking, isThinking, currentRagResults, retryLastMessage, quickQuestions, quickQuestionsLoading, fetchQuickQuestions, activeTaskId } = useChatStore();
  const { chatSidebarCollapsed, toggleChatSidebar } = useUIStore();
  const { openCitationDetail } = useReportStore();
  const { files, clearFiles } = useUploadStore();
  const navigate = useNavigate();
  const [inputValue, setInputValue] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [searchOpen, setSearchOpen] = useState(false);

  const activeConversation = useMemo(() => {
    return conversations.find((c) => c.id === activeConversationId);
  }, [conversations, activeConversationId]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  useEffect(() => {
    fetchQuickQuestions(activeTaskId ?? undefined);
  }, [fetchQuickQuestions, activeTaskId]);

  const handleSubmit = (taskId?: number) => {
    if (!inputValue.trim() || isLoading) return;
    const attachedFiles = files.length > 0
      ? files.map(f => ({ file_id: f.file_id, original_filename: f.original_filename, file_size: f.file_size, file_type: f.file_type }))
      : undefined;
    sendMessage(inputValue.trim(), taskId, attachedFiles);
    setInputValue('');
    // 发送后清除输入区域的文件列表（文件已附加到消息中）
    if (attachedFiles && attachedFiles.length > 0) {
      clearFiles();
    }
  };

  const handleQuestionClick = (question: string) => {
    sendMessage(question);
  };

  const handleCitationClick = (citationId: number) => {
    openCitationDetail(citationId);
  };

  const handleActionClick = (action: SuggestedAction) => {
    console.log('[ChatPanel] 建议操作被点击:', action);
    if (action.type === 'navigate' && action.path) {
      navigate(action.path);
    }
  };

  const handleUploadComplete = (taskId: number) => {
    navigate(`/dashboard/${taskId}`);
  };

  // Ctrl+K 打开搜索
  const handleKeyDown = useCallback((e: KeyboardEvent) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
      e.preventDefault();
      setSearchOpen((prev) => !prev);
    }
  }, []);

  useEffect(() => {
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);

  const handleSearchSelect = (conversationId: number) => {
    selectConversation(conversationId);
  };

  return (
    <div className="flex flex-col h-full bg-white flex-1 overflow-hidden">
      {/* Header */}
      <ChatHeader
        title={activeConversation?.title}
        sidebarCollapsed={chatSidebarCollapsed}
        onToggleSidebar={toggleChatSidebar}
        onOpenMobileSidebar={onOpenMobileSidebar}
        onSearchOpen={() => setSearchOpen(true)}
      />

      {/* Messages area */}
      <div className="flex-1 overflow-y-auto">
        <div className="max-w-3xl mx-auto py-4 md:py-8 px-4 md:px-6 space-y-5">
          {messages.length === 0 ? (
            <WelcomeScreen 
              onQuestionClick={handleQuestionClick}
              quickQuestions={quickQuestions}
              isLoading={quickQuestionsLoading}
            />
          ) : (
            <>
              {messages.map((message, index) => {
                // 只有最后一条AI消息且正在流式输出时显示思考面板
                const isLastAIMessage = message.role === 'assistant' && index === messages.length - 1;
                const showThinking = isLastAIMessage && currentThinking;
                const showRag = isLastAIMessage && currentRagResults.length > 0;
                const isError = !!message.error_message;
                return (
                  <div key={message.id}>
                    <MessageBubble
                      role={message.role as 'user' | 'assistant'}
                      content={message.content}
                      timestamp={message.timestamp}
                      citations={message.citations}
                      suggestedActions={message.suggested_actions}
                      attachedFiles={message.attachedFiles}
                      thinkingContent={showThinking ? currentThinking : undefined}
                      isThinking={showThinking ? isThinking : false}
                      ragResults={showRag ? currentRagResults : undefined}
                      toolCalls={message.tool_calls}
                      isError={isError}
                      errorCode={message.error_code}
                      errorSuggestion={message.error_suggestion}
                      errorRetryable={message.error_retryable}
                      engine={message.engine}
                      onCitationClick={handleCitationClick}
                      onActionClick={handleActionClick}
                      onRetry={isError && message.error_retryable ? retryLastMessage : undefined}
                    />
                    {/* 只有一条AI欢迎消息时，显示快捷问题（最多3个，突出重点） */}
                    {messages.length === 1 && message.role === 'assistant' && !isLoading && quickQuestions.length > 0 && (
                      <div className="mt-4 ml-12 flex flex-wrap gap-2">
                        {quickQuestions.slice(0, 3).map((q) => (
                          <button
                            key={q.id}
                            onClick={() => handleQuestionClick(q.text)}
                            className="group flex items-center gap-2 px-4 py-2 rounded-full bg-slate-50 border border-slate-200 text-sm text-slate-600 hover:border-primary-300 hover:bg-primary-50 hover:text-primary-600 transition-all duration-150 active:scale-[0.97]"
                          >
                            <Sparkles className="w-3.5 h-3.5 text-slate-400 group-hover:text-primary-500 flex-shrink-0 transition-colors" />
                            <span className="font-medium">{q.text}</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}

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
        onUploadComplete={handleUploadComplete}
        mode="chat"
      />

      {/* 溯源抽屉 */}
      <CitationDrawer />

      {/* 全局搜索 */}
      <ConversationSearch
        isOpen={searchOpen}
        onClose={() => setSearchOpen(false)}
        onSelect={handleSearchSelect}
      />
    </div>
  );
}

export default ChatPanel;
