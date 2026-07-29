import { useMemo } from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';

interface TrendDataPoint {
  period: string;
  value: number;
  label?: string;
}

interface TrendChartProps {
  data: TrendDataPoint[];
  height?: number;
  color?: string;
  unit?: string;
  title?: string;
}

function TrendChart({ data, height = 200, color = '#3b82f6', unit = '', title }: TrendChartProps) {
  const gradientId = useMemo(() => `trend-gradient-${Math.random().toString(36).slice(2, 8)}`, []);

  // 数据验证和清洗
  const validData = useMemo(() => {
    if (!Array.isArray(data)) return [];
    return data
      .filter((item) => item && item.period && typeof item.value === 'number' && !isNaN(item.value))
      .map((item) => ({
        period: item.period,
        value: Number(item.value) || 0,
        label: item.label,
      }));
  }, [data]);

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
              d="M7 12l3-3 3 3 4-4M8 21l4-4 4 4M3 4h18M4 4h16v12a1 1 0 01-1 1H5a1 1 0 01-1-1V4z"
            />
          </svg>
          <p className="text-sm text-slate-400">暂无趋势数据</p>
        </div>
      </div>
    );
  }

  const values = validData.map((d) => d.value);
  const maxVal = Math.max(...values);
  const minVal = Math.min(...values);
  // 处理所有值相同的情况
  const range = maxVal - minVal;
  const yMin = range === 0 ? minVal * 0.9 : minVal - range * 0.1;
  const yMax = range === 0 ? maxVal * 1.1 : maxVal + range * 0.1;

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

  // 根据数据量决定X轴显示间隔
  const xAxisInterval = useMemo(() => {
    if (validData.length <= 6) return 0;
    if (validData.length <= 12) return 'preserveStartEnd';
    return Math.floor(validData.length / 6);
  }, [validData.length]);

  return (
    <div className="w-full">
      {title && <p className="text-sm font-medium text-slate-600 mb-2">{title}</p>}
      <ResponsiveContainer width="100%" height={height}>
        <AreaChart data={validData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor={color} stopOpacity={0.3} />
              <stop offset="95%" stopColor={color} stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
          <XAxis
            dataKey="period"
            tick={{ fontSize: 11, fill: '#94a3b8' }}
            tickLine={false}
            axisLine={{ stroke: '#e2e8f0' }}
            interval={xAxisInterval}
          />
          <YAxis
            tick={{ fontSize: 11, fill: '#94a3b8' }}
            tickLine={false}
            axisLine={false}
            domain={[yMin, yMax]}
            tickFormatter={(v) => {
              if (v >= 100000000) return (v / 100000000).toFixed(1) + '亿';
              if (v >= 10000) return (v / 10000).toFixed(1) + '万';
              if (v >= 1000) return (v / 1000).toFixed(1) + 'k';
              return v.toFixed(0);
            }}
            width={45}
          />
          <Tooltip content={<CustomTooltip />} />
          <Area
            type="monotone"
            dataKey="value"
            stroke={color}
            strokeWidth={2}
            fill={`url(#${gradientId})`}
            dot={{ r: validData.length <= 12 ? 3 : 0, fill: color, strokeWidth: 0 }}
            activeDot={{ r: 5, fill: color, stroke: '#fff', strokeWidth: 2 }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export default TrendChart;
