import React, { useState } from 'react';
import {
  Card, Input, Button, Typography, message, Tabs, Space,
  Form, Divider,
} from 'antd';
import {
  UserOutlined, LockOutlined, TeamOutlined,
  SafetyOutlined, SendOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text, Title } = Typography;

const AUTH_TOKEN_KEY = 'talentmatch_auth_token';
const AUTH_USER_KEY = 'talentmatch_auth_user';

export function getAuthToken() {
  return localStorage.getItem(AUTH_TOKEN_KEY);
}

export function getAuthUser() {
  try {
    return JSON.parse(localStorage.getItem(AUTH_USER_KEY) || '{}');
  } catch { return {}; }
}

export function clearAuth() {
  localStorage.removeItem(AUTH_TOKEN_KEY);
  localStorage.removeItem(AUTH_USER_KEY);
}

export function saveAuth(token, user) {
  localStorage.setItem(AUTH_TOKEN_KEY, token);
  localStorage.setItem(AUTH_USER_KEY, JSON.stringify(user));
}

export default function Login({ onLoginSuccess }) {
  const [tab, setTab] = useState('login');
  const [loading, setLoading] = useState(false);

  const handleLogin = async (values) => {
    setLoading(true);
    try {
      const res = await api.login(values.username, values.password);
      if (!res || !res.token) {
        message.error(res?.detail || '登录失败');
        return;
      }
      saveAuth(res.token, res);
      message.success(`欢迎回来，${res.display_name || res.username}`);
      onLoginSuccess?.(res);
    } catch (e) {
      message.error(e.message || '登录失败，请检查用户名和密码');
    }
    setLoading(false);
  };

  const handleRegister = async (values) => {
    if (values.password !== values.confirm) {
      message.error('两次密码不一致');
      return;
    }
    setLoading(true);
    try {
      const res = await api.register(values.username, values.password, values.display_name || values.username);
      if (!res || !res.token) {
        message.error(res?.detail || '注册失败');
        return;
      }
      saveAuth(res.token, res);
      message.success(`注册成功！欢迎 ${res.display_name}`);
      onLoginSuccess?.(res);
    } catch (e) {
      message.error(e.message || '注册失败，用户名可能已存在');
    }
    setLoading(false);
  };

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
      padding: 20,
    }}>
      <Card
        style={{
          width: 420,
          maxWidth: '100%',
          borderRadius: 16,
          boxShadow: '0 20px 60px rgba(0,0,0,0.15)',
        }}
        styles={{ body: { padding: '32px 28px' } }}
      >
        {/* Logo */}
        <div style={{ textAlign: 'center', marginBottom: 24 }}>
          <div style={{
            width: 56, height: 56, borderRadius: 14,
            background: 'linear-gradient(135deg, #1677ff, #4096ff)',
            display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
            color: '#fff', fontWeight: 700, fontSize: 24, marginBottom: 12,
          }}>T</div>
          <Title level={4} style={{ margin: 0, fontWeight: 700 }}>
            TalentMatch
          </Title>
          <Text type="secondary" style={{ fontSize: 12 }}>
            猎头人岗智能匹配系统
          </Text>
        </div>

        <Tabs
          activeKey={tab}
          onChange={setTab}
          centered
          items={[
            {
              key: 'login',
              label: <span><SendOutlined /> 登录</span>,
              children: (
                <Form onFinish={handleLogin} layout="vertical" size="large">
                  <Form.Item name="username" rules={[{ required: true, message: '请输入用户名' }]}>
                    <Input prefix={<UserOutlined />} placeholder="用户名" />
                  </Form.Item>
                  <Form.Item name="password" rules={[{ required: true, message: '请输入密码' }]}>
                    <Input.Password prefix={<LockOutlined />} placeholder="密码" />
                  </Form.Item>
                  <Form.Item>
                    <Button type="primary" htmlType="submit" block loading={loading}
                      style={{ borderRadius: 8, height: 44, fontSize: 15, fontWeight: 600 }}>
                      登 录
                    </Button>
                  </Form.Item>
                </Form>
              ),
            },
            {
              key: 'register',
              label: <span><TeamOutlined /> 注册</span>,
              children: (
                <Form onFinish={handleRegister} layout="vertical" size="large">
                  <Form.Item name="username" rules={[{ required: true, message: '请输入用户名' }]}>
                    <Input prefix={<UserOutlined />} placeholder="用户名（用于登录）" />
                  </Form.Item>
                  <Form.Item name="display_name">
                    <Input prefix={<SafetyOutlined />} placeholder="显示名称（选填）" />
                  </Form.Item>
                  <Form.Item name="password" rules={[{ required: true, min: 6, message: '密码至少6位' }]}>
                    <Input.Password prefix={<LockOutlined />} placeholder="密码" />
                  </Form.Item>
                  <Form.Item name="confirm" rules={[{ required: true, message: '请确认密码' }]}>
                    <Input.Password prefix={<LockOutlined />} placeholder="确认密码" />
                  </Form.Item>
                  <Form.Item>
                    <Button type="primary" htmlType="submit" block loading={loading}
                      style={{ borderRadius: 8, height: 44, fontSize: 15, fontWeight: 600 }}>
                      注 册
                    </Button>
                  </Form.Item>
                </Form>
              ),
            },
          ]}
        />

        <Divider style={{ margin: '16px 0 12px' }}>
          <Text type="secondary" style={{ fontSize: 11 }}>上海决胜人力资源有限公司</Text>
        </Divider>
      </Card>
    </div>
  );
}
