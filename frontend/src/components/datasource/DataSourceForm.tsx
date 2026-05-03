import React, { useState, useEffect } from 'react';
import {
  Modal,
  Form,
  Input,
  Select,
  Switch,
  Button,
  message,
  Card,
} from 'antd';
import type { DataSourceConfig, DataSourceType } from '@/types';
import { useAppStore } from '@/store';

interface DataSourceFormProps {
  visible: boolean;
  onClose: () => void;
  editData?: DataSourceConfig;
}

type FormValues = Omit<DataSourceConfig, 'json_data'> & {
  json_data_str?: string;
};

export const DataSourceForm: React.FC<DataSourceFormProps> = ({
  visible,
  onClose,
  editData,
}) => {
  const [form] = Form.useForm<FormValues>();
  const [loading, setLoading] = useState(false);
  const [showAuth, setShowAuth] = useState(false);
  const { addDatasource, updateDatasource, testDatasource } = useAppStore();

  useEffect(() => {
    if (visible) {
      if (editData) {
        form.setFieldsValue({
          ...editData,
          json_data_str: JSON.stringify(editData.json_data, null, 2),
        });
        setShowAuth(editData.basic_auth);
      } else {
        form.resetFields();
        setShowAuth(false);
      }
    }
  }, [visible, editData, form]);

  const handleTest = async () => {
    try {
      const values = await form.validateFields();
      setLoading(true);
      
      const config: DataSourceConfig = {
        ...values,
        json_data: values.json_data_str ? JSON.parse(values.json_data_str) : {},
      };

      const success = await testDatasource(editData?.id || 'test');
      if (success) {
        message.success('连接成功！');
      } else {
        message.error('连接失败，请检查配置');
      }
    } catch (error) {
      message.error('请填写必填项');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (values: FormValues) => {
    const config: DataSourceConfig = {
      ...values,
      json_data: values.json_data_str ? JSON.parse(values.json_data_str) : {},
    };

    setLoading(true);
    try {
      if (editData && editData.id) {
        await updateDatasource(editData.id, config);
        message.success('数据源已更新');
      } else {
        await addDatasource(config);
        message.success('数据源已创建');
      }
      onClose();
    } catch (error) {
      message.error('操作失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      title={editData ? '编辑数据源' : '新建数据源'}
      open={visible}
      onCancel={onClose}
      width={600}
      destroyOnClose
      footer={[
        <Button key="close" onClick={onClose}>
          取消
        </Button>,
        <Button key="test" onClick={handleTest} loading={loading}>
          测试连接
        </Button>,
        <Button key="submit" type="primary" onClick={() => form.submit()} loading={loading}>
          保存
        </Button>,
      ]}
    >
      <Form
        form={form}
        layout="vertical"
        onFinish={handleSubmit}
        initialValues={{
          type: 'prometheus' as DataSourceType,
          access: 'proxy',
          basic_auth: false,
          is_default: false,
        }}
      >
        <Form.Item
          name="name"
          label="数据源名称"
          rules={[{ required: true, message: '请输入名称' }]}
        >
          <Input placeholder="例如：Prometheus" />
        </Form.Item>

        <Form.Item
          name="type"
          label="数据源类型"
          rules={[{ required: true, message: '请选择类型' }]}
        >
          <Select>
            <Select.Option value="prometheus">Prometheus</Select.Option>
            <Select.Option value="loki">Loki</Select.Option>
            <Select.Option value="elasticsearch">Elasticsearch</Select.Option>
            <Select.Option value="influxdb">InfluxDB</Select.Option>
            <Select.Option value="postgres">PostgreSQL</Select.Option>
          </Select>
        </Form.Item>

        <Form.Item
          name="url"
          label="URL"
          rules={[{ required: true, message: '请输入 URL' }]}
        >
          <Input placeholder="例如：http://localhost:9090" />
        </Form.Item>

        <Form.Item name="access" label="访问方式">
          <Select>
            <Select.Option value="proxy">代理 (Proxy)</Select.Option>
            <Select.Option value="direct">直接 (Direct)</Select.Option>
          </Select>
        </Form.Item>

        <Form.Item name="basic_auth" label="开启基础认证" valuePropName="checked">
          <Switch onChange={setShowAuth} />
        </Form.Item>

        {showAuth && (
          <Card size="small" title="认证配置">
            <Form.Item name="basic_auth_user" label="用户名">
              <Input />
            </Form.Item>
            <Form.Item name="basic_auth_password" label="密码">
              <Input.Password />
            </Form.Item>
          </Card>
        )}

        <Form.Item name="json_data_str" label="额外配置 (JSON)">
          <Input.TextArea
            rows={4}
            placeholder='{"httpMethod": "POST", "tlsSkipVerify": true}'
          />
        </Form.Item>

        <Form.Item name="is_default" label="设为默认数据源" valuePropName="checked">
          <Switch />
        </Form.Item>
      </Form>
    </Modal>
  );
};
