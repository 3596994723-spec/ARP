import { ChevronDown, ChevronRight, BookOpen, FileText, BarChart3, AlertTriangle, X } from 'lucide-react';
import type { ReportChapter, CountsSource } from '@/types';
import { unescapeText } from '@/utils/format';
import { formatCountValue } from '@/utils/reportValidity';
import clsx from 'clsx';

interface ReportTocTreeProps {
  chapters: ReportChapter[];
  activeChapter: string | null;
  activeSection: string | null;
  expandedChapters: Set<string>;
  loading?: boolean;
  chapterCount?: number;
  metricCount?: number | null;
  conflictCount?: number | null;
  countsSource?: CountsSource;
  onChapterClick: (chapterNo: string) => void;
  onSectionClick: (chapterNo: string, sectionNo: string) => void;
  onToggleExpand: (chapterNo: string) => void;
  onClose?: () => void;
  showCloseButton?: boolean;
}

function ReportTocTree({
  chapters,
  activeChapter,
  activeSection,
  expandedChapters,
  loading = false,
  chapterCount,
  metricCount,
  conflictCount,
  countsSource,
  onChapterClick,
  onSectionClick,
  onToggleExpand,
  onClose,
  showCloseButton = false,
}: ReportTocTreeProps) {
  const displayChapterCount = chapterCount ?? chapters.length;

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between px-5 py-4 border-b border-slate-100">
        <div className="flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-slate-500" />
          <h3 className="text-base font-semibold text-slate-900">报告目录</h3>
        </div>
        {showCloseButton && (
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        )}
      </div>

      {/* Tree content */}
      <div className="flex-1 overflow-y-auto p-4">
        {loading ? (
          <div className="space-y-2">
            {[...Array(6)].map((_, i) => (
              <div
                key={i}
                className="w-full h-9 bg-slate-100 rounded-lg animate-pulse"
              />
            ))}
          </div>
        ) : (
          <nav className="space-y-1">
            {chapters.map((chapter) => {
              const isExpanded = expandedChapters.has(chapter.chapter_no);
              const isActive = activeChapter === chapter.chapter_no;

              return (
                <div key={chapter.chapter_no}>
                  {/* Chapter item */}
                  <div
                    onClick={() => {
                      onChapterClick(chapter.chapter_no);
                      if (!isExpanded) {
                        onToggleExpand(chapter.chapter_no);
                      }
                    }}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        onChapterClick(chapter.chapter_no);
                        if (!isExpanded) {
                          onToggleExpand(chapter.chapter_no);
                        }
                      }
                    }}
                    className={clsx(
                      'w-full flex items-center gap-2 px-3 py-2.5 rounded-lg text-sm text-left transition-all cursor-pointer',
                      isActive
                        ? 'bg-primary-50 text-primary-700 font-medium'
                        : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                    )}
                  >
                    <span
                      onClick={(e) => {
                        e.stopPropagation();
                        onToggleExpand(chapter.chapter_no);
                      }}
                      role="button"
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault();
                          e.stopPropagation();
                          onToggleExpand(chapter.chapter_no);
                        }
                      }}
                      className="p-0.5 -ml-1 rounded hover:bg-slate-200/50 transition-colors flex-shrink-0 cursor-pointer"
                    >
                      {isExpanded ? (
                        <ChevronDown className={clsx(
                          'w-4 h-4',
                          isActive ? 'text-primary-500' : 'text-slate-400'
                        )} />
                      ) : (
                        <ChevronRight className={clsx(
                          'w-4 h-4',
                          isActive ? 'text-primary-500' : 'text-slate-400'
                        )} />
                      )}
                    </span>
                    <span className="text-xs font-mono w-5 flex-shrink-0 opacity-60">
                      {chapter.chapter_no}
                    </span>
                    <span className="flex-1 truncate">
                      {unescapeText(chapter.chapter_title)}
                    </span>
                  </div>

                  {/* Sections */}
                  {isExpanded && chapter.sections?.length > 0 && (
                    <div className="mt-0.5 ml-4 space-y-0.5 border-l border-slate-100 pl-2">
                      {chapter.sections.map((section, sIdx) => {
                        const sectionKey = `${chapter.chapter_no}-${sIdx}`;
                        const isSectionActive = activeSection === sectionKey;

                        return (
                          <button
                            key={sectionKey}
                            onClick={() => onSectionClick(chapter.chapter_no, sectionKey)}
                            className={clsx(
                              'w-full flex items-center gap-2 px-3 py-2 rounded-lg text-xs text-left transition-all',
                              isSectionActive
                                ? 'bg-primary-50/50 text-primary-700 font-medium'
                                : 'text-slate-500 hover:bg-slate-50 hover:text-slate-700'
                            )}
                          >
                            <span className="w-1 h-1 rounded-full bg-slate-300 flex-shrink-0" />
                            <span className="flex-1 truncate">
                              {section.section_title || `小节 ${sIdx + 1}`}
                            </span>
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>
              );
            })}
          </nav>
        )}

        {/* Stats */}
        {!loading && chapters.length > 0 && (
          <div className="mt-6 pt-4 border-t border-slate-200">
            <p className="text-xs text-slate-500 mb-3">报告统计</p>
            <div className="space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-500 flex items-center gap-1.5">
                  <FileText className="w-3.5 h-3.5" />
                  章节
                </span>
                <span className="font-medium text-slate-700">{displayChapterCount}</span>
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-500 flex items-center gap-1.5">
                  <BarChart3 className="w-3.5 h-3.5" />
                  指标
                </span>
                <span className="font-medium text-slate-700">{formatCountValue(metricCount, countsSource)}</span>
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-500 flex items-center gap-1.5">
                  <AlertTriangle className="w-3.5 h-3.5" />
                  冲突
                </span>
                <span className="font-medium text-slate-700">{formatCountValue(conflictCount, countsSource)}</span>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default ReportTocTree;
