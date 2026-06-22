import React, { useState, useEffect } from 'react';
import {
  Table, Button, Modal, Form, Input, Select, Tag, Typography, Space,
  Card, Row, Col, message, Badge, Tooltip, Empty,
  Flex, Avatar, Divider, Drawer, Descriptions, List,
} from 'antd';
import {
  PlusOutlined, ThunderboltOutlined, FilterOutlined, EyeOutlined,
  TeamOutlined, CloseCircleOutlined, WarningOutlined,
  EnvironmentOutlined, DollarOutlined, ClockCircleOutlined,
  BankOutlined, FileTextOutlined, TagsOutlined,
  SearchOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text, Title } = Typography;
const { TextArea } = Input;
const urgencyColor = { high: 'red', medium: 'orange', low: 'blue' };

export default function Jobs({ navigate }) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState('active');
  const [searchText, setSearchText] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [form] = Form.useForm();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [selectedJob, setSelectedJob] = useState(null);
  const [jobMatches, setJobMatches] = useState([]);
  const [matchesLoading, setMatchesLoading] = useState(false);

  const loadData = () => {
    setLoading(true);
    api.getJobs(status).then(d => {
      let items = [];
      if (Array.isArray(d)) items = d;
      else if (d && Array.isArray(d.items)) items = d.items;
      else if (d && typeof d === 'object') items = Object.values(d).filter(v => typeof v === 'object' && v);

      // client-side search
      if (searchText) {
        const q = searchText.toLowerCase();
        items = items.filter(j =>
          (j.title && j.title.toLowerCase().includes(q)) ||
          (j.company && j.company.toLowerCase().includes(q)) ||
          (j.description && j.description.toLowerCase().includes(q))
        );
      }

      setData(items);
      setLoading(false);
    }).catch(() => setLoading(false));
  };
  useEffect(() => { loadData(); }, [status, searchText]);

  const showDetail = async (record) => {
    setSelectedJob(record);
    setDrawerOpen(true);
    setMatchesLoading(true);
    try { const m = await api.getJobMatches(record.id); setJobMatches(m || []); }
    catch { setJobMatches([]); }
    setMatchesLoading(false);
  };

  const columns = [
    {
      title: '职位信息', dataIndex: 'title', key: 'title', width: 300,
      render: (v, r) => (
        <Flex vertical style={{ cursor: 'pointer' }} onClick={() => showDetail(r)}>
          <Text strong style={{ fontSize: 13 }}>{v || '未命名职位'}</Text>
          <Text type="secondary" style={{ fontSize: 11 }}>{[r.company, r.location].filter(Boolean).join(' \u00b7 ') || ''}</Text>
        </Flex>
      ),
    },
    {
      title: '薪资', dataIndex: 'salary_range', key: 'salary', width: 140,
      render: (v) => v ? <Text style={{ color: '#722ed1', fontWeight: 500, fontSize: 12 }}>{v}</Text> : <Text type="secondary">-</Text>,
    },
    {
      title: '紧急度', dataIndex: 'urgency', key: 'urgency', width: 80, align: 'center',
      render: (v) => v ? <Tag color={urgencyColor[v] || 'default'} style={{ fontSize: 11 }}>{v}</Tag> : '-',
    },
    {
      title: '行业', dataIndex: 'industry', key: 'industry', width: 100,
      render: (v) => v ? <Tag style={{ fontSize: 11 }}>{v}</Tag> : '-',
    },
    {
      title: '状态', dataIndex: 'status', key: 'status', width: 80, align: 'center',
      render: (v) => {
        if (v === 'active') return <Badge status="success" text={<Text style={{ fontSize: 11 }}>活跃</Text>} />;
        if (v === 'closed') return <Badge status="default" text={<Text style={{ fontSize: 11 }}>关闭</Text>} />;
        return <Badge status="processing" text={<Text style={{ fontSize: 11 }}>{v || '未知'}</Text>} />;
      },
    },
    {
      title: '创建时间', dataIndex: 'created_at', key: 'created', width: 110,
      render: (v) => v ? <Text type="secondary" style={{ fontSize: 11 }}>{v.slice(0, 10)}</Text> : '-',
    },
    {
      title: '操作', key: 'action', width: 110, align: 'center',
      render: (_, record) => (
        <Space size={4}>
          <Tooltip title="查看详情"><Button size="small" icon={<EyeOutlined />} onClick={() => showDetail(record)} style={{ borderRadius: 6 }} /></Tooltip>
          <Tooltip title="智能匹配">
            <Button type="primary" ghost size="small" icon={<ThunderboltOutlined />}
              onClick={(e) => { e.stopPropagation(); navigate('match', { jobId: record.id }); }}
              style={{ borderRadius: 6 }} />
          </Tooltip>
        </Space>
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
    } catch (e) { if (e.message) message.error('创建失败'); }
  };

  const activeCount = data.filter(j => j.status === 'active' || !j.status).length;
  const closedCount = data.filter(j => j.status === 'closed').length;
  const highUrgency = data.filter(j => j.urgency === '高' || j.urgency === 'high').length;

  return (
    <div style={{ maxWidth: 1400, margin: '0 auto' }}>
      <Row gutter={[14, 14]} style={{ marginBottom: 14 }}>
        <Col xs={12} sm={6} md={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Flex align="center" gap={10}>
              <Avatar size={36} icon={<TeamOutlined />} style={{ background: '#e6f4ff', color: '#1677ff' }} />
              <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>全部</Text><Text strong style={{ fontSize: 20, color: '#1677ff' }}>{data.length}</Text></div>
            </Flex>
          </Card>
        </Col>
        <Col xs={12} sm={6} md={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Flex align="center" gap={10}>
              <Avatar size={36} icon={<TeamOutlined />} style={{ background: '#f6ffed', color: '#52c41a' }} />
              <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>活跃</Text><Text strong style={{ fontSize: 20, color: '#52c41a' }}>{activeCount}</Text></div>
            </Flex>
          </Card>
        </Col>
        <Col xs={12} sm={6} md={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Flex align="center" gap={10}>
              <Avatar size={36} icon={<CloseCircleOutlined />} style={{ background: '#f5f5f5', color: '#8c8c8c' }} />
              <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>关闭</Text><Text strong style={{ fontSize: 20, color: '#8c8c8c' }}>{closedCount}</Text></div>
            </Flex>
          </Card>
        </Col>
        <Col xs={12} sm={6} md={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Flex align="center" gap={10}>
              <Avatar size={36} icon={<WarningOutlined />} style={{ background: '#fff2f0', color: '#ff4d4f' }} />
              <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>紧急</Text><Text strong style={{ fontSize: 20, color: '#ff4d4f' }}>{highUrgency}</Text></div>
            </Flex>
          </Card>
        </Col>
      </Row>

      <Card style={{ borderRadius: 10, marginBottom: 14 }} styles={{ body: { padding: '12px 16px' } }}>
        <Row justify="space-between" align="middle" gutter={[12, 12]}>
          <Col xs={24} sm={12} md={8}>
            <Input.Search
              placeholder="搜索职位、公司..."
              value={searchText}
              onChange={e => setSearchText(e.target.value)}
              onSearch={() => {}}
              allowClear
              style={{ borderRadius: 6 }}
            />
          </Col>
          <Col><Flex gap={8} align="center">
            <Select value={status} onChange={setStatus} style={{ width: 120 }} size="small"
              options={[{ value: 'active', label: '活跃中' }, { value: 'closed', label: '已关闭' }, { value: 'all', label: '全部' }]} />
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)} style={{ borderRadius: 6 }}>新建职位</Button>
          </Flex></Col>
        </Row>
      </Card>

      <Card style={{ borderRadius: 10 }} styles={{ body: { padding: 0 } }}>
        <Table dataSource={data} columns={columns} rowKey={r => r.id || r.title} loading={loading}
          pagination={{ pageSize: 20, showTotal: (t) => `共 ${t} 个职位` }} size="middle"
          locale={{ emptyText: <Empty description="暂无职位数据" /> }} scroll={{ x: 900 }}
          onRow={(record) => ({ onClick: () => showDetail(record), style: { cursor: 'pointer' } })} />
      </Card>

      <Drawer
        title={<Flex align="center" gap={8}><BankOutlined style={{ color: '#1677ff' }} /><span>{selectedJob?.title || '职位详情'}</span></Flex>}
        placement="right" width={520} open={drawerOpen}
        onClose={() => { setDrawerOpen(false); setSelectedJob(null); setJobMatches([]); }}>
        {selectedJob && (<>
          <Descriptions column={1} size="small" bordered style={{ marginBottom: 16 }}>
            <Descriptions.Item label={<><BankOutlined /> 公司</>}>{selectedJob.company || '-'}</Descriptions.Item>
            <Descriptions.Item label={<><EnvironmentOutlined /> 地点</>}>{selectedJob.location || '-'}</Descriptions.Item>
            <Descriptions.Item label={<><DollarOutlined /> 薪资</>}><Text style={{ color: '#722ed1', fontWeight: 500 }}>{selectedJob.salary_range || '-'}</Text></Descriptions.Item>
            <Descriptions.Item label={<><ClockCircleOutlined /> 状态</>}>{selectedJob.status === 'active' ? <Badge status="success" text="活跃中" /> : <Badge status="default" text="已关闭" />}</Descriptions.Item>
            <Descriptions.Item label="行业">{selectedJob.industry ? <Tag>{selectedJob.industry}</Tag> : '-'}</Descriptions.Item>
            <Descriptions.Item label="紧急度">{selectedJob.urgency ? <Tag color={urgencyColor[selectedJob.urgency] || 'default'}>{selectedJob.urgency}</Tag> : '-'}</Descriptions.Item>
            <Descriptions.Item label="创建时间">{selectedJob.created_at ? selectedJob.created_at.slice(0, 10) : '-'}</Descriptions.Item>
          </Descriptions>

          <Title level={5} style={{ fontSize: 13, marginTop: 0 }}><FileTextOutlined /> 职位描述</Title>
          <Card size="small" style={{ borderRadius: 8, marginBottom: 16, background: '#fafafa' }}>
            <Text style={{ fontSize: 12, whiteSpace: 'pre-wrap' }}>{selectedJob.description || '暂无描述'}</Text>
          </Card>

          <Title level={5} style={{ fontSize: 13 }}><TagsOutlined /> 技能要求</Title>
          <Flex wrap="gap" style={{ marginBottom: 16 }}>
            {(selectedJob.required_skills || []).length > 0
              ? selectedJob.required_skills.map((s, i) => <Tag key={i} color="blue">{s.name || s}</Tag>)
              : <Text type="secondary" style={{ fontSize: 12 }}>暂无</Text>}
          </Flex>

          <Divider style={{ margin: '12px 0' }} />
          <Title level={5} style={{ fontSize: 13 }}><ThunderboltOutlined /> 匹配 ({jobMatches.length})</Title>
          <List size="small" loading={matchesLoading} dataSource={jobMatches.slice(0, 10)}
            locale={{ emptyText: <Text type="secondary" style={{ fontSize: 12 }}>暂无匹配</Text> }}
            renderItem={(item) => (
              <List.Item style={{ padding: '8px 0', cursor: 'pointer' }}
                onClick={() => item.candidate_id && navigate('candidates', { id: item.candidate_id })}>
                <Flex justify="space-between" align="center" style={{ width: '100%' }}>
                  <div>
                    <Text style={{ fontSize: 12 }}>{item.candidate_name || item.candidate_id || '未知'}</Text>
                    <Text type="secondary" style={{ fontSize: 11, display: 'block' }}>{(item.overall_score * 100).toFixed(0)}% 匹配度</Text>
                  </div>
                  <Tag color={item.overall_score > 0.8 ? 'green' : item.overall_score > 0.6 ? 'orange' : 'red'}>{(item.overall_score * 100).toFixed(0)}%</Tag>
                </Flex>
              </List.Item>
            )} />

          <Divider style={{ margin: '12px 0' }} />
          <Flex justify="end">
            <Button type="primary" icon={<ThunderboltOutlined />} onClick={() => navigate('match', { jobId: selectedJob.id })} style={{ borderRadius: 6 }}>智能匹配</Button>
          </Flex>
        </>)}
      </Drawer>

      <Modal title={<Flex align="center" gap={8}><PlusOutlined style={{ color: '#1677ff' }} /><Text strong>新建职位</Text></Flex>}
        open={modalOpen} onCancel={() => setModalOpen(false)} onOk={handleCreate} okText="保存" width={560}>
        <Form form={form} layout="vertical" style={{ marginTop: 8 }}>
          <Form.Item name="title" label="职位名称" rules={[{ required: true, message: '请输入职位名称' }]}>
            <Input placeholder="eg. AI 算法工程师" style={{ borderRadius: 6 }} />
          </Form.Item>
          <Form.Item name="company" label="公司名称"><Input placeholder="公司名称" style={{ borderRadius: 6 }} /></Form.Item>
          <Form.Item name="location" label="工作地点"><Input placeholder="杭州·西湖区" style={{ borderRadius: 6 }} /></Form.Item>
          <Form.Item name="salary_range" label="薪资范围"><Input placeholder="40-70K·16薪" style={{ borderRadius: 6 }} /></Form.Item>
          <Form.Item name="description" label="职位描述"><TextArea rows={5} placeholder="职责、要求、任职资格…" style={{ borderRadius: 6 }} /></Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
