import { useState } from 'react';
import { ChevronDown, ChevronRight, BookOpen } from 'lucide-react';
import clsx from 'clsx';

interface RagReferenceItem {
  title: string;
  content: string;
  source: string;
  similarity: number;
  category?: string;
}

interface RagReferenceProps {
  results: RagReferenceItem[];
}

function RagReference({ results }: RagReferenceProps) {
  const [expandedIds, setExpandedIds] = useState<Set<string>>(new Set());

  if (!results || results.length === 0) {
    return null;
  }

  const toggleExpand = (title: string) => {
    setExpandedIds((prev) => {
      const next = new Set(prev);
      if (next.has(title)) {
        next.delete(title);
      } else {
        next.add(title);
      }
      return next;
    });
  };

  const getSimilarityColor = (similarity: number) => {
    if (similarity >= 0.8) return 'text-emerald-600';
    if (similarity >= 0.6) return 'text-amber-600';
    return 'text-slate-400';
  };

  return (
    <div
      className={clsx(
        'mb-3 rounded-lg overflow-hidden border border-slate-200',
        'bg-slate-50/80 backdrop-blur-sm',
        'transition-all duration-200'
      )}
    >
      {/* Header */}
      <div className="flex items-center gap-2 px-3 py-2 border-b border-slate-200/60">
        <BookOpen className="w-4 h-4 text-slate-500" />
        <span className="text-sm font-medium text-slate-600">
          参考资料
        </span>
        <span className="text-xs text-slate-400 ml-1">
          ({results.length} 条）
        </span>
      </div>

      {/* Reference list */}
      <div className="divide-y divide-slate-200/60">
        {results.map((item, index) => {
          const isExpanded = expandedIds.has(item.title);
          return (
            <div key={item.title} className="last:border-b-0">
              <button
                onClick={() => toggleExpand(item.title)}
                className={clsx(
                  'w-full flex items-start gap-2 px-3 py-2',
                  'text-left text-sm',
                  'hover:bg-slate-100/60 transition-colors',
                  'select-none'
                )}
              >
                <span className="flex items-center justify-center w-5 h-5 flex-shrink-0 mt-0.5">
                  {isExpanded ? (
                    <ChevronDown className="w-4 h-4 text-slate-400" />
                  ) : (
                    <ChevronRight className="w-4 h-4 text-slate-400" />
                  )}
                </span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                  <span className="text-slate-700 font-medium truncate">
                    {index + 1}. {item.title}
                  </span>
                  {item.category && (
                    <span className="text-xs text-slate-400 flex-shrink-0">
                      [{item.category}]
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2 mt-0.5">
                  <span className="text-xs text-slate-400">
                    来源：{item.source}
                  </span>
                  <span className={clsx('text-xs font-mono', getSimilarityColor(item.similarity))}>
                    {(item.similarity * 100).toFixed(1)}%
                  </span>
                </div>
              </div>
              </button>

              {/* Expanded content */}
              {isExpanded && (
                <div className="px-3 pb-3 pl-10">
                  <div className="border-l-2 border-slate-300 pl-3">
                    <p className="text-xs leading-relaxed text-slate-600 whitespace-pre-wrap">
                      {item.content}
                    </p>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default RagReference;
