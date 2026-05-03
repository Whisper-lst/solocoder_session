import React, { useEffect, useState } from 'react';
import {
  Card,
  Table,
  Button,
  Tag,
  Space,
  Popconfirm,
  Modal,
  Input,
  message,
  Typography,
  Descriptions,
} from 'antd';
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  EyeOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import type { Dashboard } from '@/types';
import { useAppStore } from '@/store';
import dayjs from 'dayjs';

const { Text } = Typography;

export const DashboardsPage: React.FC = () => {
  const { dashboards, fetchDashboards, createDashboard, deleteDashboard } =
    useAppStore();
  const [createModalVisible, setCreateModalVisible] = useState(false);
  const [newDashboardName, setNewDashboardName] = useState('');
  const [selectedDashboard, setSelectedDashboard] = useState<Dashboard | null>(null);

  useEffect(() => {
    fetchDashboards();
  }, [fetchDashboards]);

  const handleCreate = async () => {
    if (!newDashboardName.trim()) {
      message.warning('请输入仪表板名称');
      return;
    }

    const id = await createDashboard({ title: newDashboardName });
    if (id) {
      message.success('仪表板创建成功');
      setCreateModalVisible(false);
      setNewDashboardName('');
    }
  };

  const handleDelete = async (id: string) => {
    await deleteDashboard(id);
    message.success('已删除');
  };

  const handleView = (record: Dashboard) => {
    setSelectedDashboard(record);
  };

  const columns: ColumnsType<Dashboard> = [
    {
      title: '名称',
      dataIndex: 'title',
      key: 'title',
      render: (text, record) => (
        <Button type="link" onClick={() => handleView(record)}>
          {text}
        </Button>
      ),
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'description',
      render: (desc) => desc || '-',
    },
    {
      title: '面板数量',
      key: 'panels',
      render: (_, record) => (
        <Tag color={record.panels.length > 0 ? 'blue' : 'default'}>
          {record.panels.length} 个
        </Tag>
      ),
    },
    {
      title: '标签',
      dataIndex: 'tags',
      key: 'tags',
      render: (tags: string[]) => (
        <Space>
          {tags.map((tag) => (
            <Tag key={tag}>{tag}</Tag>
          ))}
        </Space>
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (time) => (time ? dayjs(time).format('YYYY-MM-DD HH:mm') : '-'),
    },
    {
      title: '版本',
      dataIndex: 'version',
      key: 'version',
    },
    {
      title: '操作',
      key: 'actions',
      width: 180,
      render: (_, record) => (
        <Space size="small">
          <Button
            type="link"
            size="small"
            icon={<EyeOutlined />}
            onClick={() => handleView(record)}
          >
            查看
          </Button>
          <Button type="link" size="small" icon={<EditOutlined />}>
            编辑
          </Button>
          <Popconfirm
            title="确定删除此仪表板？"
            onConfirm={() => handleDelete(record.id!)}
            okText="确定"
            cancelText="取消"
          >
            <Button type="link" size="small" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <>
      <Card
        title="仪表板管理"
        extra={
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => setCreateModalVisible(true)}
          >
            新建仪表板
          </Button>
        }
      >
        <Table
          columns={columns}
          dataSource={dashboards}
          rowKey="id"
          pagination={{ pageSize: 10 }}
          locale={{ emptyText: '暂无仪表板，请创建一个' }}
        />
      </Card>

      <Modal
        title="新建仪表板"
        open={createModalVisible}
        onCancel={() => setCreateModalVisible(false)}
        onOk={handleCreate}
        okText="创建"
        cancelText="取消"
      >
        <Input
          placeholder="输入仪表板名称"
          value={newDashboardName}
          onChange={(e) => setNewDashboardName(e.target.value)}
          onPressEnter={handleCreate}
        />
      </Modal>

      <Modal
        title="仪表板详情"
        open={!!selectedDashboard}
        onCancel={() => setSelectedDashboard(null)}
        footer={[
          <Button key="close" onClick={() => setSelectedDashboard(null)}>
            关闭
          </Button>,
          <Button key="edit" type="primary">
            编辑仪表板
          </Button>,
        ]}
        width={720}
      >
        {selectedDashboard && (
          <Descriptions bordered column={1}>
            <Descriptions.Item label="名称">
              {selectedDashboard.title}
            </Descriptions.Item>
            <Descriptions.Item label="描述">
              {selectedDashboard.description || '-'}
            </Descriptions.Item>
            <Descriptions.Item label="面板数量">
              {selectedDashboard.panels.length} 个
            </Descriptions.Item>
            <Descriptions.Item label="标签">
              {selectedDashboard.tags.length > 0
                ? selectedDashboard.tags.join(', ')
                : '-'}
            </Descriptions.Item>
            <Descriptions.Item label="时区">
              {selectedDashboard.timezone}
            </Descriptions.Item>
            <Descriptions.Item label="创建时间">
              {selectedDashboard.created_at
                ? dayjs(selectedDashboard.created_at).format('YYYY-MM-DD HH:mm:ss')
                : '-'}
            </Descriptions.Item>
            <Descriptions.Item label="更新时间">
              {selectedDashboard.updated_at
                ? dayjs(selectedDashboard.updated_at).format('YYYY-MM-DD HH:mm:ss')
                : '-'}
            </Descriptions.Item>
            <Descriptions.Item label="版本">
              v{selectedDashboard.version}
            </Descriptions.Item>
          </Descriptions>
        )}
      </Modal>
    </>
  );
};
