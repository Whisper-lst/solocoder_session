import React, { useState, useEffect, useRef } from 'react';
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

const MASK_VALUE = '******';

export const DataSourceForm: React.FC<DataSourceFormProps> = ({
  visible,
  onClose,
  editData,
}) => {
  const [form] = Form.useForm<FormValues>();
  const [loading, setLoading] = useState(false);
  const [showAuth, setShowAuth] = useState(false);
  const originalPasswordRef = useRef<string | undefined>(undefined);
  const { addDatasource, updateDatasource, testDatasourceWithConfig } = useAppStore();

  useEffect(() => {
    if (visible) {
      if (editData) {
        originalPasswordRef.current = editData.basic_auth_password;
        
        const formData: Partial<FormValues> = {
          ...editData,
          json_data_str: JSON.stringify(editData.json_data, null, 2),
        };
        
        if (editData.basic_auth_password) {
          formData.basic_auth_password = MASK_VALUE;
        }
        
        form.setFieldsValue(formData);
        setShowAuth(editData.basic_auth);
      } else {
        originalPasswordRef.current = undefined;
        form.resetFields();
        setShowAuth(false);
      }
    }
  }, [visible, editData, form]);

  const prepareConfig = (values: FormValues): DataSourceConfig => {
    let password = values.basic_auth_password;
    
    if (editData && password === MASK_VALUE) {
      password = originalPasswordRef.current;
    }
    
    let jsonData: Record<string, unknown> = {};
    if (values.json_data_str && values.json_data_str.trim()) {
      try {
        jsonData = JSON.parse(values.json_data_str);
      } catch {
        jsonData = {};
      }
    }

    return {
      id: values.id,
      name: values.name?.trim() || '',
      type: values.type,
      url: values.url?.trim() || '',
      access: values.access || 'proxy',
      basic_auth: values.basic_auth || false,
      basic_auth_user: values.basic_auth_user?.trim() || undefined,
      basic_auth_password: password || undefined,
      json_data: jsonData,
      is_default: values.is_default || false,
    };
  };

  const handleTest = async () => {
    try {
      const values = await form.validateFields();
      
      const name = values.name?.trim();
      const url = values.url?.trim();
      
      if (!name || name.length === 0) {
        message.error('请输入数据源名称');
        return;
      }
      
      if (!url || url.length === 0) {
        message.error('请输入 URL');
        return;
      }
      
      if (values.basic_auth) {
        const user = values.basic_auth_user?.trim();
        if (!user || user.length === 0) {
          message.error('开启基础认证时，请输入用户名');
          return;
        }
        
        const password = values.basic_auth_password;
        if (!password || password.length === 0) {
          message.error('开启基础认证时，请输入密码');
          return;
        }
        
        if (password === MASK_VALUE && !originalPasswordRef.current) {
          message.error('请输入密码');
          return;
        }
      }
      
      setLoading(true);
      
      const config = prepareConfig(values);

      const success = await testDatasourceWithConfig(config);
      if (success) {
        message.success('连接成功！');
      } else {
        message.error('连接失败，请检查配置');
      }
    } catch (error: unknown) {
      console.error('Test connection error:', error);
      message.error('请填写必填项');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (values: FormValues) => {
    const config = prepareConfig(values);
    
    if (!config.name || config.name.length === 0) {
      message.error('数据源名称不能为空');
      return;
    }
    
    if (!config.url || config.url.length === 0) {
      message.error('URL 不能为空');
      return;
    }
    
    if (config.basic_auth) {
      if (!config.basic_auth_user || config.basic_auth_user.length === 0) {
        message.error('开启基础认证时，用户名不能为空');
        return;
      }
      if (!config.basic_auth_password || config.basic_auth_password.length === 0) {
        message.error('开启基础认证时，密码不能为空');
        return;
      }
    }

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
              <Input placeholder="请输入用户名" />
            </Form.Item>
            <Form.Item name="basic_auth_password" label="密码">
              <Input.Password 
                placeholder={editData ? '如无需修改请保持原样' : '请输入密码'}
              />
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
