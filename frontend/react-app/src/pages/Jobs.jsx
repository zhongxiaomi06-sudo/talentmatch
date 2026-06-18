import React, { useState, useEffect } from 'react';
import {
  Table, Button, Modal, Form, Input, Select, Tag, Typography, Space,
  Card, Row, Col, Statistic, message, Badge, Tooltip, Empty,
  Flex, Avatar, Divider,
} from 'antd';
import {
  PlusOutlined, ThunderboltOutlined, FilterOutlined,
  SortAscendingOutlined, ClockCircleOutlined,
  TeamOutlined, CloseCircleOutlined, WarningOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text } = Typography;
const { TextArea } = Input;

const urgencyColor = { '高': 'red', '中': 'orange', '低': 'blue' };

export default function Jobs({ navigate }) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState('active');
  const [modalOpen, setModalOpen] = useState(false);
  const [form] = Form.useForm();

  const loadData = () => {
    setLoading(true);
    api.getJobs(status).then(d => {
      setData(d || []);
      setLoading(false);
    }).catch(() => setLoading(false));
  };

  useEffect(() => { loadData(); }, [status]);

  const columns = [
    {
      title: '职位信息',
      dataIndex: 'title',
      key: 'title',
      width: 250,
      render: (v, r) => (
        <Flex vertical>
          <Text strong style={{ fontSize: 13, color: '#262626' }}>{v || '未命名职位'}</Text>
          <Text type="secondary" style={{ fontSize: 11 }}>
            {r.company || ''}
            {r.company && r.location ? ' · ' : ''}
            {r.location || ''}
          </Text>
        </Flex>
      ),
    },
    {
      title: '薪资范围',
      dataIndex: 'salary_range',
      key: 'salary',
      width: 130,
      render: (v) => v ? (
        <Text style={{ color: '#722ed1', fontWeight: 500, fontSize: 12 }}>{v}</Text>
      ) : <Text type="secondary">-</Text>,
    },
    {
      title: '紧急度',
      dataIndex: 'urgency',
      key: 'urgency',
      width: 80,
      align: 'center',
      render: (v) => v ? (
        <Tag color={urgencyColor[v] || 'default'} style={{ fontSize: 11, borderRadius: 4 }}>
          {v}
        </Tag>
      ) : '-',
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 90,
      align: 'center',
      render: (v) => {
        if (v === 'active') return <Badge status="success" text={<Text style={{ fontSize: 11 }}>活跃</Text>} />;
        if (v === 'closed') return <Badge status="default" text={<Text style={{ fontSize: 11 }}>关闭</Text>} />;
        return <Badge status="processing" text={<Text style={{ fontSize: 11 }}>{v || '未知'}</Text>} />;
      },
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created',
      width: 110,
      render: (v) => v ? (
        <Text type="secondary" style={{ fontSize: 11 }}>{v.slice(0, 10)}</Text>
      ) : '-',
    },
    {
      title: '操作',
      key: 'action',
      width: 100,
      align: 'center',
      render: (_, record) => (
        <Tooltip title="智能匹配候选人">
          <Button
            type="primary"
            ghost
            size="small"
            icon={<ThunderboltOutlined />}
            onClick={() => navigate('match', { jobId: record.id })}
            style={{ borderRadius: 6 }}
          >
            匹配
          </Button>
        </Tooltip>
      ),
    },
  ];

  const handleCreate = async () => {
    try {
      const values = await form.validateFields();
      await api.createJob(values);
      message.success('职位创建成功');
      setModalOpen(false);
      form.resetFields();
      loadData();
    } catch (e) {
      if (e.message) message.error('创建失败');
    }
  };

  // Stats
  const activeCount = data.filter(j => j.status === 'active' || !j.status).length;
  const closedCount = data.filter(j => j.status === 'closed').length;
  const highUrgency = data.filter(j => j.urgency === '高').length;

  return (
    <div style={{ maxWidth: 1400, margin: '0 auto' }}>
      {/* Summary cards */}
      <Row gutter={[14, 14]} style={{ marginBottom: 14 }}>
        <Col xs={8} sm={6} md={4}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Flex align="center" gap={10}>
              <Avatar size={36} icon={<TeamOutlined />} style={{ background: '#e6f4ff', color: '#1677ff' }} />
              <div>
                <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>活跃职位</Text>
                <Text strong style={{ fontSize: 20, color: '#52c41a' }}>{activeCount}</Text>
              </div>
            </Flex>
          </Card>
        </Col>
        <Col xs={8} sm={6} md={4}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Flex align="center" gap={10}>
              <Avatar size={36} icon={<CloseCircleOutlined />} style={{ background: '#f5f5f5', color: '#8c8c8c' }} />
              <div>
                <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>已关闭</Text>
                <Text strong style={{ fontSize: 20, color: '#8c8c8c' }}>{closedCount}</Text>
              </div>
            </Flex>
          </Card>
        </Col>
        <Col xs={8} sm={6} md={4}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Flex align="center" gap={10}>
              <Avatar size={36} icon={<WarningOutlined />} style={{ background: '#fff2f0', color: '#ff4d4f' }} />
              <div>
                <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>紧急职位</Text>
                <Text strong style={{ fontSize: 20, color: '#ff4d4f' }}>{highUrgency}</Text>
              </div>
            </Flex>
          </Card>
        </Col>
      </Row>

      {/* Toolbar */}
      <Card style={{ borderRadius: 10, marginBottom: 14 }} styles={{ body: { padding: '12px 16px' } }}>
        <Row justify="space-between" align="middle">
          <Col>
            <Flex gap={8} align="center">
              <Select
                value={status}
                onChange={setStatus}
                style={{ width: 120 }}
                size="small"
                options={[
                  { value: 'active', label: '活跃中' },
                  { value: 'closed', label: '已关闭' },
                  { value: 'all', label: '全部职位' },
                ]}
              />
              <Button size="small" icon={<FilterOutlined />}>更多筛选</Button>
            </Flex>
          </Col>
          <Col>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)} style={{ borderRadius: 6 }}>
              新建职位
            </Button>
          </Col>
        </Row>
      </Card>

      {/* Table */}
      <Card style={{ borderRadius: 10 }} styles={{ body: { padding: 0 } }}>
        <Table
          dataSource={data}
          columns={columns}
          rowKey={r => r.id || r.title}
          loading={loading}
          pagination={{
            pageSize: 20,
            showTotal: (total) => `共 ${total} 个职位`,
          }}
          size="middle"
          locale={{ emptyText: <Empty description="暂无职位数据" /> }}
          scroll={{ x: 800 }}
          style={{ borderRadius: 10 }}
        />
      </Card>

      {/* Create modal */}
      <Modal
        title={
          <Flex align="center" gap={8}>
            <PlusOutlined style={{ color: '#1677ff' }} />
            <Text strong>新建职位</Text>
          </Flex>
        }
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        onOk={handleCreate}
        okText="保存"
        width={560}
        okButtonProps={{ style: { borderRadius: 6 } }}
        cancelButtonProps={{ style: { borderRadius: 6 } }}
      >
        <Form form={form} layout="vertical" style={{ marginTop: 8 }}>
          <Form.Item name="title" label="职位名称" rules={[{ required: true, message: '请输入职位名称' }]}>
            <Input placeholder="eg. AI 算法工程师" style={{ borderRadius: 6 }} />
          </Form.Item>
          <Form.Item name="company" label="公司名称">
            <Input placeholder="eg. XX科技有限公司" style={{ borderRadius: 6 }} />
          </Form.Item>
          <Form.Item name="location" label="工作地点">
            <Input placeholder="eg. 杭州·西湖区" style={{ borderRadius: 6 }} />
          </Form.Item>
          <Form.Item name="salary_range" label="薪资范围">
            <Input placeholder="eg. 40-70K·16薪" style={{ borderRadius: 6 }} />
          </Form.Item>
          <Form.Item name="urgency" label="紧急程度">
            <Select
              options={[
                { value: '高', label: <Tag color="red">高</Tag> },
                { value: '中', label: <Tag color="orange">中</Tag> },
                { value: '低', label: <Tag color="blue">低</Tag> },
              ]}
            />
          </Form.Item>
          <Form.Item name="description" label="职位描述">
            <TextArea rows={5} placeholder="职位描述、职责要求、任职资格…" style={{ borderRadius: 6 }} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
