import React, { useState } from 'react';
import { Table, Button, Tag, Popconfirm, message, Card, Space, Typography } from 'antd';
import type { ColumnsType } from 'antd/es/table';
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons';
import type { DataSourceConfig } from '@/types';
import { useAppStore } from '@/store';
import { DataSourceForm } from './DataSourceForm';

const { Text } = Typography;

export const DataSourceList: React.FC = () => {
  const { datasources, deleteDatasource, testDatasource } = useAppStore();
  const [formVisible, setFormVisible] = useState(false);
  const [editData, setEditData] = useState<DataSourceConfig | undefined>();

  const handleEdit = (record: DataSourceConfig) => {
    setEditData(record);
    setFormVisible(true);
  };

  const handleDelete = async (id: string) => {
    await deleteDatasource(id);
    message.success('已删除');
  };

  const handleTest = async (id: string) => {
    const success = await testDatasource(id);
    if (success) {
      message.success('连接成功！');
    } else {
      message.error('连接失败');
    }
  };

  const columns: ColumnsType<DataSourceConfig> = [
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
      render: (text, record) => (
        <Space>
          {text}
          {record.is_default && <Tag color="blue">默认</Tag>}
        </Space>
      ),
    },
    {
      title: '类型',
      dataIndex: 'type',
      key: 'type',
      render: (type) => (
        <Tag color={type === 'prometheus' ? 'red' : 'green'}>
          {type.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'URL',
      dataIndex: 'url',
      key: 'url',
      render: (url) => <Text copyable>{url}</Text>,
    },
    {
      title: '认证',
      dataIndex: 'basic_auth',
      key: 'basic_auth',
      render: (auth) => (
        <Tag color={auth ? 'orange' : 'default'}>
          {auth ? '基础认证' : '无'}
        </Tag>
      ),
    },
    {
      title: '操作',
      key: 'actions',
      width: 200,
      render: (_, record) => (
        <Space size="small">
          <Button type="link" size="small" onClick={() => handleTest(record.id!)}>
            测试
          </Button>
          <Button
            type="link"
            size="small"
            icon={<EditOutlined />}
            onClick={() => handleEdit(record)}
          />
          <Popconfirm
            title="确定删除此数据源？"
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
        title="数据源管理"
        extra={
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => {
              setEditData(undefined);
              setFormVisible(true);
            }}
          >
            新建数据源
          </Button>
        }
      >
        <Table
          columns={columns}
          dataSource={datasources}
          rowKey="id"
          pagination={false}
          locale={{ emptyText: '暂无数据源，请添加一个' }}
        />
      </Card>

      <DataSourceForm
        visible={formVisible}
        onClose={() => {
          setFormVisible(false);
          setEditData(undefined);
        }}
        editData={editData}
      />
    </>
  );
};
