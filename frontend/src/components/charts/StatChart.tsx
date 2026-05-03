import React, { useMemo } from 'react';
import ReactECharts from 'echarts-for-react';
import type { TimeSeries } from '@/types';

interface StatChartProps {
  data: TimeSeries[];
  title?: string;
  height?: number;
  unit?: string;
  decimals?: number;
}

export const StatChart: React.FC<StatChartProps> = ({
  data,
  title,
  height = 150,
  unit = '',
  decimals = 2,
}) => {
  const value = useMemo(() => {
    if (data.length === 0 || data[0].values.length === 0) return 0;
    return data[0].values[data[0].values.length - 1].value;
  }, [data]);

  const option = useMemo(() => {
    const displayValue = Number(value.toFixed(decimals));
    return {
      series: [
        {
          type: 'gauge',
          startAngle: 90,
          endAngle: -270,
          pointer: {
            show: false,
          },
          progress: {
            show: true,
            overlap: false,
            roundCap: true,
            clip: false,
            itemStyle: {
              color: {
                type: 'linear',
                x: 0,
                y: 0,
                x2: 1,
                y2: 0,
                colorStops: [
                  { offset: 0, color: '#5470c6' },
                  { offset: 1, color: '#91cc75' },
                ],
              },
            },
          },
          axisLine: {
            lineStyle: {
              width: 40,
              color: [[1, '#e6e6e6']],
            },
          },
          splitLine: {
            show: false,
          },
          axisTick: {
            show: false,
          },
          axisLabel: {
            show: false,
          },
          title: {
            show: !!title,
            text: title || '',
            fontSize: 14,
            color: '#666',
            offsetCenter: [0, '20%'],
          },
          detail: {
            valueAnimation: true,
            fontSize: 32,
            fontWeight: 'bold',
            offsetCenter: [0, '0%'],
            formatter: `${displayValue}${unit}`,
          },
          data: [
            {
              value: 0,
            },
          ],
        },
      ],
    };
  }, [value, title, unit, decimals]);

  return <ReactECharts option={option} style={{ height }} />;
};
