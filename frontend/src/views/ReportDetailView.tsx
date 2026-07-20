import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Download, Share2, BookOpen, ChevronRight, FileText, BarChart3, AlertTriangle, Sparkles, X, Menu } from 'lucide-react';
import { useReportStore } from '@/stores/useReportStore';
import CitationDrawer from '@/components/report/CitationDrawer';
import Badge from '@/components/common/Badge';
import Skeleton from '@/components/common/Skeleton';
import clsx from 'clsx';

function ReportDetailView() {
  const { reportId } = useParams();
  const navigate = useNavigate();
  const { currentReport, detailLoading, fetchReportDetail, activeChapter, setActiveChapter, openCitationDetail } = useReportStore();
  const [tocDrawerOpen, setTocDrawerOpen] = useState(false);

  useEffect(() => {
    if (reportId) {
      fetchReportDetail(Number(reportId));
    }
  }, [reportId, fetchReportDetail]);

  useEffect(() => {
    if (currentReport?.chapters?.length && !activeChapter) {
      setActiveChapter(currentReport.chapters[0].chapter_no);
    }
  }, [currentReport, activeChapter, setActiveChapter]);

  const activeChapterData = currentReport?.chapters?.find(
    (c) => c.chapter_no === activeChapter
  );

  const handleChapterClick = (chapterNo: string) => {
    setActiveChapter(chapterNo);
    setTocDrawerOpen(false);
  };

  const renderContentWithCitations = (text: string) => {
    if (!currentReport?.citations) return text;
    
    const citationMap: Record<string, any> = {};
    currentReport.citations.forEach((c) => {
      citationMap[String(c.citation_no)] = c;
    });

    const parts = text.split(/(\[\d+\])/g);
    return parts.map((part, index) => {
      const match = part.match(/\[(\d+)\]/);
      if (match) {
        const citationNo = match[1];
        return (
          <span
            key={index}
            onClick={() => {
              const citation = currentReport.citations?.find((c) => String(c.citation_no) === citationNo);
              if (citation) openCitationDetail(citation.citation_id);
            }}
            className="inline-flex items-center justify-center w-5 h-5 mx-0.5 text-xs font-medium text-primary-600 bg-primary-50 rounded-full cursor-pointer hover:bg-primary-100 transition-colors align-middle"
          >
            {citationNo}
          </span>
        );
      }
      return <span key={index}>{part}</span>;
    });
  };

  const TocContent = () => (
    <div className="h-full flex flex-col">
      <div className="flex items-center justify-between px-5 py-4 border-b border-slate-100">
        <div className="flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-slate-500" />
          <h3 className="text-base font-semibold text-slate-900">报告目录</h3>
        </div>
        <button
          onClick={() => setTocDrawerOpen(false)}
          className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors md:hidden"
        >
          <X className="w-5 h-5" />
        </button>
      </div>
      <div className="flex-1 overflow-y-auto p-4">
        {detailLoading ? (
          <div className="space-y-2">
            {[...Array(6)].map((_, i) => (
              <Skeleton key={i} variant="text" width="100%" height="36px" className="rounded-lg" />
            ))}
          </div>
        ) : (
          <nav className="space-y-1">
            {currentReport?.chapters?.map((chapter) => (
              <button
                key={chapter.chapter_no}
                onClick={() => handleChapterClick(chapter.chapter_no)}
                className={clsx(
                  'w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-left transition-all',
                  activeChapter === chapter.chapter_no
                    ? 'bg-white text-primary-600 shadow-sm font-medium'
                    : 'text-slate-600 hover:bg-white/50 hover:text-slate-900'
                )}
              >
                <span className="text-xs font-mono text-slate-400 w-6">
                  {chapter.chapter_no}
                </span>
                <span className="flex-1 truncate">{chapter.chapter_title}</span>
                <ChevronRight className={clsx(
                  'w-4 h-4 flex-shrink-0 transition-colors',
                  activeChapter === chapter.chapter_no ? 'text-primary-400' : 'text-slate-300'
                )} />
              </button>
            ))}
          </nav>
        )}

        {currentReport && (
          <div className="mt-6 pt-4 border-t border-slate-200">
            <p className="text-xs text-slate-500 mb-3">报告统计</p>
            <div className="space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-500 flex items-center gap-1.5">
                  <FileText className="w-3.5 h-3.5" />
                  章节
                </span>
                <span className="font-medium text-slate-700">{currentReport.chapter_count}</span>
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-500 flex items-center gap-1.5">
                  <BarChart3 className="w-3.5 h-3.5" />
                  指标
                </span>
                <span className="font-medium text-slate-700">{currentReport.metric_count}</span>
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-500 flex items-center gap-1.5">
                  <AlertTriangle className="w-3.5 h-3.5" />
                  冲突
                </span>
                <span className="font-medium text-slate-700">{currentReport.conflict_count}</span>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="min-h-full flex flex-col">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30">
        <div className="px-4 md:px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 md:gap-4 min-w-0">
              <button
                onClick={() => navigate('/reports')}
                className="p-2 -ml-2 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100 transition-colors flex-shrink-0"
              >
                <ArrowLeft className="w-5 h-5" />
              </button>
              <button
                onClick={() => setTocDrawerOpen(true)}
                className="p-2 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100 transition-colors md:hidden flex-shrink-0"
              >
                <Menu className="w-5 h-5" />
              </button>
              <div className="min-w-0">
                <h1 className="text-lg md:text-xl font-semibold text-slate-900 truncate">
                  {currentReport?.report_title || '加载中...'}
                </h1>
                <div className="flex items-center gap-2 mt-1 flex-wrap">
                  <span className="text-xs md:text-sm text-slate-500">
                    {currentReport?.report_type_name}
                  </span>
                  <span className="text-slate-300 hidden sm:inline">•</span>
                  <span className="text-xs md:text-sm text-slate-500 hidden sm:inline">
                    {currentReport?.generated_at && new Date(currentReport.generated_at).toLocaleDateString()}
                  </span>
                  <Badge variant="success" dot>
                    已生成
                  </Badge>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-1 md:gap-2 flex-shrink-0">
              <button className="p-2 text-slate-500 hover:text-slate-700 hover:bg-slate-100 rounded-lg transition-colors hidden sm:block">
                <Share2 className="w-5 h-5" />
              </button>
              <button className="flex items-center gap-1 md:gap-2 px-3 md:px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-colors text-xs md:text-sm font-medium">
                <Download className="w-4 h-4" />
                <span className="hidden sm:inline">导出报告</span>
                <span className="sm:hidden">导出</span>
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Content */}
      <div className="flex-1 flex overflow-hidden relative">
        {/* 目录侧边栏 - 桌面端 */}
        <aside className="w-64 border-r border-slate-200 bg-slate-50 overflow-y-auto flex-shrink-0 hidden md:block">
          <TocContent />
        </aside>

        {/* 移动端目录抽屉 */}
        <>
          <div
            className={clsx(
              'fixed inset-0 z-40 bg-slate-900/50 backdrop-blur-sm transition-opacity duration-300 md:hidden',
              tocDrawerOpen ? 'opacity-100' : 'opacity-0 pointer-events-none'
            )}
            onClick={() => setTocDrawerOpen(false)}
          />
          <div
            className={clsx(
              'fixed top-0 left-0 z-50 h-full w-72 bg-white shadow-2xl transition-transform duration-300 ease-out md:hidden',
              tocDrawerOpen ? 'translate-x-0' : '-translate-x-full'
            )}
          >
            <TocContent />
          </div>
        </>

        {/* 正文 */}
        <main className="flex-1 overflow-y-auto bg-white">
          <div className="max-w-3xl mx-auto px-4 md:px-8 py-6 md:py-8">
            {detailLoading ? (
              <div className="space-y-6">
                <Skeleton variant="text" width="40%" height="32px" />
                <div className="space-y-3">
                  {[...Array(8)].map((_, i) => (
                    <Skeleton key={i} variant="text" width="100%" height="16px" />
                  ))}
                </div>
              </div>
            ) : activeChapterData ? (
              <article>
                <h2 className="text-xl md:text-2xl font-bold text-slate-900 mb-6">
                  {activeChapterData.chapter_no} {activeChapterData.chapter_title}
                </h2>
                <div className="prose prose-slate max-w-none">
                  {activeChapterData.sections?.map((section, idx) => (
                    <section key={idx} className="mb-6 md:mb-8">
                      {section.section_title && (
                        <h3 className="text-base md:text-lg font-semibold text-slate-800 mb-3 flex items-center gap-2">
                          <Sparkles className="w-4 h-4 text-primary-500 flex-shrink-0" />
                          {section.section_title}
                        </h3>
                      )}
                      <div className="text-slate-700 leading-relaxed space-y-4">
                        {section.paragraphs?.map((para, pIdx) => (
                          <p key={pIdx} className="text-sm leading-7">
                            {renderContentWithCitations(para.content)}
                          </p>
                        ))}
                      </div>
                    </section>
                  ))}
                </div>
              </article>
            ) : null}
          </div>
        </main>
      </div>

      {/* 溯源抽屉 */}
      <CitationDrawer />
    </div>
  );
}

export default ReportDetailView;
