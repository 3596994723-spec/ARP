import { useMemo } from 'react';
import {
  BarChart as RechartsBarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts';

interface BarDataPoint {
  name: string;
  value: number;
  color?: string;
}

interface BarChartProps {
  data: BarDataPoint[];
  height?: number;
  layout?: 'horizontal' | 'vertical';
  color?: string;
  title?: string;
  unit?: string;
  showValue?: boolean;
}

const DEFAULT_COLORS = [
  '#3b82f6', '#6366f1', '#8b5cf6', '#a855f7',
  '#06b6d4', '#10b981', '#f59e0b', '#ef4444',
];

function BarChart({
  data,
  height = 220,
  layout = 'horizontal',
  color = '#3b82f6',
  title,
  unit = '',
  showValue = true,
}: BarChartProps) {
  const isHorizontal = layout === 'vertical';

  // 数据验证和清洗
  const validData = useMemo(() => {
    if (!Array.isArray(data)) return [];
    return data
      .filter((item) => item && typeof item.value === 'number' && !isNaN(item.value))
      .map((item) => ({
        name: item.name || '未知',
        value: Number(item.value) || 0,
        color: item.color,
      }));
  }, [data]);

  // 计算动态的Y轴宽度（根据最长标签）
  const yAxisWidth = useMemo(() => {
    if (!isHorizontal) return 60;
    const maxLen = Math.max(...validData.map((d) => d.name.length), 0);
    // 中文字符大约11px宽度
    const calculatedWidth = Math.min(Math.max(maxLen * 12 + 10, 60), 120);
    return calculatedWidth;
  }, [validData, isHorizontal]);

  // 空数据处理
  if (validData.length === 0) {
    return (
      <div className="w-full">
        {title && <p className="text-sm font-medium text-slate-600 mb-2">{title}</p>}
        <div
          className="w-full flex flex-col items-center justify-center bg-slate-50 rounded-lg border border-slate-100"
          style={{ height }}
        >
          <svg
            className="w-10 h-10 text-slate-300 mb-2"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={1.5}
              d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
            />
          </svg>
          <p className="text-sm text-slate-400">暂无数据</p>
        </div>
      </div>
    );
  }

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      const value = payload[0].value;
      return (
        <div className="bg-white rounded-lg shadow-lg border border-slate-200 px-3 py-2 text-sm">
          <p className="text-slate-500 text-xs">{label}</p>
          <p className="font-semibold text-slate-800">
            {typeof value === 'number' ? value.toLocaleString() : value} {unit}
          </p>
        </div>
      );
    }
    return null;
  };

  const renderBarLabel = (props: any) => {
    const { x, y, width, height: barHeight, value } = props;
    if (!showValue) return null;
    if (typeof value !== 'number' || isNaN(value)) return null;

    if (isHorizontal) {
      // 横向柱状图：标签在柱子右侧
      return (
        <text
          x={x + width + 6}
          y={y + barHeight / 2}
          fill="#64748b"
          textAnchor="start"
          dominantBaseline="middle"
          fontSize={11}
        >
          {value.toLocaleString()}
        </text>
      );
    }
    // 纵向柱状图：标签在柱子顶部
    return (
      <text
        x={x + width / 2}
        y={y - 6}
        fill="#64748b"
        textAnchor="middle"
        fontSize={11}
      >
        {value.toLocaleString()}
      </text>
    );
  };

  // 动态计算柱子宽度
  const barSize = useMemo(() => {
    if (isHorizontal) {
      return Math.min(24, Math.max(12, (height - 60) / validData.length - 8));
    }
    return Math.min(32, Math.max(20, 280 / validData.length - 8));
  }, [isHorizontal, height, validData.length]);

  return (
    <div className="w-full">
      {title && <p className="text-sm font-medium text-slate-600 mb-2">{title}</p>}
      <ResponsiveContainer width="100%" height={height}>
        <RechartsBarChart
          data={validData}
          layout={layout}
          margin={isHorizontal
            ? { top: 5, right: 40, left: 0, bottom: 5 }
            : { top: 20, right: 5, left: 0, bottom: 5 }
          }
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
          {isHorizontal ? (
            <>
              <XAxis
                type="number"
                tick={{ fontSize: 11, fill: '#94a3b8' }}
                tickLine={false}
                axisLine={{ stroke: '#e2e8f0' }}
                tickFormatter={(v) => {
                  if (v >= 10000) return (v / 10000).toFixed(1) + '万';
                  if (v >= 1000) return (v / 1000).toFixed(1) + 'k';
                  return v.toLocaleString();
                }}
              />
              <YAxis
                type="category"
                dataKey="name"
                tick={{ fontSize: 11, fill: '#64748b' }}
                tickLine={false}
                axisLine={false}
                width={yAxisWidth}
              />
            </>
          ) : (
            <>
              <XAxis
                dataKey="name"
                tick={{ fontSize: 11, fill: '#94a3b8' }}
                tickLine={false}
                axisLine={{ stroke: '#e2e8f0' }}
                interval={validData.length > 6 ? 'preserveStartEnd' : 0}
                angle={validData.length > 6 ? -20 : 0}
                textAnchor={validData.length > 6 ? 'end' : 'middle'}
                height={validData.length > 6 ? 50 : 30}
              />
              <YAxis
                tick={{ fontSize: 11, fill: '#94a3b8' }}
                tickLine={false}
                axisLine={false}
                tickFormatter={(v) => {
                  if (v >= 10000) return (v / 10000).toFixed(1) + '万';
                  if (v >= 1000) return (v / 1000).toFixed(1) + 'k';
                  return v.toLocaleString();
                }}
              />
            </>
          )}
          <Tooltip content={<CustomTooltip />} />
          <Bar
            dataKey="value"
            radius={isHorizontal ? [0, 4, 4, 0] : [4, 4, 0, 0]}
            label={renderBarLabel}
            barSize={barSize}
          >
            {validData.map((entry, index) => (
              <Cell
                key={`cell-${index}`}
                fill={entry.color || color || DEFAULT_COLORS[index % DEFAULT_COLORS.length]}
              />
            ))}
          </Bar>
        </RechartsBarChart>
      </ResponsiveContainer>
    </div>
  );
}

export default BarChart;
