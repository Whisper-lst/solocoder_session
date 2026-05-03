import React, { useMemo } from 'react';
import ReactECharts from 'echarts-for-react';
import type { TimeSeries } from '@/types';

interface TimeSeriesChartProps {
  data: TimeSeries[];
  title?: string;
  height?: number;
  showLegend?: boolean;
}

export const TimeSeriesChart: React.FC<TimeSeriesChartProps> = ({
  data,
  title,
  height = 300,
  showLegend = true,
}) => {
  const option = useMemo(() => {
    const series = data.map((ts) => {
      const values = ts.values.map((v) => [v.timestamp, v.value]);
      return {
        name: ts.name,
        type: 'line',
        smooth: true,
        data: values,
        areaStyle: ts.labels && Object.keys(ts.labels).length > 0 ? undefined : { opacity: 0.1 },
        encode: {
          x: 0,
          y: 1,
        },
      };
    });

    return {
      title: title ? { text: title, left: 'center' } : undefined,
      tooltip: {
        trigger: 'axis',
        formatter: (params: unknown[]) => {
          if (!Array.isArray(params) || params.length === 0) return '';
          const time = params[0].axisValue as string;
          let result = `<div>${time}</div>`;
          params.forEach((p: { seriesName: string; value: number[] }) => {
            result += `<div>${p.seriesName}: ${p.value[1]}</div>`;
          });
          return result;
        },
      },
      legend: showLegend && series.length > 1 ? { data: data.map((ts) => ts.name) } : undefined,
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        containLabel: true,
      },
      xAxis: {
        type: 'time',
        boundaryGap: false,
      },
      yAxis: {
        type: 'value',
      },
      series,
    };
  }, [data, title, showLegend]);

  return <ReactECharts option={option} style={{ height }} />;
};
