import { useMemo } from 'react';
import {
  PieChart as RechartsPieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';

interface PieDataPoint {
  name: string;
  value: number;
  color?: string;
}

interface PieChartProps {
  data: PieDataPoint[];
  height?: number;
  title?: string;
  showLegend?: boolean;
}

const DEFAULT_COLORS = [
  '#3b82f6', '#6366f1', '#8b5cf6', '#a855f7',
  '#06b6d4', '#10b981', '#f59e0b', '#ef4444',
];

function PieChart({
  data,
  height = 220,
  title,
  showLegend = true,
}: PieChartProps) {
  // 数据验证和清洗
  const validData = useMemo(() => {
    if (!Array.isArray(data)) return [];
    return data
      .filter((item) => item && typeof item.value === 'number' && !isNaN(item.value) && item.value > 0)
      .map((item) => ({
        name: item.name || '未知',
        value: Number(item.value) || 0,
        color: item.color,
      }));
  }, [data]);

  const total = useMemo(() => {
    return validData.reduce((sum, item) => sum + item.value, 0);
  }, [validData]);

  // 空数据处理
  if (validData.length === 0 || total === 0) {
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
              d="M11 3.055A9.001 9.001 0 1020.945 13H11V3.055z"
            />
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={1.5}
              d="M20.488 9H15V3.512A9.025 9.025 0 0120.488 9z"
            />
          </svg>
          <p className="text-sm text-slate-400">暂无数据</p>
        </div>
      </div>
    );
  }

  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      const item = payload[0].payload as PieDataPoint;
      const percent = total > 0 ? ((item.value / total) * 100).toFixed(1) : '0';
      return (
        <div className="bg-white rounded-lg shadow-lg border border-slate-200 px-3 py-2 text-sm">
          <p className="text-slate-500 text-xs">{item.name}</p>
          <p className="font-semibold text-slate-800">
            {item.value.toLocaleString()}
            <span className="text-slate-400 ml-1">({percent}%)</span>
          </p>
        </div>
      );
    }
    return null;
  };

  const renderLabel = (props: any) => {
    const { cx, cy, midAngle, innerRadius, outerRadius, percent } = props;
    // 数据项较少且占比大于 8% 时才显示百分比标签（移动端提高阈值）
    if (validData.length > 5 || percent < 0.08) return null;

    const RADIAN = Math.PI / 180;
    const radius = innerRadius + (outerRadius - innerRadius) * 0.5;
    const x = cx + radius * Math.cos(-midAngle * RADIAN);
    const y = cy + radius * Math.sin(-midAngle * RADIAN);

    return (
      <text
        x={x}
        y={y}
        fill="#ffffff"
        textAnchor="middle"
        dominantBaseline="middle"
        fontSize={11}
        fontWeight={500}
      >
        {`${(percent * 100).toFixed(0)}%`}
      </text>
    );
  };

  // 自定义图例渲染
  const renderLegend = (props: any) => {
    const { payload } = props;
    if (!payload || payload.length === 0) return null;
    return (
      <div className="flex flex-wrap justify-center gap-x-4 gap-y-1.5 mt-2 px-2">
        {payload.map((entry: any, index: number) => (
          <div key={`legend-${index}`} className="flex items-center gap-1.5">
            <div
              className="w-2.5 h-2.5 rounded-full flex-shrink-0"
              style={{ backgroundColor: entry.color }}
            />
            <span className="text-xs text-slate-500 whitespace-nowrap">
              {entry.value}
            </span>
          </div>
        ))}
      </div>
    );
  };

  // 根据高度计算环形图半径，确保美观
  const outerRadius = Math.min(height / 2 - 30, 75);
  const innerRadius = outerRadius * 0.58;

  return (
    <div className="w-full">
      {title && <p className="text-sm font-medium text-slate-600 mb-2">{title}</p>}
      <div className="w-full" style={{ height: showLegend && validData.length > 3 ? height + 30 : height }}>
        <ResponsiveContainer width="100%" height={height}>
          <RechartsPieChart>
            <Tooltip content={<CustomTooltip />} />
            {showLegend && validData.length > 3 && (
              <Legend
                content={renderLegend}
                verticalAlign="bottom"
                height={36}
              />
            )}
            <Pie
              data={validData}
              cx="50%"
              cy="50%"
              innerRadius={innerRadius}
              outerRadius={outerRadius}
              paddingAngle={2}
              dataKey="value"
              labelLine={false}
              label={validData.length <= 5 ? renderLabel : undefined}
            >
              {validData.map((entry, index) => (
                <Cell
                  key={`cell-${index}`}
                  fill={entry.color || DEFAULT_COLORS[index % DEFAULT_COLORS.length]}
                  stroke="#ffffff"
                  strokeWidth={2}
                />
              ))}
            </Pie>
          </RechartsPieChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export default PieChart;
