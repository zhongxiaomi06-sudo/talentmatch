import React, { useState, useEffect, useCallback } from 'react';
import {
  Table, Button, Modal, Tag, Spin, Typography,
  Space, Tooltip, Empty, Tabs, Avatar, Divider,
  Select, Radio, message, Row, Col, Card,
  Input, Descriptions, Progress, Flex, Badge,
} from 'antd';
import {
  SearchOutlined, ReloadOutlined, PlusOutlined,
  UserOutlined, MailOutlined, PhoneOutlined,
  EnvironmentOutlined, BankOutlined, DollarOutlined,
  TrophyOutlined, BookOutlined, StarOutlined,
  TeamOutlined, ClockCircleOutlined,
  AppstoreOutlined, UnorderedListOutlined,
  EyeOutlined, DeleteOutlined, CheckCircleOutlined,
  FilterOutlined, SortAscendingOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text } = Typography;

const SCORE_COLORS = [
  { min: 90, color: '#389e0d', bg: '#f6ffed', label: '顶级' },
  { min: 80, color: '#52c41a', bg: '#f6ffed', label: '优秀' },
  { min: 70, color: '#1677ff', bg: '#e6f4ff', label: '良好' },
  { min: 60, color: '#faad14', bg: '#fffbe6', label: '一般' },
  { min: 0,  color: '#ff4d4f', bg: '#fff2f0', label: '待定' },
];

function scoreMeta(s) {
  const n = s || 0;
  return SCORE_COLORS.find(c => n >= c.min) || SCORE_COLORS[SCORE_COLORS.length - 1];
}

function NameAvatar({ name, size = 32 }) {
  const initial = (name || '?')[0].toUpperCase();
  const hue = name ? name.charCodeAt(0) * 37 % 360 : 200;
  return (
    <Avatar
      size={size}
      style={{
        backgroundColor: `hsl(${hue}, 42%, 88%)`,
        color: `hsl(${hue}, 55%, 30%)`,
        fontWeight: 600,
        fontSize: size * 0.4,
        flexShrink: 0,
        border: '2px solid #fff',
        boxShadow: '0 2px 4px rgba(0,0,0,0.06)',
      }}
    >
      {initial}
    </Avatar>
  );
}

function parseSkills(v) {
  try {
    const p = typeof v === 'string' ? JSON.parse(v) : v;
    return Array.isArray(p) ? p : [];
  } catch { return []; }
}
function parseField(v) {
  try { return typeof v === 'string' ? JSON.parse(v) : v; }
  catch { return null; }
}

const skillColorMap = {
  frontend: '#1677ff', backend: '#722ed1', data: '#13c2c2',
  ai: '#eb2f96', cloud: '#fa8c16', mobile: '#52c41a',
  devops: '#fa541c', database: '#2f54eb',
};

function getSkillColor(skill) {
  const kw = (skill || '').toLowerCase();
  const match = (keywords) => keywords.some(k => kw.includes(k));
  if (match(['react','vue','angular','html','css','js','ts','javascript','typescript','前端','h5','css3','node','webpack','vite'])) return skillColorMap.frontend;
  if (match(['java','go','rust','c++','c#','python','spring','django','flask','后端','微服务'])) return skillColorMap.backend;
  if (match(['spark','flink','hadoop','etl','数据','bi','数仓','sql','hive','presto','clickhouse'])) return skillColorMap.data;
  if (match(['ai','llm','gpt','bert','transformer','机器学习','深度学习','nlp','cv','推荐','大模型','rag'])) return skillColorMap.ai;
  if (match(['aws','azure','gcp','k8s','docker','kubernetes','云原生','cloud'])) return skillColorMap.cloud;
  if (match(['android','ios','flutter','rn','react native','移动端','小程序','swift','kotlin'])) return skillColorMap.mobile;
  if (match(['ci/cd','jenkins','gitlab','devops','ansible','terraform','github actions'])) return skillColorMap.devops;
  if (match(['mysql','postgresql','pg','redis','mongodb','es','elasticsearch','mongo','sqlite','tidb'])) return skillColorMap.database;
  return '#595959';
}

export default function MyCandidates({ navigate }) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchText, setSearchText] = useState('');
  const [viewMode, setViewMode] = useState('list');
  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [sortBy, setSortBy] = useState('score');

  const loadData = useCallback(() => {
    setLoading(true);
    api.getMyCandidates()
      .then(d => {
        let items = [];
        if (Array.isArray(d)) items = d;
        else if (d && Array.isArray(d.items)) items = d.items;
        else if (d && typeof d === 'object') items = Object.values(d).filter(v => typeof v === 'object' && v && v.name);

        // client-side search
        if (searchText) {
          const q = searchText.toLowerCase();
          items = items.filter(c =>
            (c.name && c.name.toLowerCase().includes(q)) ||
            (c.current_company && c.current_company.toLowerCase().includes(q)) ||
            (c.current_role && c.current_role.toLowerCase().includes(q)) ||
            (c.skills && String(c.skills).toLowerCase().includes(q))
          );
        }

        if (sortBy === 'score') items = [...items].sort((a, b) => (b.ats_score || 0) - (a.ats_score || 0));
        else if (sortBy === 'name') items = [...items].sort((a, b) => (a.name || '').localeCompare(b.name || ''));
        else if (sortBy === 'exp') items = [...items].sort((a, b) => (b.years_experience || 0) - (a.years_experience || 0));
        setData(items);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [searchText, sortBy]);

  useEffect(() => { loadData(); }, [loadData]);

  const openDetail = useCallback(async (record) => {
    setDetail(record);
    setDetailLoading(true);
    try {
      const full = await api.getCandidate(record.id || record._id);
      if (full) setDetail(full);
    } catch { /* use existing data */ }
    setDetailLoading(false);
  }, []);

  const tableColumns = [
    { title: '姓名', dataIndex: 'name', key: 'name', width: 110, fixed: 'left',
      sorter: (a, b) => (a.name || '').localeCompare(b.name || ''),
      render: (v, r) => <a onClick={() => openDetail(r)} style={{ fontWeight: 600, color: '#1677ff', cursor: 'pointer' }}>{v || '-'}</a> },
    { title: '年龄', dataIndex: 'age', key: 'age', width: 60, align: 'center',
      sorter: (a, b) => (a.age || 0) - (b.age || 0),
      render: (v) => v != null ? <Text style={{ fontSize: 13 }}>{v}岁</Text> : <Text type="secondary">-</Text> },
    { title: '经验', dataIndex: 'years_experience', key: 'exp', width: 70, align: 'center',
      sorter: (a, b) => (a.years_experience || 0) - (b.years_experience || 0),
      render: (v) => v != null ? <Tag style={{ fontSize: 11, borderRadius: 4, border: 'none' }}>{v}年</Tag> : <Text type="secondary">-</Text> },
    { title: '公司', dataIndex: 'current_company', key: 'company', width: 150, ellipsis: true,
      sorter: (a, b) => (a.current_company || '').localeCompare(b.current_company || ''),
      render: (v) => v ? <Text style={{ fontSize: 13 }}><BankOutlined style={{ marginRight: 4, color: '#8c8c8c', fontSize: 11 }} />{v}</Text> : <Text type="secondary">-</Text> },
    { title: '岗位', dataIndex: 'current_role', key: 'role', width: 130, ellipsis: true,
      sorter: (a, b) => (a.current_role || '').localeCompare(b.current_role || ''),
      render: (v, r) => <Flex vertical gap={1}><Text style={{ fontSize: 13 }}>{v || '-'}</Text>{r.role_type && <Text type="secondary" style={{ fontSize: 10 }}>{r.role_type}</Text>}</Flex> },
    { title: '学校', dataIndex: 'school', key: 'school', width: 130, ellipsis: true,
      sorter: (a, b) => (a.school || '').localeCompare(b.school || ''),
      render: (v) => v ? <Text style={{ fontSize: 13 }}><BookOutlined style={{ marginRight: 4, color: '#8c8c8c', fontSize: 11 }} />{v}</Text> : <Text type="secondary">-</Text> },
    { title: '地点', dataIndex: 'location', key: 'location', width: 100, ellipsis: true,
      sorter: (a, b) => (a.location || '').localeCompare(b.location || ''),
      render: (v) => v ? <Text style={{ fontSize: 13 }}><EnvironmentOutlined style={{ marginRight: 4, color: '#8c8c8c', fontSize: 11 }} />{v}</Text> : <Text type="secondary">-</Text> },
    { title: '上传人', dataIndex: 'uploaded_by', key: 'uploader', width: 80, ellipsis: true,
      sorter: (a, b) => (a.uploaded_by || '').localeCompare(b.uploaded_by || ''),
      render: (v) => v ? <Text style={{ fontSize: 12 }}>{v}</Text> : <Text type="secondary">-</Text> },
  ];

  const highScore = data.filter(d => (d.ats_score || 0) >= 80).length;
  const goodScore = data.filter(d => { const s = d.ats_score || 0; return s >= 60 && s < 80; }).length;
  const avgScore = data.length ? Math.round(data.reduce((a, d) => a + (d.ats_score || 0), 0) / data.length) : 0;

  return (
    <div style={{ maxWidth: 1400, margin: '0 auto' }}>
      <Row gutter={[14, 14]} style={{ marginBottom: 14 }}>
        <Col xs={12} sm={6} lg={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Flex align="center" gap={12}>
              <Avatar size={40} icon={<TeamOutlined />} style={{ background: '#e6f4ff', color: '#1677ff' }} />
              <div>
                <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>我的人才</Text>
                <Text strong style={{ fontSize: 20 }}>{data.length}</Text>
              </div>
            </Flex>
          </Card>
        </Col>
        <Col xs={12} sm={6} lg={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Flex align="center" gap={12}>
              <Avatar size={40} icon={<StarOutlined />} style={{ background: '#f6ffed', color: '#52c41a' }} />
              <div>
                <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>优秀 (80+)</Text>
                <Text strong style={{ fontSize: 20 }}>{highScore}</Text>
              </div>
            </Flex>
          </Card>
        </Col>
        <Col xs={12} sm={6} lg={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Flex align="center" gap={12}>
              <Avatar size={40} icon={<CheckCircleOutlined />} style={{ background: '#fff7e6', color: '#fa8c16' }} />
              <div>
                <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>合格 (60-79)</Text>
                <Text strong style={{ fontSize: 20 }}>{goodScore}</Text>
              </div>
            </Flex>
          </Card>
        </Col>
        <Col xs={12} sm={6} lg={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Flex align="center" gap={12}>
              <Avatar size={40} icon={<TrophyOutlined />} style={{ background: '#f9f0ff', color: '#722ed1' }} />
              <div>
                <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>平均匹配分</Text>
                <Text strong style={{ fontSize: 20, color: avgScore >= 60 ? '#52c41a' : '#faad14' }}>{avgScore}</Text>
              </div>
            </Flex>
          </Card>
        </Col>
      </Row>

      <Card style={{ borderRadius: 10, marginBottom: 14 }} styles={{ body: { padding: '12px 16px' } }}>
        <Row justify="space-between" align="middle" gutter={[12, 12]}>
          <Col xs={24} sm={12} md={8}>
            <Input
              placeholder="搜索姓名、公司、技能..."
              prefix={<SearchOutlined style={{ color: '#bfbfbf' }} />}
              value={searchText}
              onChange={e => setSearchText(e.target.value)}
              allowClear
              style={{ borderRadius: 6 }}
            />
          </Col>
          <Col>
            <Flex wrap="wrap" gap={8} align="center">
              <Select
                value={sortBy}
                onChange={setSortBy}
                style={{ width: 120 }}
                size="small"
                options={[
                  { value: 'score', label: '按匹配分' },
                  { value: 'name', label: '按姓名' },
                  { value: 'exp', label: '按经验' },
                ]}
                prefix={<SortAscendingOutlined />}
              />
              <Button size="small" icon={<ReloadOutlined />} onClick={loadData}>刷新</Button>
              <Button type="primary" ghost size="small" icon={<PlusOutlined />} onClick={() => navigate('batch')}>上传简历</Button>
              <Radio.Group
                value={viewMode}
                onChange={e => setViewMode(e.target.value)}
                size="small"
                buttonStyle="solid"
                optionType="button"
                options={[
                  { label: <><UnorderedListOutlined /> 列表</>, value: 'list' },
                  { label: <><AppstoreOutlined /> 卡片</>, value: 'card' },
                ]}
              />
            </Flex>
          </Col>
        </Row>
      </Card>

      {viewMode === 'list' ? (
        <Card style={{ borderRadius: 10 }} styles={{ body: { padding: 0 } }}>
          <Table
            dataSource={data}
            columns={tableColumns}
            rowKey={r => r.id || r._id || r.name}
            loading={loading}
            size="middle"
            locale={{ emptyText: <Empty description="暂无候选人数据，请先上传简历" /> }}
            pagination={{ pageSize: 20, showTotal: (total, range) => `${range[0]}-${range[1]} / 共 ${total} 人`, showSizeChanger: true, pageSizeOptions: ['10', '20', '50'] }}
            onRow={r => ({ onClick: () => openDetail(r), style: { cursor: 'pointer' } })}
            scroll={{ x: 860 }}
          />
        </Card>
      ) : (
        <Spin spinning={loading}>
          <Row gutter={[14, 14]}>
            {data.map(r => (
              <Col xs={24} sm={12} lg={8} xl={6} key={r.id || r._id || r.name}>
                <Card
                  hoverable
                  style={{ borderRadius: 10, border: `1.5px solid ${(r.ats_score || 0) >= 80 ? '#52c41a' : (r.ats_score || 0) >= 70 ? '#1677ff' : '#f0f0f0'}`, transition: 'all 0.25s ease', overflow: 'hidden' }}
                  styles={{ body: { padding: 0 } }}
                  onClick={() => openDetail(r)}
                >
                  <div style={{ height: 3, background: (r.ats_score || 0) >= 80 ? 'linear-gradient(90deg, #52c41a, #73d13d)' : '#f0f0f0' }} />
                  <div style={{ padding: 16 }}>
                    <Flex justify="space-between" align="flex-start">
                      <NameAvatar name={r.name} size={40} />
                      <Progress type="circle" percent={r.ats_score || 0} size={44} strokeColor={scoreMeta(r.ats_score).color} trailColor="#f5f5f5" format={p => <span style={{ fontSize: 11, fontWeight: 700, color: scoreMeta(p).color }}>{p}</span>} />
                    </Flex>
                    <div style={{ marginTop: 10 }}>
                      <Text strong style={{ fontSize: 15, display: 'block', lineHeight: 1.3 }}>{r.name}</Text>
                      <Text type="secondary" style={{ fontSize: 11, display: 'block', marginTop: 2 }}>{r.current_role || '待定'}{r.current_role && r.current_company ? ' · ' : ''}{r.current_company || ''}</Text>
                    </div>
                  </div>
                </Card>
              </Col>
            ))}
          </Row>
          {data.length === 0 && !loading && <Card style={{ borderRadius: 10 }}><Empty description="暂无候选人数据，请先上传简历" /></Card>}
        </Spin>
      )}

      <Modal
        title={
          detail ? (
            <Flex align="center" gap={12}>
              <NameAvatar name={detail.name} size={40} />
              <div>
                <Text strong style={{ fontSize: 16 }}>{detail.name}</Text>
                <div><Text type="secondary" style={{ fontSize: 12 }}>{detail.current_role || ''}{detail.current_role && detail.current_company ? ' @ ' : ''}{detail.current_company || ''}</Text></div>
              </div>
            </Flex>
          ) : '候选人详情'
        }
        open={!!detail || detailLoading}
        onCancel={() => setDetail(null)}
        footer={null}
        width={800}
        styles={{ body: { padding: '16px 20px', maxHeight: '70vh', overflowY: 'auto' } }}
        destroyOnClose
      >
        <Spin spinning={detailLoading}>
          {detail && (
            <div>
              <Card size="small" style={{ borderRadius: 8, background: '#fafafa', border: '1px solid #f0f0f0', marginBottom: 16 }} styles={{ body: { padding: 16 } }}>
                <Flex gap={24} wrap="wrap">
                  <div style={{ textAlign: 'center', minWidth: 80 }}>
                    <Progress type="circle" percent={detail.ats_score || 0} size={64} strokeColor={scoreMeta(detail.ats_score).color} trailColor="#f0f0f0" format={p => <Flex vertical align="center" style={{ lineHeight: 1.1, marginTop: 2 }}><span style={{ fontSize: 16, fontWeight: 700, color: scoreMeta(p).color }}>{p}</span><span style={{ fontSize: 9, color: '#8c8c8c' }}>分</span></Flex>} />
                  </div>
                  <div style={{ flex: 1, display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))', gap: '10px 20px' }}>
                    {detail.years_experience && <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>工作经验</Text><Text style={{ fontWeight: 500, fontSize: 13 }}>{detail.years_experience}年</Text></div>}
                    {detail.current_company && <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>当前公司</Text><Text style={{ fontWeight: 500, fontSize: 13 }}><BankOutlined style={{ marginRight: 4, color: '#1677ff', fontSize: 11 }} />{detail.current_company}</Text></div>}
                    {detail.location && <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>所在地</Text><Text style={{ fontWeight: 500, fontSize: 13 }}><EnvironmentOutlined style={{ marginRight: 4, color: '#8c8c8c', fontSize: 11 }} />{detail.location}</Text></div>}
                    {(detail.salary_expected || detail.expected_salary) && <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>期望薪资</Text><Text style={{ fontWeight: 500, fontSize: 13, color: '#722ed1' }}><DollarOutlined style={{ marginRight: 4, fontSize: 11 }} />{detail.salary_expected || detail.expected_salary}</Text></div>}
                    {detail.email && <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>邮箱</Text><Text style={{ fontWeight: 500, fontSize: 13 }}>{detail.email}</Text></div>}
                    {detail.phone && <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>电话</Text><Text style={{ fontWeight: 500, fontSize: 13 }}>{detail.phone}</Text></div>}
                  </div>
                </Flex>
              </Card>

              <Tabs
                defaultActiveKey="summary"
                items={[
                  { key: 'summary', label: <span><TrophyOutlined style={{ marginRight: 4 }} />职业画像</span>, children: <div><Text style={{ fontSize: 12, color: '#434343', whiteSpace: 'pre-wrap', lineHeight: 1.8 }}>{detail.ai_summary || `候选人担任${detail.current_role || '专业'}职位，拥有${detail.years_experience || '-'}年工作经验。`}</Text></div> },
                  { key: 'skills', label: <span><StarOutlined style={{ marginRight: 4 }} />技能标签</span>, children: <Flex wrap="wrap" gap={4}>{(parseSkills(detail.skills)).map(s => <Tag key={s} color={getSkillColor(s)} style={{ fontSize: 11, borderRadius: 4 }}>{s}</Tag>)}</Flex> },
                ]}
              />
              <Divider style={{ margin: '12px 0' }} />
              <Flex justify="end">
                <Button type="primary" icon={<ThunderboltOutlined />} onClick={() => navigate('match')} style={{ borderRadius: 6 }}>智能匹配</Button>
              </Flex>
            </div>
          )}
        </Spin>
      </Modal>
    </div>
  );
}
