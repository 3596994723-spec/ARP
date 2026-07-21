import { create } from 'zustand';
import type { Conversation, ChatMessage } from '@/types';
import * as chatApi from '@/api/chat';

interface ChatState {
  conversations: Conversation[];
  activeConversationId: number | null;
  messages: ChatMessage[];
  isLoading: boolean;
  error: string | null;
  initialized: boolean;

  initConversations: () => Promise<void>;
  createConversation: () => Promise<number>;
  selectConversation: (id: number) => Promise<void>;
  deleteConversation: (id: number) => void;
  sendMessage: (content: string) => Promise<void>;
}

let messageIdCounter = 100;

export const useChatStore = create<ChatState>((set, get) => ({
  conversations: [],
  activeConversationId: null,
  messages: [],
  isLoading: false,
  error: null,
  initialized: false,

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
        conversations: [{
          id: 1,
          title: '新对话',
          last_message: '',
          last_message_time: new Date().toISOString(),
          message_count: 0,
          created_at: new Date().toISOString(),
        }],
        activeConversationId: 1,
        messages: [{
          id: ++messageIdCounter,
          role: 'assistant',
          content: '您好！我是审报通财务分析助手。请问有什么可以帮您的？',
          timestamp: new Date().toISOString(),
        }],
      });
    }
  },

  createConversation: async () => {
    set({ isLoading: true, error: null });
    try {
      const newConv = await chatApi.createConversation({ title: '新对话' });
      set((state) => ({
        conversations: [newConv, ...state.conversations],
        activeConversationId: newConv.id,
        messages: [{
          id: ++messageIdCounter,
          role: 'assistant',
          content: '您好！我是审报通财务分析助手。请问有什么可以帮您的？',
          timestamp: new Date().toISOString(),
        }],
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
        messages: [{
          id: ++messageIdCounter,
          role: 'assistant',
          content: '您好！我是审报通财务分析助手。请问有什么可以帮您的？',
          timestamp: new Date().toISOString(),
        }],
        isLoading: false,
        error: error.message,
      }));
      return newId;
    }
  },

  selectConversation: async (id: number) => {
    set({ activeConversationId: id, isLoading: true, error: null });
    try {
      const messages = await chatApi.getMessages(id);
      set({
        messages: messages.length > 0 ? messages : [{
          id: ++messageIdCounter,
          role: 'assistant',
          content: '您好！我是审报通财务分析助手。请问有什么可以帮您的？',
          timestamp: new Date().toISOString(),
        }],
        isLoading: false,
      });
    } catch (error: any) {
      console.error('加载对话消息失败:', error);
      set({
        messages: [{
          id: ++messageIdCounter,
          role: 'assistant',
          content: '您好！我是审报通财务分析助手。请问有什么可以帮您的？',
          timestamp: new Date().toISOString(),
        }],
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

  sendMessage: async (content: string) => {
    if (!content.trim()) return;

    const state = get();
    if (state.isLoading) return;

    const userMsg: ChatMessage = {
      id: ++messageIdCounter,
      role: 'user',
      content,
      timestamp: new Date().toISOString(),
    };

    const assistantMsgId = ++messageIdCounter;
    const assistantMsg: ChatMessage = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      timestamp: new Date().toISOString(),
      isStreaming: true,
    };

    set({
      messages: [...state.messages, userMsg, assistantMsg],
      isLoading: true,
      error: null,
    });

    const convId = state.activeConversationId;
    if (!convId) {
      set({ isLoading: false });
      return;
    }

    try {
      await chatApi.sendMessage(convId, content, {
        onMessage: (fullContent, isDone) => {
          set((currentState) => ({
            messages: currentState.messages.map((m) =>
              m.id === assistantMsgId
                ? { ...m, content: fullContent, isStreaming: !isDone }
                : m
            ),
          }));
        },
        onComplete: (fullContent) => {
          set((currentState) => ({
            messages: currentState.messages.map((m) =>
              m.id === assistantMsgId
                ? { ...m, content: fullContent, isStreaming: false }
                : m
            ),
            isLoading: false,
            conversations: currentState.conversations.map((c) =>
              c.id === convId
                ? {
                    ...c,
                    last_message: content,
                    last_message_time: new Date().toISOString(),
                    message_count: c.message_count + 1,
                  }
                : c
            ),
          }));
        },
        onError: (error) => {
          console.error('发送消息失败:', error);
          set((currentState) => ({
            messages: currentState.messages.map((m) =>
              m.id === assistantMsgId
                ? { ...m, content: '抱歉，发生错误，请稍后重试。', isStreaming: false, error_message: error.message }
                : m
            ),
            isLoading: false,
            error: error.message,
          }));
        },
      });
    } catch (error: any) {
      set((currentState) => ({
        messages: currentState.messages.map((m) =>
          m.id === assistantMsgId
            ? { ...m, content: '抱歉，发生错误，请稍后重试。', isStreaming: false, error_message: error.message }
            : m
        ),
        isLoading: false,
        error: error.message,
      }));
    }
  },
}));
