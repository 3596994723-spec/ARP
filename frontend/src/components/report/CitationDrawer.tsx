import { X, FileText, Link2, CheckCircle, FileSearch, ChevronRight, Calculator, Database, Loader2, MapPin } from 'lucide-react';
import Drawer from '@/components/common/Drawer';
import { useReportStore } from '@/stores/useReportStore';
import Badge from '@/components/common/Badge';
import Skeleton from '@/components/common/Skeleton';

function CitationDrawer() {
  const { citationDetail, citationDrawerOpen, closeCitationDrawer, citationLoading } = useReportStore();

  if (!citationDetail && !citationLoading) return null;

  const hasSources = citationDetail && Object.keys(citationDetail.source_types || {}).length > 0;

  return (
    <Drawer
      open={citationDrawerOpen}
      onClose={closeCitationDrawer}
      title="数据溯源"
      size="lg"
    >
      {citationLoading && !citationDetail ? (
        <div className="space-y-5">
          <Skeleton variant="text" width="60%" height="24px" />
          <Skeleton variant="text" width="100%" height="80px" />
          <Skeleton variant="text" width="40%" height="20px" />
          <Skeleton variant="text" width="100%" height="120px" />
        </div>
      ) : citationDetail ? (
        <div className="space-y-5">
          {/* 引用目标 */}
          <div className="bg-primary-50 rounded-xl p-4 border border-primary-100">
            <div className="flex items-center gap-2 mb-2">
              <Link2 className="w-4 h-4 text-primary-500" />
              <span className="text-sm font-medium text-primary-700">引用目标</span>
              <Badge variant="primary" className="ml-auto">
                {citationDetail.citation_no}
              </Badge>
            </div>
            <p className="text-base font-semibold text-slate-900 leading-relaxed">
              {citationDetail.target_display}
            </p>
            {citationDetail.context_text && citationDetail.context_text !== citationDetail.target_display && (
              <p className="text-sm text-slate-600 mt-2 leading-relaxed">
                {citationDetail.context_text}
              </p>
            )}
          </div>

          {/* 来源类型统计 */}
          {hasSources && (
            <div>
              <h4 className="text-sm font-semibold text-slate-700 mb-3 flex items-center gap-2">
                <FileSearch className="w-4 h-4 text-slate-500" />
                来源类型
              </h4>
              <div className="grid grid-cols-2 gap-2">
                {Object.entries(citationDetail.source_types).map(([type, data]) => (
                  <div key={type} className="bg-slate-50 rounded-lg p-3">
                    <p className="text-xs text-slate-500 mb-1">
                      {type === 'parsed_value' && '报表解析值'}
                      {type === 'calculated_value' && '计算指标'}
                      {type === 'llm_extracted' && 'LLM 提取'}
                      {type === 'formula_based' && '公式推导'}
                    </p>
                    <p className="text-sm font-semibold text-slate-800">{(data as any).count} 条</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 解析值来源（原始报表数据） */}
          {citationDetail.source_types?.parsed_value && (
            <div>
              <h4 className="text-sm font-semibold text-slate-700 mb-3 flex items-center gap-2">
                <Database className="w-4 h-4 text-slate-500" />
                原始报表数据
              </h4>
              <div className="space-y-2">
                {(citationDetail.source_types.parsed_value as any).items.map((item: any, index: number) => (
                  <div
                    key={index}
                    className="bg-slate-50 rounded-lg p-4 hover:bg-slate-100 transition-colors"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex items-start gap-3 flex-1 min-w-0">
                        <div className="w-9 h-9 rounded-lg bg-white border border-slate-200 flex items-center justify-center flex-shrink-0">
                          <FileText className="w-4 h-4 text-slate-500" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <p className="text-sm font-medium text-slate-700 truncate">
                            {item.item_name}
                          </p>
                          <p className="text-xs text-slate-500 mt-0.5">
                            {item.statement_name}
                          </p>
                          {item.cell_address && (
                            <div className="flex items-center gap-1 mt-1.5">
                              <MapPin className="w-3 h-3 text-slate-400" />
                              <span className="text-xs text-slate-400 font-mono">
                                {item.sheet_name ? `${item.sheet_name}!` : ''}{item.cell_address}
                              </span>
                            </div>
                          )}
                        </div>
                      </div>
                      <div className="text-right flex-shrink-0">
                        <p className="text-sm font-bold text-slate-900">{item.raw_value}</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 计算过程（指标） */}
          {citationDetail.source_types?.calculated_value && (
            <div>
              <h4 className="text-sm font-semibold text-slate-700 mb-3 flex items-center gap-2">
                <Calculator className="w-4 h-4 text-slate-500" />
                计算过程
              </h4>
              <div className="space-y-2">
                {(citationDetail.source_types.calculated_value as any).items.map((item: any, index: number) => (
                  <div
                    key={index}
                    className="bg-slate-900 rounded-lg p-4 font-mono text-sm"
                  >
                    <div className="text-slate-300 space-y-2">
                      {item.metric_name && (
                        <div>
                          <p className="text-slate-400 text-xs">指标名称</p>
                          <p className="text-primary-300 font-semibold">{item.metric_name}</p>
                        </div>
                      )}
                      <div>
                        <p className="text-slate-400 text-xs">计算公式</p>
                        <p className="text-emerald-300">{item.formula}</p>
                      </div>
                      {item.calc_process && (
                        <div>
                          <p className="text-slate-400 text-xs">计算说明</p>
                          <p className="text-amber-300 text-xs leading-relaxed">{item.calc_process}</p>
                        </div>
                      )}
                      {item.result !== undefined && item.result !== null && (
                        <div className="pt-2 border-t border-slate-700">
                          <p className="text-slate-400 text-xs">计算结果</p>
                          <p className="text-white font-bold text-base">{item.result}</p>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* LLM 提取来源 */}
          {citationDetail.source_types?.llm_extracted && (
            <div>
              <h4 className="text-sm font-semibold text-slate-700 mb-3 flex items-center gap-2">
                <FileText className="w-4 h-4 text-slate-500" />
                LLM 提取来源
              </h4>
              <div className="space-y-2">
                {(citationDetail.source_types.llm_extracted as any).items.map((item: any, index: number) => (
                  <div
                    key={index}
                    className="bg-slate-50 rounded-lg p-4"
                  >
                    <p className="text-sm text-slate-700 leading-relaxed mb-2">
                      {item.source_text}
                    </p>
                    <div className="flex items-center justify-between">
                      <span className="text-xs text-slate-500">提取值</span>
                      <span className="text-sm font-semibold text-slate-800">{item.extracted_value}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 公式推导来源 */}
          {citationDetail.source_types?.formula_based && (
            <div>
              <h4 className="text-sm font-semibold text-slate-700 mb-3 flex items-center gap-2">
                <Calculator className="w-4 h-4 text-slate-500" />
                公式推导
              </h4>
              <div className="space-y-2">
                {(citationDetail.source_types.formula_based as any).items.map((item: any, index: number) => (
                  <div
                    key={index}
                    className="bg-slate-50 rounded-lg p-4"
                  >
                    <p className="text-sm font-medium text-slate-700 mb-1">{item.formula_name}</p>
                    <p className="text-xs font-mono text-primary-600 bg-primary-50 px-2 py-1 rounded mb-2">
                      {item.formula_expression}
                    </p>
                    <p className="text-xs text-slate-600 leading-relaxed">{item.calc_process}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 来源链路 */}
          {citationDetail.source_chain && citationDetail.source_chain.length > 0 && (
            <div>
              <h4 className="text-sm font-semibold text-slate-700 mb-3 flex items-center gap-2">
                <ChevronRight className="w-4 h-4 text-slate-500 rotate-90" />
                数据溯源链路
              </h4>
              <div className="relative pl-5">
                <div className="absolute left-2 top-2 bottom-2 w-px bg-slate-200" />
                {citationDetail.source_chain.map((node, index) => (
                  <div key={index} className="relative pb-4 last:pb-0">
                    <div className="absolute -left-[13px] top-1 w-3 h-3 rounded-full bg-primary-500 border-2 border-white shadow-sm" />
                    <div className="bg-slate-50 rounded-lg p-3">
                      <p className="text-sm font-medium text-slate-700">{node.description}</p>
                      {node.source_value !== undefined && node.source_value !== null && (
                        <p className="text-xs text-slate-500 mt-1">
                          值：<span className="font-semibold text-slate-700">{node.source_value}</span>
                        </p>
                      )}
                      {node.statement_name && (
                        <p className="text-xs text-slate-400 mt-0.5">
                          来源：{node.statement_name}
                          {node.cell_address && ` · ${node.cell_address}`}
                        </p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 无来源数据时的提示 */}
          {!hasSources && citationDetail.source_chain?.length === 0 && (
            <div className="bg-slate-50 rounded-xl p-6 text-center">
              <FileSearch className="w-10 h-10 text-slate-300 mx-auto mb-2" />
              <p className="text-sm text-slate-500">暂无详细溯源数据</p>
              <p className="text-xs text-slate-400 mt-1">该引用的来源链路尚未完善</p>
            </div>
          )}

          {/* 置信度 */}
          <div className="bg-emerald-50 rounded-xl p-4 border border-emerald-100">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <CheckCircle className="w-4 h-4 text-emerald-500" />
                <span className="text-sm font-medium text-emerald-700">数据置信度</span>
              </div>
              <span className="text-lg font-bold text-emerald-600">
                {((citationDetail.confidence_score || 0) * 100).toFixed(1)}%
              </span>
            </div>
            <div className="mt-2 h-2 bg-emerald-100 rounded-full overflow-hidden">
              <div
                className="h-full bg-emerald-500 rounded-full transition-all duration-500"
                style={{ width: `${(citationDetail.confidence_score || 0) * 100}%` }}
              />
            </div>
          </div>
        </div>
      ) : null}
    </Drawer>
  );
}

export default CitationDrawer;
