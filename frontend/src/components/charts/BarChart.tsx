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
  const isHorizontal = layout === 'horizontal';

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-white rounded-lg shadow-lg border border-slate-200 px-3 py-2 text-sm">
          <p className="text-slate-500 text-xs">{label}</p>
          <p className="font-semibold text-slate-800">
            {payload[0].value.toLocaleString()} {unit}
          </p>
        </div>
      );
    }
    return null;
  };

  const renderBarLabel = (props: any) => {
    const { x, y, width, height: barHeight, value } = props;
    if (!showValue) return null;
    if (isHorizontal) {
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

  return (
    <div className="w-full">
      {title && <p className="text-sm font-medium text-slate-600 mb-2">{title}</p>}
      <ResponsiveContainer width="100%" height={height}>
        <RechartsBarChart
          data={data}
          layout={layout}
          margin={isHorizontal ? { top: 5, right: 30, left: 0, bottom: 5 } : { top: 20, right: 5, left: 0, bottom: 5 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
          {isHorizontal ? (
            <>
              <XAxis
                type="number"
                tick={{ fontSize: 11, fill: '#94a3b8' }}
                tickLine={false}
                axisLine={{ stroke: '#e2e8f0' }}
              />
              <YAxis
                type="category"
                dataKey="name"
                tick={{ fontSize: 11, fill: '#64748b' }}
                tickLine={false}
                axisLine={false}
                width={80}
              />
            </>
          ) : (
            <>
              <XAxis
                dataKey="name"
                tick={{ fontSize: 11, fill: '#94a3b8' }}
                tickLine={false}
                axisLine={{ stroke: '#e2e8f0' }}
              />
              <YAxis
                tick={{ fontSize: 11, fill: '#94a3b8' }}
                tickLine={false}
                axisLine={false}
              />
            </>
          )}
          <Tooltip content={<CustomTooltip />} />
          <Bar
            dataKey="value"
            radius={[4, 4, 0, 0]}
            label={renderBarLabel}
            barSize={isHorizontal ? 20 : 32}
          >
            {data.map((entry, index) => (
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