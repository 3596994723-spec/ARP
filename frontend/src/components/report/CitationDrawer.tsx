import { X, FileText, Link2, CheckCircle, FileSearch, ChevronRight } from 'lucide-react';
import Drawer from '@/components/common/Drawer';
import { useReportStore } from '@/stores/useReportStore';
import Badge from '@/components/common/Badge';

function CitationDrawer() {
  const { citationDetail, citationDrawerOpen, closeCitationDrawer } = useReportStore();

  if (!citationDetail) return null;

  return (
    <Drawer
      open={citationDrawerOpen}
      onClose={closeCitationDrawer}
      title={`引用来源 ${citationDetail.citation_no}`}
      size="lg"
    >
      <div className="space-y-5">
        {/* 引用目标 */}
        <div className="bg-primary-50 rounded-xl p-4 border border-primary-100">
          <div className="flex items-center gap-2 mb-2">
            <Link2 className="w-4 h-4 text-primary-500" />
            <span className="text-sm font-medium text-primary-700">引用目标</span>
          </div>
          <p className="text-base font-semibold text-slate-900">{citationDetail.target_display}</p>
        </div>

        {/* 来源类型 */}
        <div>
          <h4 className="text-sm font-semibold text-slate-700 mb-3 flex items-center gap-2">
            <FileSearch className="w-4 h-4 text-slate-500" />
            来源类型
          </h4>
          <div className="grid grid-cols-2 gap-2">
            {Object.entries(citationDetail.source_types).map(([type, data]) => (
              <div key={type} className="bg-slate-50 rounded-lg p-3">
                <p className="text-xs text-slate-500 mb-1">
                  {type === 'parsed_value' && '解析值'}
                  {type === 'calculated_value' && '计算值'}
                  {type === 'llm_extracted' && 'LLM提取'}
                  {type === 'formula_based' && '公式推导'}
                </p>
                <p className="text-sm font-semibold text-slate-800">{(data as any).count} 条</p>
              </div>
            ))}
          </div>
        </div>

        {/* 解析值来源 */}
        {citationDetail.source_types.parsed_value && (
          <div>
            <h4 className="text-sm font-semibold text-slate-700 mb-3 flex items-center gap-2">
              <FileText className="w-4 h-4 text-slate-500" />
              解析值来源
            </h4>
            <div className="space-y-2">
              {(citationDetail.source_types.parsed_value as any).items.map((item: any, index: number) => (
                <div
                  key={index}
                  className="flex items-center justify-between p-3 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors cursor-pointer"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded bg-white border border-slate-200 flex items-center justify-center">
                      <FileText className="w-4 h-4 text-slate-500" />
                    </div>
                    <div>
                      <p className="text-sm font-medium text-slate-700">{item.statement_name}</p>
                      <p className="text-xs text-slate-500">{item.item_name}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-sm font-semibold text-slate-900">{item.raw_value}</span>
                    <ChevronRight className="w-4 h-4 text-slate-300" />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 计算过程 */}
        {citationDetail.source_types.calculated_value && (
          <div>
            <h4 className="text-sm font-semibold text-slate-700 mb-3 flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-slate-500" />
              计算过程
            </h4>
            <div className="bg-slate-900 rounded-lg p-4 font-mono text-sm">
              {(citationDetail.source_types.calculated_value as any).items.map((item: any, index: number) => (
                <div key={index} className="text-slate-300 space-y-1">
                  <p className="text-slate-400 text-xs">公式</p>
                  <p className="text-primary-300">{item.formula}</p>
                  {item.calc_process && (
                    <>
                      <p className="text-slate-400 text-xs mt-2">计算过程</p>
                      <p className="text-emerald-300">{item.calc_process}</p>
                    </>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 置信度 */}
        <div className="bg-emerald-50 rounded-xl p-4 border border-emerald-100">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-emerald-500" />
              <span className="text-sm font-medium text-emerald-700">置信度</span>
            </div>
            <span className="text-lg font-bold text-emerald-600">
              {(citationDetail.confidence_score * 100).toFixed(1)}%
            </span>
          </div>
          <div className="mt-2 h-2 bg-emerald-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-emerald-500 rounded-full"
              style={{ width: `${citationDetail.confidence_score * 100}%` }}
            />
          </div>
        </div>
      </div>
    </Drawer>
  );
}

export default CitationDrawer;
