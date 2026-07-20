import type { EnterpriseBasicInfo } from '@/types';
import { Building2, Factory, Calendar, Coins } from 'lucide-react';
import Card from '@/components/common/Card';

interface EnterpriseInfoCardProps {
  info: EnterpriseBasicInfo;
  variant?: 'compact' | 'full';
}

function EnterpriseInfoCard({ info, variant = 'full' }: EnterpriseInfoCardProps) {
  const compactItems = [
    { label: '企业名称', value: info.enterprise_name, icon: Building2, fullWidth: true },
    { label: '所属行业', value: info.industry, icon: Factory },
    { label: '报告期间', value: info.report_period, icon: Calendar },
  ];

  const fullItems = [
    { label: '企业名称', value: info.enterprise_name, fullWidth: true },
    { label: '企业类型', value: info.enterprise_type },
    { label: '所属行业', value: info.industry },
    { label: '注册资本', value: info.registered_capital },
    { label: '报告期间', value: info.report_period },
    { label: '货币单位', value: info.currency_unit },
    { label: '报告日期', value: info.report_date, fullWidth: true },
  ];

  const items = variant === 'compact' ? compactItems : fullItems;

  return (
    <Card className="overflow-hidden">
      <div className="bg-gradient-to-r from-emerald-50 to-teal-50 px-5 md:px-6 py-3 md:py-4 border-b border-emerald-100">
        <div className="flex items-center gap-2">
          <Building2 className="w-4 h-4 text-emerald-600" />
          <span className="text-sm font-semibold text-emerald-700">企业基本信息</span>
        </div>
      </div>
      <div className="p-5 md:p-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {items.map((item, index) => {
            const Icon = (item as any).icon;
            return (
              <div
                key={index}
                className={`flex ${
                  (item as any).fullWidth ? 'sm:col-span-2' : ''
                }`}
              >
                <div className="w-28 flex-shrink-0 text-sm text-slate-500 flex items-center gap-1.5">
                  {Icon && <Icon className="w-3.5 h-3.5 text-slate-400" />}
                  {item.label}
                </div>
                <div className="flex-1 text-sm font-medium text-slate-800">
                  {item.value}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </Card>
  );
}

export default EnterpriseInfoCard;
