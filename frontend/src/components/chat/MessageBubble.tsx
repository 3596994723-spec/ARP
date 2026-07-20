import { Bot, User } from 'lucide-react';
import { formatDateTime } from '@/utils/format';
import type { MessageCitation as MessageCitationType } from '@/types/chat';
import MessageCitation from './MessageCitation';
import clsx from 'clsx';

interface MessageBubbleProps {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  citations?: MessageCitationType[];
  onCitationClick?: (citationId: number) => void;
}

function MessageBubble({ role, content, timestamp, citations, onCitationClick }: MessageBubbleProps) {
  const isUser = role === 'user';

  return (
    <div
      className={clsx(
        'flex gap-3 w-full',
        isUser ? 'justify-end' : 'justify-start'
      )}
    >
      {/* AI avatar */}
      {!isUser && (
        <div className="flex flex-col items-center flex-shrink-0">
          <div className="w-8 h-8 rounded-lg bg-primary-500 flex items-center justify-center">
            <Bot className="w-4 h-4 text-white" />
          </div>
        </div>
      )}

      {/* Message content */}
      <div
        className={clsx(
          'min-w-[60px]',
          isUser ? 'max-w-[70%]' : 'max-w-[80%]'
        )}
      >
        {isUser ? (
          /* User message - bubble style */
          <div className="bg-primary-500 text-white rounded-2xl rounded-tr-md px-4 py-3">
            <div className="text-sm leading-relaxed whitespace-pre-wrap">{content}</div>
            {citations && citations.length > 0 && (
              <div className="mt-2 pt-2 border-t border-white/20 flex flex-wrap gap-1">
                {citations.map((c) => (
                  <MessageCitation
                    key={c.citation_id}
                    citationNo={c.citation_no}
                    onClick={() => onCitationClick?.(c.citation_id)}
                    className="!bg-white/25 !text-white hover:!bg-white/35"
                  />
                ))}
              </div>
            )}
          </div>
        ) : (
          /* AI message - plain text style (no bubble) */
          <div>
            <div className="text-sm leading-relaxed text-slate-700 whitespace-pre-wrap">{content}</div>
            {citations && citations.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1">
                {citations.map((c) => (
                  <MessageCitation
                    key={c.citation_id}
                    citationNo={c.citation_no}
                    onClick={() => onCitationClick?.(c.citation_id)}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {/* Timestamp */}
        <div
          className={clsx(
            'text-xs mt-1.5',
            isUser ? 'text-right text-slate-400' : 'text-left text-slate-400'
          )}
        >
          {formatDateTime(timestamp)}
        </div>
      </div>

      {/* User avatar */}
      {isUser && (
        <div className="flex flex-col items-center flex-shrink-0">
          <div className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center">
            <User className="w-4 h-4 text-slate-500" />
          </div>
        </div>
      )}
    </div>
  );
}

export default MessageBubble;
