import React, { useMemo } from 'react';
import { Table as AntTable } from 'antd';
import type { ColumnsType } from 'antd/es/table';
import type { TimeSeries } from '@/types';
import dayjs from 'dayjs';

interface DataTableProps {
  data: TimeSeries[];
  title?: string;
  maxRows?: number;
}

interface TableRow {
  key: string;
  timestamp: string;
  metric: string;
  value: number;
  labels?: string;
}

export const DataTable: React.FC<DataTableProps> = ({
  data,
  title,
  maxRows = 100,
}) => {
  const tableData: TableRow[] = useMemo(() => {
    const rows: TableRow[] = [];
    
    data.forEach((ts, seriesIndex) => {
      const labelsStr = Object.entries(ts.labels)
        .map(([k, v]) => `${k}=${v}`)
        .join(', ');

      ts.values.slice(-maxRows).forEach((point, pointIndex) => {
        rows.push({
          key: `${seriesIndex}-${pointIndex}`,
          timestamp: dayjs(point.timestamp).format('YYYY-MM-DD HH:mm:ss'),
          metric: ts.name,
          value: point.value,
          labels: labelsStr || undefined,
        });
      });
    });

    return rows.sort(
      (a, b) => dayjs(b.timestamp).valueOf() - dayjs(a.timestamp).valueOf()
    );
  }, [data, maxRows]);

  const columns: ColumnsType<TableRow> = [
    {
      title: '时间',
      dataIndex: 'timestamp',
      key: 'timestamp',
      width: 180,
    },
    {
      title: '指标',
      dataIndex: 'metric',
      key: 'metric',
    },
    {
      title: '值',
      dataIndex: 'value',
      key: 'value',
      width: 120,
      render: (value: number) => value.toFixed(2),
    },
    ...(tableData.some((row) => row.labels)
      ? [
          {
            title: '标签',
            dataIndex: 'labels',
            key: 'labels',
          },
        ]
      : []),
  ];

  return (
    <div>
      {title && <h4 style={{ marginBottom: 16 }}>{title}</h4>}
      <AntTable
        columns={columns}
        dataSource={tableData}
        size="small"
        pagination={{
          pageSize: 20,
          showSizeChanger: true,
          showTotal: (total) => `共 ${total} 条数据`,
        }}
        scroll={{ x: 'max-content' }}
      />
    </div>
  );
};
