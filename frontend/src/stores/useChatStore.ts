import { create } from 'zustand';
import type { Conversation, ChatMessage, SuggestedAction, ChatEngine } from '@/types';
import * as chatApi from '@/api/chat';
import type { ToolCallInfo, RagResultItem, QuickQuestion } from '@/api/chat';
import { parseError, isRetryable } from '@/utils/errors';
import { useUploadStore } from '@/stores/useUploadStore';

// 根据工具调用生成建议操作
function generateSuggestedActions(toolCalls?: ToolCallInfo[]): SuggestedAction[] {
  if (!toolCalls || toolCalls.length === 0) return [];
  
  const actions: SuggestedAction[] = [];
  
  toolCalls.forEach((tc) => {
    if (tc.status !== 'success') return;
    
    const toolName = tc.name.toLowerCase();
    
    // 生成报告相关的工具
    if (toolName.includes('report') || toolName.includes('generate_report') || toolName.includes('生成报告')) {
      // 尝试从 result 中解析 report_id
      let reportId: number | null = null;
      if (tc.result) {
        try {
          const parsed = JSON.parse(tc.result);
          reportId = parsed.report_id || parsed.id || null;
        } catch {
          // 尝试从文本中提取数字
          const match = tc.result.match(/report_id["\s:]+(\d+)/i);
          if (match) reportId = parseInt(match[1], 10);
        }
      }
      
      if (reportId) {
        actions.push({
          id: `view-report-${reportId}`,
          label: '查看完整报告',
          type: 'navigate',
          path: `/reports/${reportId}`,
          icon: 'report',
          variant: 'primary',
        });
      }
    }
    
    // 指标分析相关的工具
    if (toolName.includes('metric') || toolName.includes('analyze_metric') || toolName.includes('指标分析')) {
      let taskId: number | null = null;
      if (tc.result) {
        try {
          const parsed = JSON.parse(tc.result);
          taskId = parsed.task_id || parsed.id || null;
        } catch {
          const match = tc.result.match(/task_id["\s:]+(\d+)/i);
          if (match) taskId = parseInt(match[1], 10);
        }
      }
      
      if (taskId) {
        actions.push({
          id: `view-metrics-${taskId}`,
          label: '查看指标看板',
          type: 'navigate',
          path: `/dashboard/${taskId}`,
          icon: 'chart',
          variant: 'secondary',
        });
      }
    }
    
    // 风险分析相关的工具
    if (toolName.includes('risk') || toolName.includes('风险')) {
      let reportId: number | null = null;
      if (tc.result) {
        try {
          const parsed = JSON.parse(tc.result);
          reportId = parsed.report_id || parsed.id || null;
        } catch {
          const match = tc.result.match(/report_id["\s:]+(\d+)/i);
          if (match) reportId = parseInt(match[1], 10);
        }
      }
      
      if (reportId) {
        actions.push({
          id: `view-risk-${reportId}`,
          label: '查看风险报告',
          type: 'navigate',
          path: `/reports/${reportId}/risk`,
          icon: 'alert',
          variant: 'secondary',
        });
      }
    }
  });
  
  return actions;
}

interface ChatState {
  conversations: Conversation[];
  activeConversationId: number | null;
  messages: ChatMessage[];
  isLoading: boolean;
  error: string | null;
  errorCode: number | null;
  errorSuggestion: string | null;
  errorRetryable: boolean;
  initialized: boolean;
  currentToolCalls: ToolCallInfo[];
  currentThinking: string;
  isThinking: boolean;
  currentRagResults: RagResultItem[];
  currentEngine: ChatEngine;
  activeTaskId: number | null;
  quickQuestions: QuickQuestion[];
  quickQuestionsLoading: boolean;

  initConversations: () => Promise<void>;
  createConversation: (taskId?: number) => Promise<number>;
  selectConversation: (id: number) => Promise<void>;
  deleteConversation: (id: number) => void;
  renameConversation: (id: number, title: string) => Promise<boolean>;
  pinConversation: (id: number) => Promise<void>;
  unpinConversation: (id: number) => Promise<void>;
  sendMessage: (content: string, taskId?: number, attachedFiles?: ChatMessage['attachedFiles'], isRegenerate?: boolean) => Promise<void>;
  retryLastMessage: () => Promise<void>;
  regenerateLastMessage: () => Promise<void>;
  removeMessage: (id: number) => void;
  clearError: () => void;
  switchEngine: (engine: ChatEngine) => void;
  fetchQuickQuestions: (taskId?: number) => Promise<void>;
  reset: () => void;
}

let messageIdCounter = 100;
let isSendingMessage = false;
let activeRequestId: string | null = null;
let lastUserMessage: string = '';  // 保存最后一条用户消息，用于重试

export const useChatStore = create<ChatState>((set, get) => ({
  conversations: [],
  activeConversationId: null,
  messages: [],
  isLoading: false,
  error: null,
  errorCode: null,
  errorSuggestion: null,
  errorRetryable: false,
  initialized: false,
  currentToolCalls: [],
  currentThinking: '',
  isThinking: false,
  currentRagResults: [],
  currentEngine: 'coze' as ChatEngine,
  activeTaskId: null,
  quickQuestions: [],
  quickQuestionsLoading: false,

  initConversations: async () => {
    if (get().initialized) return;
    set({ isLoading: true, error: null });
    try {
      const conversations = await chatApi.getConversations();
      set({
        conversations,
        initialized: true,
        isLoading: false,
      });
      if (conversations.length > 0) {
        await get().selectConversation(conversations[0].id);
      } else {
        const newId = await get().createConversation();
        set({ activeConversationId: newId });
      }
    } catch (error: any) {
      console.error('初始化对话失败:', error);
      set({
        error: error.message || '加载对话失败',
        isLoading: false,
        initialized: true,
        conversations: [
          {
            id: 1,
            title: '新对话',
            last_message: '',
            last_message_time: new Date().toISOString(),
            message_count: 0,
            created_at: new Date().toISOString(),
          },
        ],
        activeConversationId: 1,
        messages: [],
      });
    }
  },

  createConversation: async (taskId?: number) => {
    set({ isLoading: true, error: null, currentToolCalls: [], currentThinking: '', isThinking: false, currentRagResults: [] });
    try {
      const newConv = await chatApi.createConversation({ title: '新对话', task_id: taskId });
      set((state) => ({
        conversations: [newConv, ...state.conversations],
        activeConversationId: newConv.id,
        activeTaskId: taskId || null,
        messages: [],
        isLoading: false,
      }));
      return newConv.id;
    } catch (error: any) {
      const newId = Date.now();
      const newConv: Conversation = {
        id: newId,
        title: '新对话',
        last_message: '',
        last_message_time: new Date().toISOString(),
        message_count: 0,
        created_at: new Date().toISOString(),
      };
      set((state) => ({
        conversations: [newConv, ...state.conversations],
        activeConversationId: newId,
        messages: [],
        isLoading: false,
        error: error.message,
      }));
      return newId;
    }
  },

  selectConversation: async (id: number) => {
    set({ activeConversationId: id, isLoading: true, error: null, currentToolCalls: [], currentThinking: '', isThinking: false, currentRagResults: [] });
    try {
      const messages = await chatApi.getMessages(id);
      // 从对话列表中查找当前对话的 task_id
      const conv = get().conversations.find((c) => c.id === id);
      set({
        messages:
          messages.length > 0
            ? messages
            : [],
        isLoading: false,
        activeTaskId: conv?.task_id || null,
      });
    } catch (error: any) {
      console.error('加载对话消息失败:', error);
      set({
        messages: [],
        isLoading: false,
        error: error.message,
      });
    }
  },

  deleteConversation: (id: number) => {
    set((state) => ({
      conversations: state.conversations.filter((c) => c.id !== id),
      activeConversationId:
        state.activeConversationId === id
          ? state.conversations.find((c) => c.id !== id)?.id || null
          : state.activeConversationId,
    }));
  },

  renameConversation: async (id: number, title: string) => {
    const trimmedTitle = title.trim();
    if (!trimmedTitle) return false;
    try {
      await chatApi.updateConversation(id, { title: trimmedTitle });
      set((state) => ({
        conversations: state.conversations.map((c) =>
          c.id === id ? { ...c, title: trimmedTitle } : c
        ),
      }));
      return true;
    } catch (error: any) {
      console.error('重命名对话失败:', error);
      return false;
    }
  },

  pinConversation: async (id: number) => {
    try {
      await chatApi.pinConversation(id);
      set((state) => {
        const updatedConversations = state.conversations.map((c) =>
          c.id === id ? { ...c, is_pinned: true } : c
        );
        updatedConversations.sort((a, b) => {
          if (a.is_pinned && !b.is_pinned) return -1;
          if (!a.is_pinned && b.is_pinned) return 1;
          return 0;
        });
        return { conversations: updatedConversations };
      });
    } catch (error: any) {
      console.error('置顶对话失败:', error);
    }
  },

  unpinConversation: async (id: number) => {
    try {
      await chatApi.unpinConversation(id);
      set((state) => {
        const updatedConversations = state.conversations.map((c) =>
          c.id === id ? { ...c, is_pinned: false } : c
        );
        updatedConversations.sort((a, b) => {
          if (a.is_pinned && !b.is_pinned) return -1;
          if (!a.is_pinned && b.is_pinned) return 1;
          return 0;
        });
        return { conversations: updatedConversations };
      });
    } catch (error: any) {
      console.error('取消置顶对话失败:', error);
    }
  },

  clearError: () => {
    set({ error: null, errorCode: null, errorSuggestion: null, errorRetryable: false });
  },

  switchEngine: (engine: ChatEngine) => {
    set({ currentEngine: engine });
    console.debug(`[ChatStore] Engine switched to: ${engine}`);
  },

  fetchQuickQuestions: async (taskId?: number) => {
    set({ quickQuestionsLoading: true });
    try {
      const response = await chatApi.getQuickQuestions(taskId);
      set({
        quickQuestions: response.questions,
        quickQuestionsLoading: false,
      });
    } catch (error) {
      console.error('获取快捷问题失败:', error);
      set({
        quickQuestions: [],
        quickQuestionsLoading: false,
      });
    }
  },

  reset: () => {
    isSendingMessage = false;
    activeRequestId = null;
    lastUserMessage = '';
    set({
      conversations: [],
      activeConversationId: null,
      messages: [],
      isLoading: false,
      error: null,
      errorCode: null,
      errorSuggestion: null,
      errorRetryable: false,
      initialized: false,
      currentToolCalls: [],
      currentThinking: '',
      isThinking: false,
      currentRagResults: [],
      activeTaskId: null,
      quickQuestions: [],
      quickQuestionsLoading: false,
    });
  },

  retryLastMessage: async () => {
    if (!lastUserMessage.trim()) return;
    // 清除错误状态后重新发送
    set({ error: null, errorCode: null, errorSuggestion: null, errorRetryable: false });
    const state = get();
    // 移除最后一条（错误的）助手消息
    const messages = state.messages;
    if (messages.length >= 2) {
      const lastMsg = messages[messages.length - 1];
      if (lastMsg.role === 'assistant' && lastMsg.error_message) {
        set((s) => ({
          messages: s.messages.slice(0, -1),
        }));
      }
    }
    // 重新发送
    await get().sendMessage(lastUserMessage);
  },

  regenerateLastMessage: async () => {
    if (get().isLoading) return;
    set({ error: null, errorCode: null, errorSuggestion: null, errorRetryable: false });
    const msgs = get().messages;
    // 找到最后一条用户消息
    let lastUserIdx = -1;
    for (let i = msgs.length - 1; i >= 0; i--) {
      if (msgs[i].role === 'user') {
        lastUserIdx = i;
        break;
      }
    }
    if (lastUserIdx === -1 || !msgs[lastUserIdx].content.trim()) return;
    const text = msgs[lastUserIdx].content;
    // 基于原问题重新生成：保留原用户问题，仅移除其后的旧回答，不新增用户消息
    const keep = msgs.slice(0, lastUserIdx + 1);
    set({ messages: keep });
    await get().sendMessage(text, undefined, undefined, true);
  },

  removeMessage: (id) => {
    set((s) => ({ messages: s.messages.filter((m) => m.id !== id) }));
  },

  sendMessage: async (content: string, taskId?: number, attachedFiles?: ChatMessage['attachedFiles'], isRegenerate = false) => {
    if (!content.trim()) return;
    
    // 双重检查：模块级变量 + Zustand state，确保同一时间只有一个发送请求
    if (isSendingMessage) {
      console.warn('[ChatStore] isSendingMessage is true, skipping sendMessage');
      return;
    }

    const state = get();
    if (state.isLoading) {
      console.warn('[ChatStore] isLoading is true, skipping sendMessage');
      // 同步状态：如果 state.isLoading 为 true 但 isSendingMessage 为 false，说明状态不同步，修正一下
      if (!isSendingMessage) {
        isSendingMessage = true;
        activeRequestId = `msg_sync_${Date.now()}`;
      }
      return;
    }

    const currentRequestId = `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    activeRequestId = currentRequestId;
    isSendingMessage = true;
    console.debug(`[ChatStore ${currentRequestId}] Starting send message, content length: ${content.length}, taskId: ${taskId || 'none'}`);

    // 如果传入了 taskId 且与当前 activeTaskId 不同，更新 state
    // 如果没有传入 taskId，依次尝试：state.activeTaskId → useUploadStore.currentTaskId
    const uploadTaskId = useUploadStore.getState().currentTaskId;
    const finalTaskId = taskId ?? state.activeTaskId ?? uploadTaskId ?? undefined;
    if (taskId && taskId !== state.activeTaskId) {
      set({ activeTaskId: taskId });
    } else if (!taskId && uploadTaskId && uploadTaskId !== state.activeTaskId) {
      // 从上uploadStore同步taskId
      set({ activeTaskId: uploadTaskId });
    }

    const userMsg: ChatMessage = {
      id: ++messageIdCounter,
      role: 'user',
      content,
      timestamp: new Date().toISOString(),
      attachedFiles: attachedFiles?.map(f => ({
        file_id: f.file_id,
        original_filename: f.original_filename,
        file_size: f.file_size,
        file_type: f.file_type,
      })),
    };

    // 保存最后一条用户消息用于重试
    lastUserMessage = content;

    const assistantMsgId = ++messageIdCounter;

    // 重新生成时基于原问题，不新增用户消息；否则追加一条新的用户消息
    const assistantPlaceholder: ChatMessage = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      timestamp: new Date().toISOString(),
      isStreaming: true,
      tool_calls: [],
    };
    const appendedMessages = isRegenerate
      ? [...state.messages, assistantPlaceholder]
      : [...state.messages, userMsg, assistantPlaceholder];

    set({
      messages: appendedMessages,
      isLoading: true,
      error: null,
      currentToolCalls: [],
      currentThinking: '',
      isThinking: false,
      currentRagResults: [],
    });

    const convId = state.activeConversationId;
    if (!convId) {
      set({ isLoading: false });
      isSendingMessage = false;
      activeRequestId = null;
      return;
    }

    let hasCompleted = false;

    const cleanup = () => {
      if (activeRequestId === currentRequestId) {
        isSendingMessage = false;
        activeRequestId = null;
      }
      hasCompleted = true;
    };

    try {
      const engine = get().currentEngine;
      await chatApi.sendMessage(convId, content, {
        onMessage: (fullContent) => {
          if (hasCompleted || activeRequestId !== currentRequestId) return;
          set((currentState) => ({
            messages: currentState.messages.map((m) =>
              m.id === assistantMsgId
                ? { ...m, content: fullContent, isStreaming: true }
                : m
            ),
          }));
        },
        onThinking: (content, isDone) => {
          if (hasCompleted || activeRequestId !== currentRequestId) return;
          set({
            currentThinking: content,
            isThinking: !isDone,
          });
        },
        onRagResult: (results) => {
          if (hasCompleted || activeRequestId !== currentRequestId) return;
          set({
            currentRagResults: results,
          });
        },
        onToolStart: (toolName) => {
          if (hasCompleted || activeRequestId !== currentRequestId) return;
          set((currentState) => {
            const existingTool = currentState.currentToolCalls.find(t => t.name === toolName);
            if (existingTool) return {};
            const newToolCalls = [
              ...currentState.currentToolCalls,
              { name: toolName, status: 'running' as const },
            ];
            return {
              currentToolCalls: newToolCalls,
              messages: currentState.messages.map((m) =>
                m.id === assistantMsgId
                  ? { ...m, tool_calls: newToolCalls }
                  : m
              ),
            };
          });
        },
        onToolEnd: (toolName, result) => {
          if (hasCompleted || activeRequestId !== currentRequestId) return;
          set((currentState) => {
            const newToolCalls = currentState.currentToolCalls.map((tc) =>
              tc.name === toolName
                ? { ...tc, status: 'success' as const, result }
                : tc
            );
            return {
              currentToolCalls: newToolCalls,
              messages: currentState.messages.map((m) =>
                m.id === assistantMsgId
                  ? { ...m, tool_calls: newToolCalls }
                  : m
              ),
            };
          });
        },
        onToolError: (toolName, error) => {
          if (hasCompleted || activeRequestId !== currentRequestId) return;
          set((currentState) => {
            const newToolCalls = currentState.currentToolCalls.map((tc) =>
              tc.name === toolName
                ? { ...tc, status: 'failed' as const, error }
                : tc
            );
            return {
              currentToolCalls: newToolCalls,
              messages: currentState.messages.map((m) =>
                m.id === assistantMsgId
                  ? { ...m, tool_calls: newToolCalls }
                  : m
              ),
            };
          });
        },
        onComplete: (fullContent, toolCalls, citations, confidence) => {
          if (hasCompleted || activeRequestId !== currentRequestId) {
            console.debug(`[Store ${currentRequestId}] onComplete called but request is stale or completed, skipping`);
            return;
          }
          hasCompleted = true;
          console.debug(`[Store ${currentRequestId}] Completing message, content length: ${fullContent?.length || 0}`);
          
          set((currentState) => {
            const msgIndex = currentState.messages.findIndex((m) => m.id === assistantMsgId);
            if (msgIndex === -1) {
              console.warn(`[Store ${currentRequestId}] Assistant message ${assistantMsgId} not found in state`);
              return {};
            }
            
            const existingMsg = currentState.messages[msgIndex];
            
            // 去重保护：如果消息已经是非流式状态，说明已经完成过了，跳过更新
            if (existingMsg && existingMsg.isStreaming === false) {
              console.warn(`[Store ${currentRequestId}] Assistant message already completed (isStreaming=false), skipping duplicate onComplete`);
              return {};
            }

            return {
              messages: currentState.messages.map((m) =>
                m.id === assistantMsgId
                  ? {
                      ...m,
                      content: fullContent || m.content,
                      isStreaming: false,
                      requestId: currentRequestId,
                      engine: get().currentEngine,
                      tool_calls: toolCalls && toolCalls.length > 0 ? toolCalls : (m.tool_calls || []),
                      citations: citations && citations.length > 0 ? citations : m.citations,
                      confidence: confidence || m.confidence,
                      suggested_actions: generateSuggestedActions(toolCalls || m.tool_calls || []),
                    }
                  : m
              ),
              isLoading: false,
              currentToolCalls: [],
              currentThinking: currentState.currentThinking,
              isThinking: false,
              conversations: currentState.conversations.map((c) =>
                c.id === convId
                  ? {
                      ...c,
                      last_message: (fullContent || '').slice(0, 50),
                      last_message_time: new Date().toISOString(),
                      message_count: c.message_count + 1,
                    }
                  : c
              ),
            };
          });
          cleanup();
        },
        onError: (error) => {
          if (hasCompleted || activeRequestId !== currentRequestId) {
            console.debug(`[Store ${currentRequestId}] onError called but request is stale, skipping`);
            return;
          }
          hasCompleted = true;
          console.error(`[Store ${currentRequestId}] Send message failed:`, error);

          // 解析错误信息
          const errorInfo = parseError(error);

          set((currentState) => ({
            messages: currentState.messages.map((m) =>
              m.id === assistantMsgId
                ? {
                    ...m,
                    content: errorInfo.message,
                    isStreaming: false,
                    error_message: errorInfo.message,
                    error_code: errorInfo.code,
                    error_suggestion: errorInfo.suggestion,
                    error_retryable: errorInfo.category === 'retryable',
                  }
                : m
            ),
            isLoading: false,
            error: errorInfo.message,
            errorCode: errorInfo.code,
            errorSuggestion: errorInfo.suggestion || null,
            errorRetryable: errorInfo.category === 'retryable',
            currentToolCalls: [],
            currentThinking: '',
            isThinking: false,
          }));
          cleanup();
        },
      }, engine, finalTaskId, 'delta', isRegenerate);
    } catch (error: any) {
      if (!hasCompleted && activeRequestId === currentRequestId) {
        hasCompleted = true;
        console.error(`[Store ${currentRequestId}] Exception in sendMessage:`, error);

        // 解析错误信息
        const errorInfo = parseError(error);

        set((currentState) => ({
          messages: currentState.messages.map((m) =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  content: errorInfo.message,
                  isStreaming: false,
                  error_message: errorInfo.message,
                  error_code: errorInfo.code,
                  error_suggestion: errorInfo.suggestion,
                  error_retryable: errorInfo.category === 'retryable',
                }
              : m
          ),
          isLoading: false,
          error: errorInfo.message,
          errorCode: errorInfo.code,
          errorSuggestion: errorInfo.suggestion || null,
          errorRetryable: errorInfo.category === 'retryable',
          currentToolCalls: [],
          currentThinking: '',
          isThinking: false,
        }));
      }
      cleanup();
    }
  },
}));
