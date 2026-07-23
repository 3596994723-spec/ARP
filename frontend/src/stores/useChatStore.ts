import { create } from 'zustand';
import type { Conversation, ChatMessage, SuggestedAction } from '@/types';
import * as chatApi from '@/api/chat';
import type { ToolCallInfo } from '@/api/chat';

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
  initialized: boolean;
  currentToolCalls: ToolCallInfo[];

  initConversations: () => Promise<void>;
  createConversation: () => Promise<number>;
  selectConversation: (id: number) => Promise<void>;
  deleteConversation: (id: number) => void;
  sendMessage: (content: string) => Promise<void>;
  clearError: () => void;
}

let messageIdCounter = 100;
let isSendingMessage = false;
let activeRequestId: string | null = null;

export const useChatStore = create<ChatState>((set, get) => ({
  conversations: [],
  activeConversationId: null,
  messages: [],
  isLoading: false,
  error: null,
  initialized: false,
  currentToolCalls: [],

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
        messages: [
          {
            id: ++messageIdCounter,
            role: 'assistant',
            content: '您好！我是审报通财务分析助手。请问有什么可以帮您的？',
            timestamp: new Date().toISOString(),
          },
        ],
      });
    }
  },

  createConversation: async () => {
    set({ isLoading: true, error: null, currentToolCalls: [] });
    try {
      const newConv = await chatApi.createConversation({ title: '新对话' });
      set((state) => ({
        conversations: [newConv, ...state.conversations],
        activeConversationId: newConv.id,
        messages: [
          {
            id: ++messageIdCounter,
            role: 'assistant',
            content: '您好！我是审报通财务分析助手。请问有什么可以帮您的？',
            timestamp: new Date().toISOString(),
          },
        ],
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
        messages: [
          {
            id: ++messageIdCounter,
            role: 'assistant',
            content: '您好！我是审报通财务分析助手。请问有什么可以帮您的？',
            timestamp: new Date().toISOString(),
          },
        ],
        isLoading: false,
        error: error.message,
      }));
      return newId;
    }
  },

  selectConversation: async (id: number) => {
    set({ activeConversationId: id, isLoading: true, error: null, currentToolCalls: [] });
    try {
      const messages = await chatApi.getMessages(id);
      set({
        messages:
          messages.length > 0
            ? messages
            : [
                {
                  id: ++messageIdCounter,
                  role: 'assistant',
                  content: '您好！我是审报通财务分析助手。请问有什么可以帮您的？',
                  timestamp: new Date().toISOString(),
                },
              ],
        isLoading: false,
      });
    } catch (error: any) {
      console.error('加载对话消息失败:', error);
      set({
        messages: [
          {
            id: ++messageIdCounter,
            role: 'assistant',
            content: '您好！我是审报通财务分析助手。请问有什么可以帮您的？',
            timestamp: new Date().toISOString(),
          },
        ],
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

  clearError: () => {
    set({ error: null });
  },

  sendMessage: async (content: string) => {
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
    console.debug(`[ChatStore ${currentRequestId}] Starting send message, content length: ${content.length}`);

    const userMsg: ChatMessage = {
      id: ++messageIdCounter,
      role: 'user',
      content,
      timestamp: new Date().toISOString(),
    };

    const assistantMsgId = ++messageIdCounter;

    set({
      messages: [...state.messages, userMsg, {
        id: assistantMsgId,
        role: 'assistant',
        content: '',
        timestamp: new Date().toISOString(),
        isStreaming: true,
        tool_calls: [],
      }],
      isLoading: true,
      error: null,
      currentToolCalls: [],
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
        onComplete: (fullContent, toolCalls) => {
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
                      tool_calls: toolCalls && toolCalls.length > 0 ? toolCalls : (m.tool_calls || []),
                      suggested_actions: generateSuggestedActions(toolCalls || m.tool_calls || []),
                    }
                  : m
              ),
              isLoading: false,
              currentToolCalls: [],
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
          set((currentState) => ({
            messages: currentState.messages.map((m) =>
              m.id === assistantMsgId
                ? {
                    ...m,
                    content: '抱歉，发生错误，请稍后重试。',
                    isStreaming: false,
                    error_message: error?.message || '未知错误',
                  }
                : m
            ),
            isLoading: false,
            error: error?.message || '发送消息失败',
            currentToolCalls: [],
          }));
          cleanup();
        },
      });
    } catch (error: any) {
      if (!hasCompleted && activeRequestId === currentRequestId) {
        hasCompleted = true;
        console.error(`[Store ${currentRequestId}] Exception in sendMessage:`, error);
        set((currentState) => ({
          messages: currentState.messages.map((m) =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  content: '抱歉，发生错误，请稍后重试。',
                  isStreaming: false,
                  error_message: error?.message || '未知错误',
                }
              : m
          ),
          isLoading: false,
          error: error?.message || '发送消息失败',
          currentToolCalls: [],
        }));
      }
      cleanup();
    }
  },
}));
