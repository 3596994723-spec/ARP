export interface TourStep {
  id: string;
  title: string;
  description: string;
  targetSelector: string;
  position: 'top' | 'bottom' | 'left' | 'right';
}

export const tourSteps: TourStep[] = [
  {
    id: 'upload',
    title: '上传财务报表',
    description: '点击或拖拽上传您的Excel/CSV/PDF格式财务报表，系统将自动解析并开始分析。',
    targetSelector: '[data-onboarding="upload-zone"]',
    position: 'bottom',
  },
  {
    id: 'dashboard',
    title: '指标看板',
    description: '指标看板直观展示32项财务指标的健康状态，红色异常指标一眼可见。',
    targetSelector: '[data-onboarding="nav-dashboard"]',
    position: 'right',
  },
  {
    id: 'reports',
    title: '查看分析报告',
    description: '分析完成后，点击"查看报告"即可浏览包含盈利、偿债、营运等多维度的专业财务分析报告。',
    targetSelector: '[data-onboarding="nav-reports"]',
    position: 'right',
  },
  {
    id: 'chat',
    title: '智能对话',
    description: '有任何疑问？点击右上角智能对话，AI助手可以基于您的数据回答问题、做深度分析。',
    targetSelector: '[data-onboarding="nav-chat"]',
    position: 'bottom',
  },
];
