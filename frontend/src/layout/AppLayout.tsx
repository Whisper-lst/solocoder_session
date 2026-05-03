import React from 'react';
import { Layout, Menu, theme } from 'antd';
import { Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import {
  HomeOutlined,
  DatabaseOutlined,
  SearchOutlined,
  DashboardOutlined,
} from '@ant-design/icons';
import { HomePage, DataSourcesPage, ExplorerPage, DashboardsPage } from '@/pages';

const { Header, Content, Sider } = Layout;

interface MenuItem {
  key: string;
  label: string;
  icon: React.ReactNode;
  path: string;
}

const menuItems: MenuItem[] = [
  {
    key: '/',
    label: '首页',
    icon: <HomeOutlined />,
    path: '/',
  },
  {
    key: '/datasources',
    label: '数据源',
    icon: <DatabaseOutlined />,
    path: '/datasources',
  },
  {
    key: '/explorer',
    label: '查询探索',
    icon: <SearchOutlined />,
    path: '/explorer',
  },
  {
    key: '/dashboards',
    label: '仪表板',
    icon: <DashboardOutlined />,
    path: '/dashboards',
  },
];

export const AppLayout: React.FC = () => {
  const {
    token: { colorBgContainer, borderRadiusLG },
  } = theme.useToken();
  const navigate = useNavigate();
  const location = useLocation();

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider width={240} theme="dark">
        <div
          style={{
            height: 64,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'white',
            fontSize: 18,
            fontWeight: 'bold',
          }}
        >
          📊 观测平台
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
        />
      </Sider>
      <Layout>
        <Header
          style={{
            padding: '0 24px',
            background: colorBgContainer,
            display: 'flex',
            alignItems: 'center',
          }}
        >
          <span style={{ fontSize: 16, fontWeight: 500 }}>
            观测和数据可视化平台
          </span>
        </Header>
        <Content
          style={{
            margin: '24px 16px',
            padding: 24,
            minHeight: 280,
            background: colorBgContainer,
            borderRadius: borderRadiusLG,
          }}
        >
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/datasources" element={<DataSourcesPage />} />
            <Route path="/explorer" element={<ExplorerPage />} />
            <Route path="/dashboards" element={<DashboardsPage />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
};
