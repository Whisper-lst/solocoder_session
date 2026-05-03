import React, { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, Row, Col, Statistic, Typography, Button } from 'antd';
import {
  DatabaseOutlined,
  DashboardOutlined,
  SearchOutlined,
  BarChartOutlined,
} from '@ant-design/icons';
import { useAppStore } from '@/store';

const { Title, Paragraph } = Typography;

export const HomePage: React.FC = () => {
  const navigate = useNavigate();
  const { datasources, dashboards, fetchDatasources, fetchDashboards } = useAppStore();

  useEffect(() => {
    fetchDatasources();
    fetchDashboards();
  }, [fetchDatasources, fetchDashboards]);

  const quickActions = [
    {
      title: '数据源管理',
      description: '配置和管理 Prometheus、Loki 等数据源连接',
      icon: <DatabaseOutlined style={{ fontSize: 48, color: '#1890ff' }} />,
      action: () => navigate('/datasources'),
      buttonText: '管理数据源',
    },
    {
      title: '查询探索',
      description: '使用 PromQL 实时查询和可视化指标数据',
      icon: <SearchOutlined style={{ fontSize: 48, color: '#52c41a' }} />,
      action: () => navigate('/explorer'),
      buttonText: '开始探索',
    },
    {
      title: '仪表板',
      description: '创建和管理数据可视化仪表板',
      icon: <DashboardOutlined style={{ fontSize: 48, color: '#faad14' }} />,
      action: () => navigate('/dashboards'),
      buttonText: '查看仪表板',
    },
  ];

  return (
    <div>
      <Card style={{ marginBottom: 24 }}>
        <Title level={2}>观测数据可视化平台</Title>
        <Paragraph>
          一个统一的观测和数据可视化平台，支持查询、可视化和告警来自多个数据源的指标、日志和追踪数据。
          可与 Prometheus、Loki、Elasticsearch、InfluxDB 和 Postgres 等众多后端无缝集成。
        </Paragraph>
      </Card>

      <Row gutter={[16, 16]}>
        <Col span={6}>
          <Card hoverable>
            <Statistic
              title="已配置数据源"
              value={datasources.length}
              prefix={<DatabaseOutlined />}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card hoverable>
            <Statistic
              title="仪表板数量"
              value={dashboards.length}
              prefix={<BarChartOutlined />}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card hoverable>
            <Statistic
              title="支持数据源类型"
              value={5}
              suffix="种"
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card hoverable>
            <Statistic
              title="图表组件"
              value={4}
              suffix="种"
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 24 }}>
        {quickActions.map((action, index) => (
          <Col span={8} key={index}>
            <Card hoverable>
              <div style={{ textAlign: 'center' }}>
                <div style={{ marginBottom: 16 }}>{action.icon}</div>
                <Title level={4}>{action.title}</Title>
                <Paragraph style={{ color: '#666' }}>
                  {action.description}
                </Paragraph>
                <Button type="primary" onClick={action.action}>
                  {action.buttonText}
                </Button>
              </div>
            </Card>
          </Col>
        ))}
      </Row>
    </div>
  );
};
