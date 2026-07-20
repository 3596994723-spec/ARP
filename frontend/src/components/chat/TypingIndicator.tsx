import { Bot } from 'lucide-react';

function TypingIndicator() {
  return (
    <div className="flex gap-3 w-full justify-start">
      {/* AI avatar */}
      <div className="flex flex-col items-center">
        <div className="w-8 h-8 rounded-lg bg-primary-500 flex items-center justify-center flex-shrink-0">
          <Bot className="w-4 h-4 text-white" />
        </div>
      </div>

      {/* Typing content */}
      <div className="flex items-center gap-2 pt-1">
        <div className="flex items-center gap-1">
          <span
            className="w-1.5 h-1.5 rounded-full bg-slate-300 animate-typing-dot"
            style={{ animationDelay: '0ms' }}
          />
          <span
            className="w-1.5 h-1.5 rounded-full bg-slate-300 animate-typing-dot"
            style={{ animationDelay: '200ms' }}
          />
          <span
            className="w-1.5 h-1.5 rounded-full bg-slate-300 animate-typing-dot"
            style={{ animationDelay: '400ms' }}
          />
        </div>
        <span className="text-sm text-slate-400 ml-1">思考中</span>
      </div>
    </div>
  );
}

export default TypingIndicator;
