import React, { useState, useCallback } from 'react';
import {
  Card,
  Select,
  Input,
  Button,
  Space,
  DatePicker,
  message,
  Spin,
  Divider,
  Tabs,
} from 'antd';
import { SearchOutlined, PlayCircleOutlined } from '@ant-design/icons';
import type { TimeSeries, QueryRequest } from '@/types';
import { datasourceApi } from '@/services';
import { useAppStore } from '@/store';
import { TimeSeriesChart, StatChart, DataTable } from '@/components/charts';
import dayjs, { Dayjs } from 'dayjs';

const { RangePicker } = DatePicker;

export const QueryExplorer: React.FC = () => {
  const { datasources, selectedDatasource, setSelectedDatasource } = useAppStore();
  const [query, setQuery] = useState('');
  const [timeRange, setTimeRange] = useState<[Dayjs, Dayjs]>([
    dayjs().subtract(1, 'hour'),
    dayjs(),
  ]);
  const [step, setStep] = useState('15s');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<TimeSeries[]>([]);
  const [activeTab, setActiveTab] = useState('chart');

  const executeQuery = useCallback(async () => {
    if (!selectedDatasource) {
      message.warning('请先选择数据源');
      return;
    }
    if (!query.trim()) {
      message.warning('请输入查询语句');
      return;
    }

    setLoading(true);
    try {
      const request: QueryRequest = {
        datasource_id: selectedDatasource,
        query: query.trim(),
        start_time: timeRange[0].toISOString(),
        end_time: timeRange[1].toISOString(),
        step,
      };

      const response = await datasourceApi.query(request);
      if (response.success) {
        setResult(response.data);
        if (response.data.length === 0) {
          message.info('查询无数据返回');
        }
      } else {
        message.error(response.error || '查询失败');
      }
    } catch (error) {
      message.error('查询执行失败');
      console.error(error);
    } finally {
      setLoading(false);
    }
  }, [selectedDatasource, query, timeRange, step]);

  const quickTimeRanges = [
    { label: '5分钟', value: [dayjs().subtract(5, 'minute'), dayjs()] },
    { label: '15分钟', value: [dayjs().subtract(15, 'minute'), dayjs()] },
    { label: '1小时', value: [dayjs().subtract(1, 'hour'), dayjs()] },
    { label: '6小时', value: [dayjs().subtract(6, 'hour'), dayjs()] },
    { label: '24小时', value: [dayjs().subtract(24, 'hour'), dayjs()] },
    { label: '7天', value: [dayjs().subtract(7, 'day'), dayjs()] },
  ];

  const sampleQueries = [
    'up',
    'rate(http_requests_total[5m])',
    'sum by (job) (rate(http_requests_total[5m]))',
    'node_cpu_seconds_total{mode="idle"}',
  ];

  return (
    <Card title="查询探索器" extra={
      <Space>
        {quickTimeRanges.map((range) => (
          <Button
            key={range.label}
            size="small"
            onClick={() => setTimeRange(range.value as [Dayjs, Dayjs])}
          >
            {range.label}
          </Button>
        ))}
      </Space>
    }>
      <Space direction="vertical" style={{ width: '100%' }} size="large">
        <Space.Compact style={{ width: '100%' }}>
          <Select
            placeholder="选择数据源"
            style={{ width: 200 }}
            value={selectedDatasource}
            onChange={setSelectedDatasource}
            options={datasources.map((ds) => ({
              label: ds.name,
              value: ds.id,
            }))}
          />
          <Input
            placeholder="输入 PromQL 查询..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            suffix={<SearchOutlined />}
            onPressEnter={executeQuery}
          />
          <Select
            value={step}
            onChange={setStep}
            style={{ width: 100 }}
            options={[
              { value: '1s', label: '1s' },
              { value: '5s', label: '5s' },
              { value: '15s', label: '15s' },
              { value: '1m', label: '1m' },
              { value: '5m', label: '5m' },
              { value: '15m', label: '15m' },
              { value: '1h', label: '1h' },
            ]}
          />
          <RangePicker
            value={timeRange}
            onChange={(dates) => dates && setTimeRange(dates as [Dayjs, Dayjs])}
            showTime
          />
          <Button
            type="primary"
            icon={<PlayCircleOutlined />}
            onClick={executeQuery}
            loading={loading}
          >
            执行
          </Button>
        </Space.Compact>

        <div>
          <span style={{ color: '#666', marginRight: 8 }}>示例查询：</span>
          {sampleQueries.map((q) => (
            <Button
              key={q}
              type="link"
              size="small"
              onClick={() => setQuery(q)}
            >
              {q}
            </Button>
          ))}
        </div>

        <Divider />

        <Spin spinning={loading}>
          {result.length > 0 ? (
            <Tabs activeKey={activeTab} onChange={setActiveTab}>
              <Tabs.TabPane tab="图表" key="chart">
                <TimeSeriesChart data={result} height={400} />
              </Tabs.TabPane>
              <Tabs.TabPane tab="统计值" key="stat">
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 16 }}>
                  {result.map((series, index) => (
                    <Card key={index} size="small">
                      <StatChart data={[series]} title={series.name} />
                    </Card>
                  ))}
                </div>
              </Tabs.TabPane>
              <Tabs.TabPane tab="数据表格" key="table">
                <DataTable data={result} />
              </Tabs.TabPane>
            </Tabs>
          ) : (
            <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>
              {loading ? '查询中...' : '请输入查询并点击执行'}
            </div>
          )}
        </Spin>
      </Space>
    </Card>
  );
};
