import { get, post } from './index';
import type { Conversation, ChatMessage } from '@/types';

interface SendMessageCallbacks {
  onMessage?: (content: string, isDone?: boolean) => void;
  onComplete?: (fullContent: string) => void;
  onError?: (error: any) => void;
}

export const getConversations = () => {
  return get<Conversation[]>('/chat/conversations');
};

export const createConversation = (data: { title?: string; task_id?: number }) => {
  return post<Conversation>('/chat/conversations', data);
};

export const getMessages = (conversationId: number) => {
  return get<ChatMessage[]>(`/chat/conversations/${conversationId}/messages`);
};

export const sendMessage = (
  conversationId: number,
  content: string,
  callbacks: SendMessageCallbacks
) => {
  return new Promise<ChatMessage>((resolve, reject) => {
    const url = `/api/v1/chat/conversations/${conversationId}/messages`;
    
    fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ content }),
    }).then((response) => {
      if (!response.ok) {
        throw new Error('请求失败');
      }
      
      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let fullContent = '';
      
      if (!reader) {
        callbacks.onError?.(new Error('无法获取响应流'));
        reject(new Error('无法获取响应流'));
        return;
      }
      
      const read = () => {
        reader.read().then(({ done, value }) => {
          if (done) {
            callbacks.onComplete?.(fullContent);
            const msg: ChatMessage = {
              id: Date.now(),
              role: 'assistant',
              content: fullContent,
              timestamp: new Date().toISOString(),
            };
            resolve(msg);
            return;
          }
          
          const chunk = decoder.decode(value);
          const lines = chunk.split('\n').filter(line => line.trim());
          
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const data = line.slice(6);
              if (data === '[DONE]') {
                callbacks.onMessage?.(fullContent, true);
                callbacks.onComplete?.(fullContent);
                const msg: ChatMessage = {
                  id: Date.now(),
                  role: 'assistant',
                  content: fullContent,
                  timestamp: new Date().toISOString(),
                };
                resolve(msg);
                return;
              }
              try {
                const parsed = JSON.parse(data);
                if (parsed.content) {
                  fullContent += parsed.content;
                  callbacks.onMessage?.(fullContent, false);
                }
              } catch (e) {
                // ignore parse errors
              }
            }
          }
          
          read();
        }).catch((error) => {
          callbacks.onError?.(error);
          reject(error);
        });
      };
      
      read();
    }).catch((error) => {
      callbacks.onError?.(error);
      reject(error);
    });
  });
};
