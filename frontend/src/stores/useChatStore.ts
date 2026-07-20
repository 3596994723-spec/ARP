import { create } from 'zustand';
import type { Conversation, ChatMessage } from '@/types';
import { mockConversations, mockMessages, mockAgentResponses, mockQuickQuestions } from '@/mock/data/chatData';

interface ChatState {
  // 对话历史
  conversations: Conversation[];
  activeConversationId: number | null;
  
  // 当前对话消息
  messages: ChatMessage[];
  isLoading: boolean;
  
  // Actions
  createConversation: () => number;
  selectConversation: (id: number) => void;
  deleteConversation: (id: number) => void;
  sendMessage: (content: string) => Promise<void>;
}

let messageIdCounter = 100;

function findResponse(userMessage: string): { content: string; citations?: any[] } {
  const msg = userMessage.toLowerCase();
  
  for (const [pattern, response] of Object.entries(mockAgentResponses)) {
    if (pattern === 'default') continue;
    const keywords = pattern.split('|');
    if (keywords.some((kw) => msg.includes(kw.toLowerCase()))) {
      return response;
    }
  }
  
  return mockAgentResponses.default;
}

export const useChatStore = create<ChatState>((set, get) => ({
  conversations: mockConversations,
  activeConversationId: 1,
  messages: mockMessages.filter((m) => m.id !== 3), // 过滤掉空的assistant消息
  isLoading: false,
  
  createConversation: () => {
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
    }));
    return newId;
  },
  
  selectConversation: (id: number) => {
    set({ activeConversationId: id });
    // 模拟加载对话消息
    set({
      messages: [
        {
          id: ++messageIdCounter,
          role: 'assistant',
          content: '您好！我是审报通财务分析助手。请问有什么可以帮您的？',
          timestamp: new Date().toISOString(),
        },
      ],
    });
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
    
    // 添加用户消息并设置加载状态
    const userMsg: ChatMessage = {
      id: ++messageIdCounter,
      role: 'user',
      content,
      timestamp: new Date().toISOString(),
    };
    
    set({
      messages: [...state.messages, userMsg],
      isLoading: true,
    });
    
    // 模拟延迟
    await new Promise((resolve) => setTimeout(resolve, 1000 + Math.random() * 1000));
    
    // 双重检查，防止重复发送
    if (!get().isLoading) return;
    
    // 获取回复
    const response = findResponse(content);
    
    const assistantMsg: ChatMessage = {
      id: ++messageIdCounter,
      role: 'assistant',
      content: response.content,
      timestamp: new Date().toISOString(),
      citations: response.citations?.map((c: any, i: number) => ({
        citation_id: c.citation_id,
        citation_no: c.citation_no,
        start_index: 0,
        end_index: 0,
      })),
    };
    
    set((currentState) => ({
      messages: [...currentState.messages, assistantMsg],
      isLoading: false,
    }));
    
    // 更新对话列表中的最后消息
    const activeId = get().activeConversationId;
    set((currentState) => ({
      conversations: currentState.conversations.map((c) =>
        c.id === activeId
          ? { ...c, last_message: content, last_message_time: new Date().toISOString(), message_count: c.message_count + 1 }
          : c
      ),
    }));
  },
}));
