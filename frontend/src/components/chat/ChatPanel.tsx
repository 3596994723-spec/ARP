import { useState, useRef, useEffect, useMemo, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { HelpCircle, Search } from 'lucide-react';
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
import { buildRelatedQuestions } from '@/utils/relatedQuestions';
import type { SuggestedAction } from '@/types/chat';

interface ChatPanelProps {
  onOpenMobileSidebar?: () => void;
}

function ChatPanel({ onOpenMobileSidebar }: ChatPanelProps) {
  const { messages, isLoading, sendMessage, activeConversationId, conversations, selectConversation, currentThinking, isThinking, currentRagResults, retryLastMessage, regenerateLastMessage, removeMessage, quickQuestions, quickQuestionsLoading, fetchQuickQuestions, activeTaskId } = useChatStore();
  const { chatSidebarCollapsed, toggleChatSidebar } = useUIStore();
  const { openCitationDetail } = useReportStore();
  const { files, clearFiles } = useUploadStore();
  const navigate = useNavigate();
  const [inputValue, setInputValue] = useState('');
  const [quote, setQuote] = useState<string | null>(null);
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
    setQuote(null);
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

  const handleFollowUp = (content?: string) => {
    if (content) setQuote(content);
    const textarea = document.getElementById('chat-input') as HTMLTextAreaElement | null;
    if (textarea) {
      textarea.focus();
      textarea.scrollIntoView({ behavior: 'smooth', block: 'center' });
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
                const showThinking = !!(isLastAIMessage && currentThinking);
                // 思考进行中：消息正文尚未开始（content 为空）且 store 仍在 thinking 状态
                const thinkingActive = !!isThinking && !message.content;
                const showRag = isLastAIMessage && currentRagResults.length > 0;
                const isError = !!message.error_message;
                // 相关快捷问题：根据回答内容生成最多 3 个，仅展示在最后一条完整回答下方
                const showRelatedQuestions =
                  isLastAIMessage && !message.isStreaming && !isLoading;
                const relatedQuestions = showRelatedQuestions ? buildRelatedQuestions(message.content) : undefined;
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
                      isThinking={showThinking ? thinkingActive : false}
                      ragResults={showRag ? currentRagResults : undefined}
                      toolCalls={message.tool_calls}
                      isError={isError}
                      errorCode={message.error_code}
                      errorSuggestion={message.error_suggestion}
                      errorRetryable={message.error_retryable}
                      engine={message.engine}
                      isStreaming={!!message.isStreaming}
                      relatedQuestions={relatedQuestions}
                      onQuestionClick={handleQuestionClick}
                      isLastMessage={message.role === 'assistant' && index === messages.length - 1}
                      onRegenerate={message.role === 'assistant' ? regenerateLastMessage : undefined}
                      onDelete={message.role === 'assistant' ? () => removeMessage(message.id) : undefined}
                      onFollowUp={message.role === 'assistant' ? () => handleFollowUp(message.content) : undefined}
                      onCitationClick={handleCitationClick}
                      onActionClick={handleActionClick}
                      onRetry={isError && message.error_retryable ? retryLastMessage : undefined}
                    />
                  </div>
                );
              })}

              {/* 仅当前没有正在流式的 assistant 消息时显示输入中指示，避免头像/状态条重复 */}
              {isLoading && messages[messages.length - 1]?.role !== 'assistant' && <TypingIndicator />}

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
        placeholder="继续对话..."
        onUploadComplete={handleUploadComplete}
        mode="chat"
        quote={quote}
        onClearQuote={() => setQuote(null)}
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
