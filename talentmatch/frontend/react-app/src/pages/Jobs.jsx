import React, { useState, useEffect } from 'react';
import {
  Table, Button, Modal, Form, Input, Select, Tag, Typography,
  Card, Row, Col, message, Badge, Tooltip, Empty,
  Flex, Avatar, Drawer, Descriptions, Divider,
} from 'antd';
import {
  PlusOutlined, ThunderboltOutlined, FilterOutlined,
  ClockCircleOutlined, TeamOutlined, CloseCircleOutlined, WarningOutlined,
  EyeOutlined, EditOutlined, EnvironmentOutlined, BankOutlined, DollarOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text, Title } = Typography;
const { TextArea } = Input;

const urgencyColor = { '高': 'red', '中': 'orange', '低': 'blue' };

export default function Jobs({ navigate }) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState('active');
  const [modalOpen, setModalOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [detailJob, setDetailJob] = useState(null);
  const [form] = Form.useForm();

  const loadData = () => {
    setLoading(true);
    api.getJobs(status === 'all' ? '' : status).then(d => {
      setData(d || []);
      setLoading(false);
    }).catch(() => setLoading(false));
  };

  useEffect(() => { loadData(); }, [status]);

  const openDetail = async (record) => {
    try {
      const d = await api.getJob(record.id);
      setDetailJob(d || record);
    } catch {
      setDetailJob(record);
    }
    setDrawerOpen(true);
  };

  const columns = [
    {
      title: '职位信息',
      dataIndex: 'title',
      key: 'title',
      width: 250,
      render: (v, r) => (
        <Flex vertical style={{ cursor: 'pointer' }} onClick={() => openDetail(r)}>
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
      width: 130,
      align: 'center',
      render: (_, record) => (
        <Flex gap={4} justify="center">
          <Tooltip title="查看详情">
            <Button type="text" size="small" icon={<EyeOutlined />} onClick={(e) => { e.stopPropagation(); openDetail(record); }} />
          </Tooltip>
          <Tooltip title="智能匹配">
            <Button
              type="primary"
              ghost
              size="small"
              icon={<ThunderboltOutlined />}
              onClick={(e) => { e.stopPropagation(); navigate('match', { jobId: record.id }); }}
              style={{ borderRadius: 6 }}
            >
              匹配
            </Button>
          </Tooltip>
        </Flex>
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
      if (e.message) message.error('创建失败: ' + e.message);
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
                { value: '高', label: '高' },
                { value: '中', label: '中' },
                { value: '低', label: '低' },
              ]}
            />
          </Form.Item>
          <Form.Item name="description" label="职位描述">
            <TextArea rows={5} placeholder="职位描述、职责要求、任职资格…" style={{ borderRadius: 6 }} />
          </Form.Item>
        </Form>
      </Modal>

      {/* Job Detail Drawer */}
      <Drawer
        title={null}
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        width={600}
        styles={{ body: { padding: '20px 24px' } }}
      >
        {detailJob && (
          <>
            <Title level={4} style={{ marginBottom: 4 }}>{detailJob.title || '未命名职位'}</Title>
            <Flex gap={8} wrap="wrap" style={{ marginBottom: 16 }}>
              {detailJob.company && (
                <Text type="secondary"><BankOutlined style={{ marginRight: 4 }} />{detailJob.company}</Text>
              )}
              {detailJob.location && (
                <Text type="secondary"><EnvironmentOutlined style={{ marginRight: 4 }} />{detailJob.location}</Text>
              )}
              {detailJob.salary_range && (
                <Text type="secondary"><DollarOutlined style={{ marginRight: 4 }} />{detailJob.salary_range}</Text>
              )}
              {detailJob.urgency && (
                <Tag color={urgencyColor[detailJob.urgency] || 'default'}>{detailJob.urgency}紧急</Tag>
              )}
              {detailJob.status && (
                <Badge status={detailJob.status === 'active' ? 'success' : 'default'} text={detailJob.status === 'active' ? '活跃' : '关闭'} />
              )}
            </Flex>

            <Divider style={{ margin: '12px 0' }} />

            {detailJob.description && (
              <div style={{ marginBottom: 16 }}>
                <Text strong style={{ fontSize: 13, display: 'block', marginBottom: 6 }}>职位描述</Text>
                <Text style={{ fontSize: 13, lineHeight: 1.7, whiteSpace: 'pre-wrap' }}>{detailJob.description}</Text>
              </div>
            )}

            {detailJob.required_skills && (
              <div style={{ marginBottom: 16 }}>
                <Text strong style={{ fontSize: 13, display: 'block', marginBottom: 6 }}>必需技能</Text>
                <Flex gap={4} wrap="wrap">
                  {(typeof detailJob.required_skills === 'string' ? JSON.parse(detailJob.required_skills || '[]') : (detailJob.required_skills || []))
                    .map((s, i) => <Tag key={i} color="blue" style={{ borderRadius: 4 }}>{s}</Tag>)}
                </Flex>
              </div>
            )}

            {detailJob.preferred_skills && (
              <div style={{ marginBottom: 16 }}>
                <Text strong style={{ fontSize: 13, display: 'block', marginBottom: 6 }}>加分技能</Text>
                <Flex gap={4} wrap="wrap">
                  {(typeof detailJob.preferred_skills === 'string' ? JSON.parse(detailJob.preferred_skills || '[]') : (detailJob.preferred_skills || []))
                    .map((s, i) => <Tag key={i} color="green" style={{ borderRadius: 4 }}>{s}</Tag>)}
                </Flex>
              </div>
            )}

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px 24px', marginBottom: 16 }}>
              {detailJob.min_years_experience !== undefined && (
                <div>
                  <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>最低经验</Text>
                  <Text strong>{detailJob.min_years_experience}年</Text>
                </div>
              )}
              {detailJob.education && (
                <div>
                  <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>学历要求</Text>
                  <Text strong>{detailJob.education}</Text>
                </div>
              )}
              {detailJob.employment_type && (
                <div>
                  <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>雇佣类型</Text>
                  <Text strong>{detailJob.employment_type}</Text>
                </div>
              )}
              {detailJob.department && (
                <div>
                  <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>部门</Text>
                  <Text strong>{detailJob.department}</Text>
                </div>
              )}
            </div>

            <Button
              type="primary"
              icon={<ThunderboltOutlined />}
              block
              style={{ borderRadius: 6, height: 40 }}
              onClick={() => { setDrawerOpen(false); navigate('match', { jobId: detailJob.id }); }}
            >
              立即匹配候选人
            </Button>
          </>
        )}
      </Drawer>
    </div>
  );
}
