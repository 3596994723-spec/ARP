import { create } from 'zustand';
import type { Conversation, ChatMessage } from '@/types';
import * as chatApi from '@/api/chat';
import type { ToolCallInfo } from '@/api/chat';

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
    if (isSendingMessage) {
      console.warn('Already sending a message, skipping');
      return;
    }

    const state = get();
    if (state.isLoading) {
      console.warn('Store is loading, skipping');
      return;
    }

    const currentRequestId = `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    activeRequestId = currentRequestId;
    isSendingMessage = true;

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
            const msgExists = currentState.messages.some((m) => m.id === assistantMsgId);
            if (!msgExists) {
              console.warn(`[Store ${currentRequestId}] Assistant message ${assistantMsgId} not found in state`);
            }

            return {
              messages: msgExists
                ? currentState.messages.map((m) =>
                    m.id === assistantMsgId
                      ? {
                          ...m,
                          content: fullContent || m.content,
                          isStreaming: false,
                          tool_calls: toolCalls && toolCalls.length > 0 ? toolCalls : (m.tool_calls || []),
                        }
                      : m
                  )
                : currentState.messages,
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
