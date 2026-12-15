import { useEffect, useState, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Download, Share2, X, Menu, List, Pencil, Check, FileText, ChevronDown, FileDown, FileType, AlertTriangle } from 'lucide-react';
import { useReportStore } from '@/stores/useReportStore';
import CitationDrawer from '@/components/report/CitationDrawer';
import ReportTocTree from '@/components/report/ReportTocTree';
import ReportChapterCard from '@/components/report/ReportChapterCard';
import ReportSectionBlock from '@/components/report/ReportSectionBlock';
import ReportSummaryCard from '@/components/report/ReportSummaryCard';
import Badge from '@/components/common/Badge';
import Skeleton from '@/components/common/Skeleton';
import Button from '@/components/common/Button';
import { unescapeText, formatDate } from '@/utils/format';
import { exportReportAsHtml, shareReport } from '@/utils/export';
import { useUIStore } from '@/stores/useUIStore';
import { exportReport as exportReportApi } from '@/api/report';
import clsx from 'clsx';
import { getValidityMeta } from '@/utils/reportValidity';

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
  const {
    currentReport,
    detailLoading,
    fetchReportDetail,
    activeChapter,
    activeSection,
    expandedChapters,
    setActiveChapter,
    setActiveSection,
    toggleChapterExpand,
    openCitationDetail,
    updateReportTitle,
  } = useReportStore();
  const [tocDrawerOpen, setTocDrawerOpen] = useState(false);
  const [editingTitle, setEditingTitle] = useState(false);
  const [editTitleValue, setEditTitleValue] = useState('');
  const [savingTitle, setSavingTitle] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [exportMenuOpen, setExportMenuOpen] = useState(false);
  const exportMenuRef = useRef<HTMLDivElement>(null);
  const mainRef = useRef<HTMLElement>(null);
  const chapterRefs = useRef<Record<string, HTMLElement | null>>({});
  const sectionRefs = useRef<Record<string, HTMLElement | null>>({});
  const isScrollingRef = useRef(false);
  const { showToast } = useUIStore();

  useEffect(() => {
    if (reportId) {
      fetchReportDetail(Number(reportId));
    }
  }, [reportId, fetchReportDetail]);

  // 点击外部关闭导出菜单
  useEffect(() => {
    if (!exportMenuOpen) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (exportMenuRef.current && !exportMenuRef.current.contains(e.target as Node)) {
        setExportMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [exportMenuOpen]);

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

  const handleExportHtml = () => {
    if (!currentReport) return;
    setExporting(true);
    try {
      const title = currentReport.report_title || currentReport.title || '财务分析报告';
      exportReportAsHtml(currentReport as any, title);
      showToast('报告导出成功', 'success');
    } catch {
      showToast('导出失败，请重试', 'error');
    } finally {
      setExporting(false);
      setExportMenuOpen(false);
    }
  };

  const handleExportFile = async (format: 'docx' | 'pdf') => {
    if (!currentReport) return;
    setExporting(true);
    try {
      const reportId = (currentReport as any).report_id || (currentReport as any).id;
      await exportReportApi(reportId, { format });
      showToast(`报告导出成功（${format.toUpperCase()}）`, 'success');
    } catch {
      showToast(`导出${format.toUpperCase()}失败，请重试`, 'error');
    } finally {
      setExporting(false);
      setExportMenuOpen(false);
    }
  };

  const handleShare = async () => {
    const title = currentReport?.report_title || currentReport?.title || '财务分析报告';
    await shareReport(title);
    if (!navigator.share) {
      showToast('链接已复制到剪贴板', 'success');
    }
  };

  const scrollToChapter = useCallback((chapterNo: string) => {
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

  const handleChapterClick = useCallback((chapterNo: string) => {
    scrollToChapter(chapterNo);
  }, [scrollToChapter]);

  const handleSectionClick = useCallback((chapterNo: string, sectionKey: string) => {
    setActiveSection(sectionKey);
    setTocDrawerOpen(false);
    isScrollingRef.current = true;
    const element = sectionRefs.current[sectionKey];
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
      // 如果找不到小节元素，滚动到章节
      scrollToChapter(chapterNo);
    }
  }, [setActiveSection, scrollToChapter]);

  useEffect(() => {
    const mainContainer = mainRef.current;
    if (!mainContainer || !currentReport?.chapters?.length) return;

    const handleScroll = () => {
      if (isScrollingRef.current) return;
      
      const chapters = currentReport.chapters;
      const containerRect = mainContainer.getBoundingClientRect();
      
      let currentVisible = chapters[0]?.chapter_no;
      let currentSectionVisible: string | null = null;
      
      // 从后往前找第一个顶部在视口范围内的章节
      for (let i = chapters.length - 1; i >= 0; i--) {
        const chapter = chapters[i];
        const element = chapterRefs.current[chapter.chapter_no];
        if (element) {
          const rect = element.getBoundingClientRect();
          // 章节顶部相对于容器顶部的位置 <= 150px 时认为该章节可见
          if (rect.top - containerRect.top <= 150) {
            currentVisible = chapter.chapter_no;
            // 查找当前章节下的可见小节
            if (chapter.sections?.length) {
              for (let s = chapter.sections.length - 1; s >= 0; s--) {
                const sectionKey = `${chapter.chapter_no}-${s}`;
                const sectionEl = sectionRefs.current[sectionKey];
                if (sectionEl) {
                  const sRect = sectionEl.getBoundingClientRect();
                  if (sRect.top - containerRect.top <= 180) {
                    currentSectionVisible = sectionKey;
                    break;
                  }
                }
              }
            }
            break;
          }
        }
      }
      
      if (currentVisible && currentVisible !== activeChapter) {
        setActiveChapter(currentVisible);
      }
      if (currentSectionVisible !== null && currentSectionVisible !== activeSection) {
        setActiveSection(currentSectionVisible);
      }
    };

    mainContainer.addEventListener('scroll', handleScroll, { passive: true });
    // 初始触发一次
    handleScroll();
    return () => mainContainer.removeEventListener('scroll', handleScroll);
  }, [currentReport, activeChapter, activeSection, setActiveChapter, setActiveSection]);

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
  const validity = getValidityMeta(currentReport?.validity_status, currentReport?.is_current);
  const isReadOnly = !!currentReport?.read_only;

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
                      {!isReadOnly && (
                        <button
                          onClick={handleStartEditTitle}
                          className="p-1 text-slate-400 hover:text-primary-500 hover:bg-slate-100 rounded transition-colors flex-shrink-0"
                          title="编辑报告名称"
                        >
                          <Pencil className="w-4 h-4" />
                        </button>
                      )}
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
                        {formatDate(currentReport.generated_at)}
                      </span>
                    </>
                  )}
                  {validity ? (
                    <Badge variant={validity.tone === 'warning' ? 'warning' : 'default'} dot>
                      {validity.label}
                    </Badge>
                  ) : (
                    <Badge variant="success" dot>
                      已生成
                    </Badge>
                  )}
                  {isReadOnly && <Badge variant="default">只读</Badge>}
                </div>
              </div>
            </div>
            <div className="flex items-center gap-1 md:gap-2 flex-shrink-0">
              <button
                onClick={handleShare}
                className="p-2.5 text-slate-500 hover:text-slate-700 hover:bg-slate-100 rounded-lg transition-colors hidden sm:block min-w-11 min-h-11 flex items-center justify-center"
                title="分享报告"
              >
                <Share2 className="w-5 h-5" />
              </button>
              <div className="relative" ref={exportMenuRef}>
                <button
                  onClick={() => setExportMenuOpen(!exportMenuOpen)}
                  disabled={exporting}
                  className="flex items-center gap-1 md:gap-2 px-3 md:px-4 py-2.5 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-colors text-xs md:text-sm font-medium min-h-11 disabled:opacity-60"
                >
                  <Download className="w-4 h-4" />
                  <span className="hidden sm:inline">{exporting ? '导出中...' : '导出报告'}</span>
                  <span className="sm:hidden">{exporting ? '...' : '导出'}</span>
                  <ChevronDown className="w-3.5 h-3.5 hidden sm:block" />
                </button>
                {exportMenuOpen && (
                  <div className="absolute right-0 top-full mt-1 w-48 bg-white rounded-lg shadow-xl border border-slate-200 py-1 z-50">
                    <button
                      onClick={handleExportHtml}
                      className="w-full px-3 py-2.5 text-left hover:bg-slate-50 transition-colors flex items-center gap-2.5"
                    >
                      <FileText className="w-4 h-4 text-slate-400" />
                      <div>
                        <p className="text-sm text-slate-700">HTML 网页</p>
                        <p className="text-xs text-slate-400">本地导出，保留格式</p>
                      </div>
                    </button>
                    <button
                      onClick={() => handleExportFile('docx')}
                      className="w-full px-3 py-2.5 text-left hover:bg-slate-50 transition-colors flex items-center gap-2.5"
                    >
                      <FileDown className="w-4 h-4 text-blue-500" />
                      <div>
                        <p className="text-sm text-slate-700">Word 文档</p>
                        <p className="text-xs text-slate-400">.docx 格式</p>
                      </div>
                    </button>
                    <button
                      onClick={() => handleExportFile('pdf')}
                      className="w-full px-3 py-2.5 text-left hover:bg-slate-50 transition-colors flex items-center gap-2.5"
                    >
                      <FileType className="w-4 h-4 text-red-500" />
                      <div>
                        <p className="text-sm text-slate-700">PDF 文档</p>
                        <p className="text-xs text-slate-400">.pdf 格式</p>
                      </div>
                    </button>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </header>

      <div className="flex-1 flex overflow-hidden relative min-h-0">
        {/* Desktop sidebar */}
        <aside className="w-64 border-r border-slate-200 bg-slate-50 overflow-y-auto flex-shrink-0 hidden md:block">
          <ReportTocTree
            chapters={chapters}
            activeChapter={activeChapter}
            activeSection={activeSection}
            expandedChapters={expandedChapters}
            loading={detailLoading}
            chapterCount={currentReport?.chapter_count}
            metricCount={currentReport?.metric_count}
            conflictCount={currentReport?.conflict_count}
            countsSource={currentReport?.counts_source}
            onChapterClick={handleChapterClick}
            onSectionClick={handleSectionClick}
            onToggleExpand={toggleChapterExpand}
          />
        </aside>

        {/* Mobile drawer */}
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
            <ReportTocTree
              chapters={chapters}
              activeChapter={activeChapter}
              activeSection={activeSection}
              expandedChapters={expandedChapters}
              loading={detailLoading}
              chapterCount={currentReport?.chapter_count}
              metricCount={currentReport?.metric_count}
              conflictCount={currentReport?.conflict_count}
            countsSource={currentReport?.counts_source}
              onChapterClick={handleChapterClick}
              onSectionClick={handleSectionClick}
              onToggleExpand={toggleChapterExpand}
              onClose={() => setTocDrawerOpen(false)}
              showCloseButton
            />
          </div>
        </>

        {/* Main content */}
        <main ref={mainRef} className="flex-1 overflow-y-auto bg-slate-50 min-w-0">
          <div className="page-container py-6 md:py-8">
            {detailLoading ? (
              <div className="space-y-6">
                {/* Summary skeleton */}
                <div className="bg-white rounded-card border border-slate-200 shadow-sm p-6">
                  <Skeleton variant="text" width="30%" height="24px" className="mb-4" />
                  <div className="grid grid-cols-3 gap-4">
                    {[...Array(3)].map((_, i) => (
                      <Skeleton key={i} variant="text" width="100%" height="60px" />
                    ))}
                  </div>
                </div>
                {/* Chapter skeletons */}
                {[...Array(3)].map((_, i) => (
                  <div key={i} className="bg-white rounded-card border border-slate-200 shadow-sm overflow-hidden">
                    <div className="h-14 bg-slate-50 border-b border-slate-100" />
                    <div className="p-6 space-y-3">
                      {[...Array(5)].map((_, j) => (
                        <Skeleton key={j} variant="text" width="100%" height="16px" />
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            ) : chapters.length > 0 ? (
              <div className="space-y-6 md:space-y-8">
                {/* 失效报告提示 */}
                {currentReport?.invalid_reason && (
                  <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 flex items-start gap-3">
                    <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-amber-800">
                        {validity?.status === 'superseded' ? '该报告为历史版本，仅可查看' : '该报告已失效，仅可查看'}
                      </p>
                      <p className="text-xs text-amber-700 mt-1">
                        失效原因：{currentReport.invalid_reason}
                      </p>
                    </div>
                  </div>
                )}
                {/* Report summary card */}
                <ReportSummaryCard
                  companyName={currentReport?.company_name}
                  reportPeriod={currentReport?.report_period}
                  reportTypeName={currentReport?.report_type_name}
                  chapterCount={currentReport?.chapter_count || chapters.length}
                  metricCount={currentReport?.metric_count}
                  conflictCount={currentReport?.conflict_count}
                  countsSource={currentReport?.counts_source}
                  generatedAt={currentReport?.generated_at}
                />

                {/* Chapter cards */}
                {chapters.map((chapter) => (
                  <div
                    key={chapter.chapter_no}
                    ref={(el) => { chapterRefs.current[chapter.chapter_no] = el; }}
                  >
                    <ReportChapterCard chapter={chapter}>
                      <div className="space-y-6 md:space-y-8">
                        {chapter.sections?.map((section, sIdx) => {
                          const sectionKey = `${chapter.chapter_no}-${sIdx}`;
                          return (
                            <div
                              key={sectionKey}
                              ref={(el) => { sectionRefs.current[sectionKey] = el; }}
                            >
                              <ReportSectionBlock
                                section={section}
                                sectionIndex={sIdx}
                                chapterNo={chapter.chapter_no}
                                renderContent={renderContentWithCitations}
                              />
                            </div>
                          );
                        })}
                      </div>
                    </ReportChapterCard>
                  </div>
                ))}
                
                {/* Back button */}
                <div className="pt-4">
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
              <div className="text-center py-12 bg-white rounded-card border border-slate-200 shadow-sm">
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
