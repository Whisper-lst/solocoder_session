import React, { useMemo } from 'react';
import ReactECharts from 'echarts-for-react';
import type { TimeSeries } from '@/types';

interface GaugeChartProps {
  data: TimeSeries[];
  title?: string;
  height?: number;
  min?: number;
  max?: number;
  unit?: string;
}

export const GaugeChart: React.FC<GaugeChartProps> = ({
  data,
  title,
  height = 250,
  min = 0,
  max = 100,
  unit = '',
}) => {
  const value = useMemo(() => {
    if (data.length === 0 || data[0].values.length === 0) return 0;
    const val = data[0].values[data[0].values.length - 1].value;
    return Math.min(Math.max(val, min), max);
  }, [data, min, max]);

  const option = useMemo(() => {
    const percentage = ((value - min) / (max - min)) * 100;
    return {
      series: [
        {
          type: 'gauge',
          startAngle: 180,
          endAngle: 0,
          min: min,
          max: max,
          splitNumber: 5,
          itemStyle: {
            color: {
              type: 'linear',
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: '#91cc75' },
                { offset: 0.7, color: '#fac858' },
                { offset: 1, color: '#ee6666' },
              ],
            },
          },
          progress: {
            show: true,
            width: 30,
          },
          pointer: {
            show: true,
            length: '60%',
            width: 8,
          },
          axisLine: {
            lineStyle: {
              width: 30,
              color: [[1, '#e6e6e6']],
            },
          },
          axisTick: {
            show: false,
          },
          splitLine: {
            length: 12,
            lineStyle: {
              width: 2,
              color: '#999',
            },
          },
          axisLabel: {
            distance: 25,
            color: '#666',
            fontSize: 12,
          },
          title: {
            show: !!title,
            text: title || '',
            fontSize: 14,
            color: '#666',
          },
          detail: {
            valueAnimation: true,
            formatter: `{value}${unit}`,
            color: '#333',
            fontSize: 24,
            fontWeight: 'bold',
          },
          data: [
            {
              value: value,
              name: title || '',
            },
          ],
        },
      ],
    };
  }, [value, title, min, max, unit]);

  return <ReactECharts option={option} style={{ height }} />;
};
