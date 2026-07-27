import { useState } from 'react';
import { X, FileText, BarChart3, Calculator, Database, AlertCircle } from 'lucide-react';
import type { MessageCitation as MessageCitationType } from '@/types/chat';
import clsx from 'clsx';

interface CitationDetailProps {
  citations: MessageCitationType[];
  onClose: () => void;
}

function getSourceTypeLabel(type: string) {
  const labels: Record<string, string> = {
    financial_item: '财务科目',
    metric: '财务指标',
    report: '分析报告',
    calculation: '计算推导',
    rag: '知识库',
  };
  return labels[type] || type;
}

function getSourceTypeIcon(type: string) {
  switch (type) {
    case 'financial_item':
      return <FileText className="w-4 h-4" />;
    case 'metric':
      return <BarChart3 className="w-4 h-4" />;
    case 'calculation':
      return <Calculator className="w-4 h-4" />;
    case 'report':
      return <FileText className="w-4 h-4" />;
    default:
      return <Database className="w-4 h-4" />;
  }
}

function getConfidenceStyle(level: string) {
  switch (level) {
    case 'high':
      return 'bg-emerald-50 text-emerald-700 border-emerald-200';
    case 'medium':
      return 'bg-amber-50 text-amber-700 border-amber-200';
    case 'low':
      return 'bg-red-50 text-red-700 border-red-200';
    default:
      return 'bg-slate-50 text-slate-700 border-slate-200';
  }
}

function getConfidenceLabel(level: string) {
  switch (level) {
    case 'high':
      return '高可信';
    case 'medium':
      return '中可信';
    case 'low':
      return '低可信';
    default:
      return '未知';
  }
}

export default function CitationDetail({ citations, onClose }: CitationDetailProps) {
  const [activeTab, setActiveTab] = useState<'list' | 'about'>('list');

  return (
    <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg max-h-[80vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-100">
          <div>
            <h3 className="text-lg font-semibold text-slate-900">数据来源引用</h3>
            <p className="text-sm text-slate-500 mt-0.5">
              共 {citations.length} 条引用
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-slate-100 rounded-lg transition-colors"
          >
            <X className="w-5 h-5 text-slate-400" />
          </button>
        </div>

        {/* Tabs */}
        <div className="flex border-b border-slate-100 px-5">
          <button
            onClick={() => setActiveTab('list')}
            className={clsx(
              'px-4 py-3 text-sm font-medium border-b-2 transition-colors -mb-px',
              activeTab === 'list'
                ? 'border-primary-500 text-primary-600'
                : 'border-transparent text-slate-500 hover:text-slate-700'
            )}
          >
            引用列表
          </button>
          <button
            onClick={() => setActiveTab('about')}
            className={clsx(
              'px-4 py-3 text-sm font-medium border-b-2 transition-colors -mb-px',
              activeTab === 'about'
                ? 'border-primary-500 text-primary-600'
                : 'border-transparent text-slate-500 hover:text-slate-700'
            )}
          >
            可信度说明
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-5">
          {activeTab === 'list' ? (
            <div className="space-y-3">
              {citations.map((citation) => (
                <div
                  key={citation.citation_id}
                  className="p-4 bg-slate-50 rounded-xl border border-slate-100 hover:border-primary-200 transition-colors"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-start gap-3 flex-1 min-w-0">
                      <div className="w-8 h-8 rounded-lg bg-white border border-slate-200 flex items-center justify-center text-slate-500 flex-shrink-0">
                        {getSourceTypeIcon(citation.source_type)}
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="inline-flex items-center justify-center text-[10px] font-bold text-white bg-primary-500 w-5 h-5 rounded">
                            {citation.citation_no.replace(/[\[\]]/g, '')}
                          </span>
                          <span className="text-sm font-semibold text-slate-900 truncate">
                            {citation.source_name}
                          </span>
                        </div>
                        <div className="text-xs text-slate-500 mt-1">
                          {getSourceTypeLabel(citation.source_type)} · {citation.source_detail}
                        </div>
                        {citation.original_value && (
                          <div className="mt-2 inline-flex items-center gap-1.5 px-2.5 py-1 bg-white rounded-lg border border-slate-200">
                            <span className="text-xs text-slate-500">原始值:</span>
                            <span className="text-xs font-semibold text-slate-700">
                              {citation.original_value}
                            </span>
                          </div>
                        )}
                        {citation.cell_address && (
                          <div className="text-xs text-slate-400 mt-1.5">
                            位置: {citation.cell_address}
                          </div>
                        )}
                      </div>
                    </div>
                    <span
                      className={clsx(
                        'text-[10px] font-semibold px-2 py-0.5 rounded-full border flex-shrink-0',
                        getConfidenceStyle(citation.confidence)
                      )}
                    >
                      {getConfidenceLabel(citation.confidence)}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="space-y-4">
              <div className="p-4 bg-emerald-50 rounded-xl border border-emerald-100">
                <div className="flex items-center gap-2 mb-2">
                  <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
                  <span className="text-sm font-semibold text-emerald-800">高可信度</span>
                </div>
                <p className="text-sm text-emerald-700 leading-relaxed">
                  数据直接来源于原始财务报表或经过验证的指标计算，可追溯到具体单元格位置，数据准确性有保障。
                </p>
              </div>
              <div className="p-4 bg-amber-50 rounded-xl border border-amber-100">
                <div className="flex items-center gap-2 mb-2">
                  <span className="w-2 h-2 rounded-full bg-amber-500"></span>
                  <span className="text-sm font-semibold text-amber-800">中可信度</span>
                </div>
                <p className="text-sm text-amber-700 leading-relaxed">
                  数据基于报表数据推导计算得出，或来自报告内容汇总，准确性依赖原始数据质量。
                </p>
              </div>
              <div className="p-4 bg-red-50 rounded-xl border border-red-100">
                <div className="flex items-center gap-2 mb-2">
                  <span className="w-2 h-2 rounded-full bg-red-500"></span>
                  <span className="text-sm font-semibold text-red-800">低可信度</span>
                </div>
                <p className="text-sm text-red-700 leading-relaxed">
                  内容为AI分析推理或主观判断，不涉及具体数据，仅供参考，建议结合实际情况判断。
                </p>
              </div>
              <div className="p-4 bg-slate-50 rounded-xl border border-slate-100">
                <div className="flex items-start gap-2">
                  <AlertCircle className="w-4 h-4 text-slate-400 mt-0.5 flex-shrink-0" />
                  <p className="text-xs text-slate-500 leading-relaxed">
                    审报通致力于提供准确的财务分析，但所有结论仅供参考，不构成任何投资建议。
                    重要决策请结合原始报表数据和专业人士意见。
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
