import { useRef, useState, useCallback } from 'react';
import ReactECharts from 'echarts-for-react';
import type { EChartsOption, ECharts } from 'echarts';
import { BarChart3, LineChart, PieChart, Download, Maximize2, Minimize2, RefreshCw, ZoomIn, ZoomOut } from 'lucide-react';
import clsx from 'clsx';

export type ChartType = 'bar' | 'line' | 'pie' | 'area';

export interface ChartDataPoint {
  name: string;
  value: number;
  [key: string]: any;
}

export interface InteractiveChartProps {
  data: ChartDataPoint[];
  type?: ChartType;
  title?: string;
  subtitle?: string;
  height?: number | string;
  xAxisName?: string;
  yAxisName?: string;
  unit?: string;
  color?: string;
  showLegend?: boolean;
  showToolbox?: boolean;
  showDataZoom?: boolean;
  allowTypeSwitch?: boolean;
  allowFullscreen?: boolean;
  onDataClick?: (params: any) => void;
  seriesName?: string;
}

const DEFAULT_COLORS = [
  '#3b82f6', '#6366f1', '#8b5cf6', '#a855f7',
  '#06b6d4', '#10b981', '#f59e0b', '#ef4444',
];

function InteractiveChart({
  data,
  type = 'bar',
  title,
  subtitle,
  height = 320,
  xAxisName,
  yAxisName,
  unit = '',
  color = '#3b82f6',
  showLegend = true,
  showToolbox = true,
  showDataZoom = true,
  allowTypeSwitch = true,
  allowFullscreen = true,
  onDataClick,
  seriesName = '数值',
}: InteractiveChartProps) {
  const chartRef = useRef<ReactECharts>(null);
  const [chartType, setChartType] = useState<ChartType>(type);
  const [isFullscreen, setIsFullscreen] = useState(false);

  const validData = data?.filter(item => item && typeof item.value === 'number' && !isNaN(item.value)) || [];

  const getOption = useCallback((): EChartsOption => {
    const baseOption: EChartsOption = {
      title: title ? {
        text: title,
        subtext: subtitle,
        left: 'center',
        top: 0,
        textStyle: {
          fontSize: 14,
          fontWeight: 600,
          color: '#334155',
        },
        subtextStyle: {
          fontSize: 12,
          color: '#94a3b8',
        },
      } : undefined,
      tooltip: {
        trigger: chartType === 'pie' ? 'item' : 'axis',
        backgroundColor: 'rgba(255, 255, 255, 0.95)',
        borderColor: '#e2e8f0',
        borderWidth: 1,
        textStyle: {
          color: '#334155',
          fontSize: 12,
        },
        formatter: (params: any) => {
          if (Array.isArray(params)) {
            const items = params.map((p: any) => {
              const val = typeof p.value === 'number'
                ? p.value.toLocaleString() + (unit ? ' ' + unit : '')
                : p.value;
              return `<div style="display:flex;align-items:center;gap:8px;margin:4px 0;">
                <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${p.color};"></span>
                <span style="color:#64748b;">${p.seriesName || p.name}:</span>
                <span style="font-weight:600;color:#1e293b;">${val}</span>
              </div>`;
            }).join('');
            return `<div style="font-weight:500;margin-bottom:4px;color:#1e293b;">${params[0].name}</div>${items}`;
          }
          const val = typeof params.value === 'number'
            ? params.value.toLocaleString() + (unit ? ' ' + unit : '')
            : params.value;
          return `<div style="font-weight:500;margin-bottom:4px;color:#1e293b;">${params.name}</div>
            <div style="display:flex;align-items:center;gap:8px;">
              <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${params.color};"></span>
              <span style="font-weight:600;color:#1e293b;">${val}</span>
            </div>`;
        },
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: showDataZoom ? 60 : 10,
        top: title ? 50 : 20,
        containLabel: true,
      },
    };

    if (chartType === 'pie') {
      return {
        ...baseOption,
        legend: showLegend ? {
          orient: 'horizontal',
          bottom: showDataZoom ? 40 : 5,
          type: 'scroll',
          textStyle: { fontSize: 11, color: '#64748b' },
        } : undefined,
        dataZoom: undefined,
        series: [{
          name: seriesName,
          type: 'pie',
          radius: ['30%', '60%'],
          center: ['50%', '45%'],
          avoidLabelOverlap: true,
          itemStyle: {
            borderRadius: 6,
            borderColor: '#fff',
            borderWidth: 2,
          },
          label: {
            show: true,
            formatter: '{b}: {d}%',
            fontSize: 11,
            color: '#64748b',
          },
          emphasis: {
            label: { show: true, fontSize: 13, fontWeight: 'bold' },
            itemStyle: {
              shadowBlur: 10,
              shadowOffsetX: 0,
              shadowColor: 'rgba(0, 0, 0, 0.2)',
            },
          },
          data: validData.map((d, i) => ({
            name: d.name,
            value: d.value,
            itemStyle: { color: d.color || DEFAULT_COLORS[i % DEFAULT_COLORS.length] },
          })),
        }],
      };
    }

    const isArea = chartType === 'area';
    const isLine = chartType === 'line' || isArea;

    return {
      ...baseOption,
      xAxis: {
        type: 'category',
        data: validData.map(d => d.name),
        axisLabel: {
          fontSize: 11,
          color: '#94a3b8',
          rotate: validData.length > 8 ? 20 : 0,
          interval: validData.length > 10 ? 'auto' : 0,
        },
        axisLine: { lineStyle: { color: '#e2e8f0' } },
        axisTick: { show: false },
        name: xAxisName,
        nameTextStyle: { fontSize: 11, color: '#94a3b8' },
      },
      yAxis: {
        type: 'value',
        axisLabel: {
          fontSize: 11,
          color: '#94a3b8',
          formatter: (value: number) => {
            if (value >= 100000000) return (value / 100000000).toFixed(1) + '亿';
            if (value >= 10000) return (value / 10000).toFixed(1) + '万';
            if (value >= 1000) return (value / 1000).toFixed(1) + 'k';
            return value.toLocaleString();
          },
        },
        splitLine: { lineStyle: { color: '#f1f5f9', type: 'dashed' } },
        axisLine: { show: false },
        axisTick: { show: false },
        name: yAxisName,
        nameTextStyle: { fontSize: 11, color: '#94a3b8' },
      },
      dataZoom: showDataZoom ? [
        {
          type: 'slider',
          show: true,
          xAxisIndex: [0],
          start: 0,
          end: 100,
          height: 20,
          bottom: 5,
          borderColor: '#e2e8f0',
          fillerColor: 'rgba(59, 130, 246, 0.1)',
          handleStyle: { color: '#3b82f6' },
          textStyle: { fontSize: 10, color: '#94a3b8' },
        },
        {
          type: 'inside',
          xAxisIndex: [0],
          start: 0,
          end: 100,
          zoomOnMouseWheel: true,
          moveOnMouseMove: true,
        },
      ] : undefined,
      series: [{
        name: seriesName,
        type: chartType === 'area' ? 'line' : chartType,
        data: validData.map(d => d.value),
        smooth: isLine,
        areaStyle: isArea ? {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: color + '40' },
              { offset: 1, color: color + '05' },
            ],
          },
        } : undefined,
        itemStyle: {
          color: color,
          borderRadius: chartType === 'bar' ? [4, 4, 0, 0] : undefined,
        },
        lineStyle: isLine ? { width: 2, color } : undefined,
        symbol: isLine ? 'circle' : undefined,
        symbolSize: isLine ? 6 : undefined,
        barMaxWidth: 40,
        label: {
          show: validData.length <= 10,
          position: chartType === 'bar' ? 'top' : 'top',
          fontSize: 10,
          color: '#64748b',
          formatter: (params: any) => {
            const val = params.value;
            if (typeof val !== 'number') return '';
            if (val >= 10000) return (val / 10000).toFixed(1) + 'w';
            return val.toLocaleString();
          },
        },
        emphasis: {
          focus: 'series',
          itemStyle: {
            shadowBlur: 10,
            shadowColor: 'rgba(0, 0, 0, 0.2)',
          },
        },
      }],
    };
  }, [validData, chartType, title, subtitle, unit, color, xAxisName, yAxisName, showLegend, showDataZoom, seriesName]);

  const handleChartClick = (params: any) => {
    onDataClick?.(params);
  };

  const handleTypeChange = (newType: ChartType) => {
    setChartType(newType);
  };

  const handleExport = () => {
    const chartInstance = chartRef.current?.getEchartsInstance() as ECharts;
    if (!chartInstance) return;
    const url = chartInstance.getDataURL({
      type: 'png',
      pixelRatio: 2,
      backgroundColor: '#fff',
    });
    const link = document.createElement('a');
    link.download = `${title || 'chart'}.png`;
    link.href = url;
    link.click();
  };

  const handleRefresh = () => {
    const chartInstance = chartRef.current?.getEchartsInstance() as ECharts;
    chartInstance?.dispatchAction({ type: 'dataZoom', start: 0, end: 100 });
  };

  const handleZoom = (direction: 'in' | 'out') => {
    const chartInstance = chartRef.current?.getEchartsInstance() as ECharts;
    if (!chartInstance) return;
    const option = chartInstance.getOption();
    const dataZoom = (option as any).dataZoom?.[0];
    if (!dataZoom) return;
    const range = dataZoom.end - dataZoom.start;
    const delta = direction === 'in' ? range * 0.1 : -range * 0.1;
    const newStart = Math.max(0, dataZoom.start + delta);
    const newEnd = Math.min(100, dataZoom.end - delta);
    chartInstance.dispatchAction({ type: 'dataZoom', start: newStart, end: newEnd });
  };

  const toggleFullscreen = () => {
    setIsFullscreen(!isFullscreen);
  };

  if (validData.length === 0) {
    return (
      <div className="w-full bg-white rounded-lg border border-slate-200">
        {title && <div className="px-4 py-3 border-b border-slate-100"><p className="text-sm font-medium text-slate-600">{title}</p></div>}
        <div
          className="w-full flex flex-col items-center justify-center bg-slate-50/50"
          style={{ height: typeof height === 'number' ? height : height }}
        >
          <BarChart3 className="w-10 h-10 text-slate-300 mb-2" />
          <p className="text-sm text-slate-400">暂无数据</p>
        </div>
      </div>
    );
  }

  return (
    <div className={clsx(
      'bg-white rounded-lg border border-slate-200 overflow-hidden transition-all duration-300',
      isFullscreen && 'fixed inset-4 z-50 shadow-2xl'
    )}>
      {/* Toolbar */}
      {showToolbox && (
        <div className="flex items-center justify-between px-4 py-2 border-b border-slate-100 bg-slate-50/50">
          <div className="flex items-center gap-1">
            {allowTypeSwitch && (
              <div className="flex items-center bg-white rounded-md border border-slate-200 p-0.5">
                <button
                  onClick={() => handleTypeChange('bar')}
                  className={clsx(
                    'p-1.5 rounded text-xs transition-colors',
                    chartType === 'bar' ? 'bg-primary-50 text-primary-600' : 'text-slate-400 hover:text-slate-600'
                  )}
                  title="柱状图"
                >
                  <BarChart3 className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => handleTypeChange('line')}
                  className={clsx(
                    'p-1.5 rounded text-xs transition-colors',
                    chartType === 'line' ? 'bg-primary-50 text-primary-600' : 'text-slate-400 hover:text-slate-600'
                  )}
                  title="折线图"
                >
                  <LineChart className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => handleTypeChange('area')}
                  className={clsx(
                    'p-1.5 rounded text-xs transition-colors',
                    chartType === 'area' ? 'bg-primary-50 text-primary-600' : 'text-slate-400 hover:text-slate-600'
                  )}
                  title="面积图"
                >
                  <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M3 17l6-6 4 4 8-8" />
                    <path d="M3 21h18" strokeOpacity="0.3" />
                    <path d="M3 17v4h18v-4" fill="currentColor" fillOpacity="0.2" stroke="none" />
                  </svg>
                </button>
                <button
                  onClick={() => handleTypeChange('pie')}
                  className={clsx(
                    'p-1.5 rounded text-xs transition-colors',
                    chartType === 'pie' ? 'bg-primary-50 text-primary-600' : 'text-slate-400 hover:text-slate-600'
                  )}
                  title="饼图"
                >
                  <PieChart className="w-3.5 h-3.5" />
                </button>
              </div>
            )}
          </div>
          <div className="flex items-center gap-1">
            {showDataZoom && chartType !== 'pie' && (
              <>
                <button
                  onClick={() => handleZoom('out')}
                  className="p-1.5 rounded text-slate-400 hover:text-slate-600 hover:bg-white transition-colors"
                  title="缩小"
                >
                  <ZoomOut className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => handleZoom('in')}
                  className="p-1.5 rounded text-slate-400 hover:text-slate-600 hover:bg-white transition-colors"
                  title="放大"
                >
                  <ZoomIn className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={handleRefresh}
                  className="p-1.5 rounded text-slate-400 hover:text-slate-600 hover:bg-white transition-colors"
                  title="重置视图"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                </button>
              </>
            )}
            <button
              onClick={handleExport}
              className="p-1.5 rounded text-slate-400 hover:text-slate-600 hover:bg-white transition-colors"
              title="导出图片"
            >
              <Download className="w-3.5 h-3.5" />
            </button>
            {allowFullscreen && (
              <button
                onClick={toggleFullscreen}
                className="p-1.5 rounded text-slate-400 hover:text-slate-600 hover:bg-white transition-colors"
                title={isFullscreen ? '退出全屏' : '全屏查看'}
              >
                {isFullscreen ? <Minimize2 className="w-3.5 h-3.5" /> : <Maximize2 className="w-3.5 h-3.5" />}
              </button>
            )}
          </div>
        </div>
      )}

      {/* Chart */}
      <div style={{ height: isFullscreen ? 'calc(100% - 45px)' : height, width: '100%' }}>
        <ReactECharts
          ref={chartRef}
          option={getOption()}
          style={{ height: '100%', width: '100%' }}
          notMerge={true}
          lazyUpdate={true}
          onEvents={{
            click: handleChartClick,
          }}
        />
      </div>

      {/* Fullscreen overlay */}
      {isFullscreen && (
        <div
          className="fixed inset-0 bg-black/50 z-40"
          onClick={toggleFullscreen}
        />
      )}
    </div>
  );
}

export default InteractiveChart;
