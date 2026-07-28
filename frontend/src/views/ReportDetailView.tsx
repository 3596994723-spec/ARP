import { useEffect, useState, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Download, Share2, BookOpen, ChevronRight, FileText, BarChart3, AlertTriangle, Sparkles, X, Menu, List, Pencil, Check } from 'lucide-react';
import { useReportStore } from '@/stores/useReportStore';
import CitationDrawer from '@/components/report/CitationDrawer';
import Badge from '@/components/common/Badge';
import Skeleton from '@/components/common/Skeleton';
import Button from '@/components/common/Button';
import { unescapeText } from '@/utils/format';
import clsx from 'clsx';

/**
 * 清洗文本中的 Markdown 标记、乱码和占位符
 * 作为后端清洗的补充，确保前端渲染干净
 */
function cleanMarkdown(text: string): string {
  if (!text) return text;
  let cleaned = text;

  // 1. 移除 Markdown 标题标记
  cleaned = cleaned.replace(/^#{1,6}\s+/gm, '');

  // 2. 移除加粗/斜体标记
  cleaned = cleaned.replace(/\*\*([^*]+)\*\*/g, '$1');
  cleaned = cleaned.replace(/\*([^*]+)\*/g, '$1');
  cleaned = cleaned.replace(/__([^_]+)__/g, '$1');
  cleaned = cleaned.replace(/_([^_]+)_/g, '$1');

  // 3. 移除列表标记
  cleaned = cleaned.replace(/^[\s]*[-*+]\s+/gm, '');

  // 4. 移除字符计数标记
  cleaned = cleaned.replace(/[（(]~?\d{2,5}[-~]?\d{0,5}[字]?[）)]/g, '');
  cleaned = cleaned.replace(/【~?\d{2,5}[-~]?\d{0,5}[字]?】/g, '');
  cleaned = cleaned.replace(/~\d{2,5}字/g, '');
  cleaned = cleaned.replace(/\d{2,5}-\d{2,5}字/g, '');

  // 5. 移除占位符模式
  cleaned = cleaned.replace(/([Nn]；?\s*){3,}/g, '');
  cleaned = cleaned.replace(/([Nn];\s*){3,}/g, '');
  cleaned = cleaned.replace(/^[\s]*[Nn;；\s]{5,}[\s]*$/gm, '');

  // 6. 移除杂散文本
  cleaned = cleaned.replace(/user\/\S*/g, '');
  cleaned = cleaned.replace(/请\s*[kK][uU][kK]\S*/g, '');
  cleaned = cleaned.replace(/\bD\b/g, '');

  // 7. 移除独立数字标记（如 "(1)" 开头但不是引用标记的行）
  cleaned = cleaned.replace(/^\(\d+\)\s*/gm, '');

  // 8. 清理多余空行
  cleaned = cleaned.replace(/\n{4,}/g, '\n\n\n');
  cleaned = cleaned.trim();

  return cleaned;
}

function ReportDetailView() {
  const { reportId } = useParams();
  const navigate = useNavigate();
  const { currentReport, detailLoading, fetchReportDetail, activeChapter, setActiveChapter, openCitationDetail, updateReportTitle } = useReportStore();
  const [tocDrawerOpen, setTocDrawerOpen] = useState(false);
  const [editingTitle, setEditingTitle] = useState(false);
  const [editTitleValue, setEditTitleValue] = useState('');
  const [savingTitle, setSavingTitle] = useState(false);
  const mainRef = useRef<HTMLElement>(null);
  const chapterRefs = useRef<Record<string, HTMLElement | null>>({});
  const isScrollingRef = useRef(false);

  useEffect(() => {
    if (reportId) {
      fetchReportDetail(Number(reportId));
    }
  }, [reportId, fetchReportDetail]);

  const handleStartEditTitle = () => {
    const currentTitle = currentReport?.report_title || currentReport?.title || '';
    setEditTitleValue(currentTitle);
    setEditingTitle(true);
  };

  const handleSaveTitle = async () => {
    if (!reportId || !editTitleValue.trim()) return;
    setSavingTitle(true);
    const success = await updateReportTitle(Number(reportId), editTitleValue.trim());
    setSavingTitle(false);
    if (success) {
      setEditingTitle(false);
    }
  };

  const handleCancelEditTitle = () => {
    setEditingTitle(false);
    setEditTitleValue('');
  };

  useEffect(() => {
    if (currentReport?.chapters?.length && !activeChapter) {
      setActiveChapter(currentReport.chapters[0].chapter_no);
    }
  }, [currentReport, activeChapter, setActiveChapter]);

  const handleChapterClick = useCallback((chapterNo: string) => {
    setActiveChapter(chapterNo);
    setTocDrawerOpen(false);
    isScrollingRef.current = true;
    const element = chapterRefs.current[chapterNo];
    if (element && mainRef.current) {
      const mainContainer = mainRef.current;
      const elementTop = element.offsetTop;
      mainContainer.scrollTo({
        top: elementTop - 20,
        behavior: 'smooth'
      });
      setTimeout(() => {
        isScrollingRef.current = false;
      }, 500);
    } else {
      isScrollingRef.current = false;
    }
  }, [setActiveChapter]);

  useEffect(() => {
    const mainContainer = mainRef.current;
    if (!mainContainer || !currentReport?.chapters?.length) return;

    const handleScroll = () => {
      if (isScrollingRef.current) return;
      
      const chapters = currentReport.chapters;
      const containerRect = mainContainer.getBoundingClientRect();
      
      let currentVisible = chapters[0]?.chapter_no;
      
      // 从后往前找第一个顶部在视口范围内的章节
      for (let i = chapters.length - 1; i >= 0; i--) {
        const chapter = chapters[i];
        const element = chapterRefs.current[chapter.chapter_no];
        if (element) {
          const rect = element.getBoundingClientRect();
          // 章节顶部相对于容器顶部的位置 <= 150px 时认为该章节可见
          if (rect.top - containerRect.top <= 150) {
            currentVisible = chapter.chapter_no;
            break;
          }
        }
      }
      
      if (currentVisible && currentVisible !== activeChapter) {
        setActiveChapter(currentVisible);
      }
    };

    mainContainer.addEventListener('scroll', handleScroll, { passive: true });
    // 初始触发一次
    handleScroll();
    return () => mainContainer.removeEventListener('scroll', handleScroll);
  }, [currentReport, activeChapter, setActiveChapter]);

  const renderContentWithCitations = (text: string) => {
    if (!text) return null;
    // 先清洗文本再渲染
    const cleanedText = cleanMarkdown(unescapeText(text));
    if (!currentReport?.citations) return cleanedText;
    
    const citationMap: Record<string, any> = {};
    currentReport.citations.forEach((c) => {
      citationMap[String(c.citation_no)] = c;
    });

    const parts = cleanedText.split(/(\[\d+\])/g);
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

  const chapters = currentReport?.chapters || [];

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
            {chapters.map((chapter) => (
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
                <span className="flex-1 truncate">{unescapeText(chapter.chapter_title)}</span>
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
                <span className="font-medium text-slate-700">{currentReport.chapter_count || chapters.length}</span>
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
    <div className="h-full flex flex-col overflow-hidden">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30 flex-shrink-0">
        <div className="px-4 md:px-6 py-4">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 md:gap-4 min-w-0 flex-1">
              <button
                onClick={() => navigate('/reports')}
                className="p-2 -ml-2 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100 transition-colors flex-shrink-0 min-w-11 min-h-11 flex items-center justify-center"
                title="返回报告列表"
              >
                <ArrowLeft className="w-5 h-5" />
              </button>
              <button
                onClick={() => setTocDrawerOpen(true)}
                className="p-2 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100 transition-colors md:hidden flex-shrink-0 min-w-11 min-h-11 flex items-center justify-center"
                title="目录"
              >
                <List className="w-5 h-5" />
              </button>
              <div className="min-w-0 flex-1">
                <h1 className="text-lg md:text-xl font-semibold text-slate-900 truncate flex items-center gap-2">
                  {editingTitle ? (
                    <span className="flex items-center gap-2 flex-1 min-w-0">
                      <input
                        type="text"
                        value={editTitleValue}
                        onChange={(e) => setEditTitleValue(e.target.value)}
                        className="flex-1 min-w-0 px-3 py-1.5 text-lg font-semibold border border-primary-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500 bg-white"
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') handleSaveTitle();
                          if (e.key === 'Escape') handleCancelEditTitle();
                        }}
                        autoFocus
                        maxLength={300}
                      />
                      <button
                        onClick={handleSaveTitle}
                        disabled={savingTitle || !editTitleValue.trim()}
                        className="p-1.5 text-green-600 hover:bg-green-50 rounded-lg transition-colors disabled:opacity-50 flex-shrink-0"
                        title="保存"
                      >
                        <Check className="w-5 h-5" />
                      </button>
                      <button
                        onClick={handleCancelEditTitle}
                        className="p-1.5 text-slate-400 hover:bg-slate-100 rounded-lg transition-colors flex-shrink-0"
                        title="取消"
                      >
                        <X className="w-5 h-5" />
                      </button>
                    </span>
                  ) : (
                    <span className="flex items-center gap-2 min-w-0">
                      <span className="truncate">
                        {unescapeText(currentReport?.report_title || currentReport?.title || '加载中...')}
                      </span>
                      <button
                        onClick={handleStartEditTitle}
                        className="p-1 text-slate-400 hover:text-primary-500 hover:bg-slate-100 rounded transition-colors flex-shrink-0"
                        title="编辑报告名称"
                      >
                        <Pencil className="w-4 h-4" />
                      </button>
                    </span>
                  )}
                </h1>
                <div className="flex items-center gap-2 mt-1 flex-wrap">
                  <span className="text-xs md:text-sm text-slate-500">
                    {currentReport?.report_type_name}
                  </span>
                  {currentReport?.company_name && (
                    <>
                      <span className="text-slate-300 hidden sm:inline">•</span>
                      <span className="text-xs md:text-sm text-slate-500 hidden sm:inline">
                        {currentReport.company_name}
                      </span>
                    </>
                  )}
                  {currentReport?.generated_at && (
                    <>
                      <span className="text-slate-300 hidden sm:inline">•</span>
                      <span className="text-xs md:text-sm text-slate-500 hidden sm:inline">
                        {new Date(currentReport.generated_at).toLocaleDateString()}
                      </span>
                    </>
                  )}
                  <Badge variant="success" dot>
                    已生成
                  </Badge>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-1 md:gap-2 flex-shrink-0">
              <button className="p-2.5 text-slate-500 hover:text-slate-700 hover:bg-slate-100 rounded-lg transition-colors hidden sm:block min-w-11 min-h-11 flex items-center justify-center">
                <Share2 className="w-5 h-5" />
              </button>
              <button className="flex items-center gap-1 md:gap-2 px-3 md:px-4 py-2.5 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-colors text-xs md:text-sm font-medium min-h-11">
                <Download className="w-4 h-4" />
                <span className="hidden sm:inline">导出报告</span>
                <span className="sm:hidden">导出</span>
              </button>
            </div>
          </div>
        </div>
      </header>

      <div className="flex-1 flex overflow-hidden relative min-h-0">
        <aside className="w-64 border-r border-slate-200 bg-slate-50 overflow-y-auto flex-shrink-0 hidden md:block">
          <TocContent />
        </aside>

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

        <main ref={mainRef} className="flex-1 overflow-y-auto bg-white min-w-0">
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
            ) : chapters.length > 0 ? (
              <div className="space-y-10 md:space-y-12">
                {chapters.map((chapter) => (
                  <article
                    key={chapter.chapter_no}
                    id={`chapter-${chapter.chapter_no}`}
                    ref={(el) => { chapterRefs.current[chapter.chapter_no] = el; }}
                    className="scroll-mt-24"
                  >
                    <h2 className="text-xl md:text-2xl font-bold text-slate-900 mb-6 pb-3 border-b border-slate-100">
                      {chapter.chapter_no} {unescapeText(chapter.chapter_title)}
                    </h2>
                    <div className="prose prose-slate max-w-none">
                      {chapter.sections?.map((section, idx) => (
                        <section key={`${chapter.chapter_no}-${idx}`} className="mb-6 md:mb-8">
                          {section.section_title && (
                            <h3 className="text-base md:text-lg font-semibold text-slate-800 mb-3 flex items-center gap-2">
                              <Sparkles className="w-4 h-4 text-primary-500 flex-shrink-0" />
                              {unescapeText(section.section_title)}
                            </h3>
                          )}
                          <div className="text-slate-700 leading-relaxed space-y-4">
                            {section.paragraphs?.map((para, pIdx) => (
                              <p key={`${chapter.chapter_no}-${idx}-${pIdx}`} className="text-sm md:text-base leading-7">
                                {renderContentWithCitations(
                                  typeof para === 'string' ? para : (para.content ?? (para as any).text ?? '')
                                )}
                              </p>
                            ))}
                          </div>
                        </section>
                      ))}
                    </div>
                  </article>
                ))}
                
                <div className="pt-8 border-t border-slate-200">
                  <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
                    <Button
                      variant="secondary"
                      onClick={() => navigate('/reports')}
                      leftIcon={<ArrowLeft className="w-4 h-4" />}
                    >
                      返回报告列表
                    </Button>
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center py-12">
                <FileText className="w-16 h-16 text-slate-300 mx-auto mb-4" />
                {(currentReport as any)?.generating || currentReport?.report_status === 'generating' ? (
                  <>
                    <p className="text-slate-700 font-medium mb-1">报告生成中</p>
                    <p className="text-slate-500 text-sm mb-4">AI 正在撰写分析报告，请稍候...</p>
                  </>
                ) : (
                  <>
                    <p className="text-slate-700 font-medium mb-1">暂无报告内容</p>
                    <p className="text-slate-500 text-sm mb-4">该报告暂无章节内容</p>
                  </>
                )}
                <Button
                  variant="primary"
                  onClick={() => navigate('/reports')}
                >
                  返回报告列表
                </Button>
              </div>
            )}
          </div>
        </main>
      </div>

      <CitationDrawer />
    </div>
  );
}

export default ReportDetailView;
