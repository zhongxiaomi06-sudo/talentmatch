import React, { useState } from 'react';
import {
  Input, Button, Table, Tag, Typography, Segmented, message,
  Card, Space, Row, Col, Empty, Spin, Flex, Avatar,
  Drawer, Descriptions, Progress, Divider, Tooltip, Badge,
} from 'antd';
import {
  SearchOutlined, ThunderboltOutlined, UserOutlined,
  SolutionOutlined, EnvironmentOutlined, DollarOutlined,
  BankOutlined, BookOutlined, StarOutlined,
  ClockCircleOutlined, MailOutlined, PhoneOutlined,
  TrophyOutlined, EyeOutlined, CheckCircleOutlined,
  FileTextOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text } = Typography;

/* ─── Helpers ─── */
function parseJSON(v) {
  if (!v) return null;
  try { return typeof v === 'string' ? JSON.parse(v) : v; } catch { return null; }
}

function scoreMeta(s) {
  const n = s || 0;
  const bands = [
    { min: 90, color: '#389e0d', bg: '#f6ffed', label: '顶级' },
    { min: 80, color: '#52c41a', bg: '#f6ffed', label: '优秀' },
    { min: 70, color: '#1677ff', bg: '#e6f4ff', label: '良好' },
    { min: 60, color: '#faad14', bg: '#fffbe6', label: '一般' },
    { min: 0,  color: '#ff4d4f', bg: '#fff2f0', label: '待定' },
  ];
  return bands.find(b => n >= b.min) || bands[bands.length - 1];
}

function SkillGroup({ skills }) {
  const skillColorMap = {
    frontend: '#1677ff', backend: '#722ed1', data: '#13c2c2',
    ai: '#eb2f96', cloud: '#fa8c16', mobile: '#52c41a',
    devops: '#fa541c', database: '#2f54eb',
  };
  function color(s) {
    const kw = (s || '').toLowerCase();
    if (/react|vue|angular|html|css|js|ts|javascript|typescript|前端|h5|node|webpack|vite/i.test(kw)) return skillColorMap.frontend;
    if (/java|go|rust|c\+\+|c#|python|spring|django|flask|后端|微服务/i.test(kw)) return skillColorMap.backend;
    if (/spark|flink|hadoop|etl|数据|bi|数仓|sql|hive|presto|clickhouse/i.test(kw)) return skillColorMap.data;
    if (/ai|llm|gpt|bert|transformer|机器学习|深度学习|nlp|cv|推荐|大模型|rag/i.test(kw)) return skillColorMap.ai;
    if (/aws|azure|gcp|k8s|docker|kubernetes|云原生|cloud/i.test(kw)) return skillColorMap.cloud;
    if (/android|ios|flutter|rn|react native|移动端|小程序|swift|kotlin/i.test(kw)) return skillColorMap.mobile;
    if (/ci\/cd|jenkins|gitlab|devops|ansible|terraform|github actions/i.test(kw)) return skillColorMap.devops;
    if (/mysql|postgresql|pg|redis|mongodb|es|elasticsearch|mongo|sqlite|tidb/i.test(kw)) return skillColorMap.database;
    return '#595959';
  }
  const list = Array.isArray(skills) ? skills : parseJSON(skills) || [];
  if (!list.length) return <Text type="secondary" style={{ fontSize: 12 }}>暂无</Text>;
  return (
    <Flex wrap="wrap" gap={4}>
      {list.map(s => (
        <Tag key={s} color={color(s)} style={{ fontSize: 11, borderRadius: 4, margin: 0 }}>{s}</Tag>
      ))}
    </Flex>
  );
}

export default function Search({ navigate }) {
  const [query, setQuery] = useState('');
  const [type, setType] = useState('candidate');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [selectedRowKeys, setSelectedRowKeys] = useState([]);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [detail, setDetail] = useState(null);

  const doSearch = async () => {
    if (!query.trim()) { message.warning('请输入搜索词'); return; }
    setLoading(true);
    setSearched(true);
    setSelectedRowKeys([]);
    setDrawerOpen(false);
    setDetail(null);
    try {
      let data;
      if (type === 'candidate') {
        data = await api.getCandidates(query);
      } else {
        const raw = await api.getJobs('active');
        const rawItems = Array.isArray(raw) ? raw : (raw && Array.isArray(raw.items) ? raw.items : []);
        const q = query.toLowerCase();
        data = rawItems.filter(j =>
          (j.title && j.title.toLowerCase().includes(q)) ||
          (j.company && j.company.toLowerCase().includes(q)) ||
          (j.description && j.description.toLowerCase().includes(q))
        );
      }
      let items = [];
      if (Array.isArray(data)) items = data;
      else if (data && Array.isArray(data.items)) items = data.items;
      else if (data && typeof data === 'object') items = Object.values(data).filter(v => typeof v === 'object' && v);
      setResults(items);
    } catch (e) {
      message.error('搜索失败');
    }
    setLoading(false);
  };

  const openDetail = (record) => {
    setDetail(record);
    setDrawerOpen(true);
  };

  /* ─── Candidate columns ─── */
  const candidateColumns = [
    {
      title: '候选人', dataIndex: 'name', key: 'name', width: 140,
      render: (v, r) => (
        <Flex align="center" gap={8}>
          <Avatar size={28} style={{ background: '#e6f4ff', color: '#1677ff', fontWeight: 600 }}>
            {(v || '?')[0]}
          </Avatar>
          <div>
            <Text strong style={{ fontSize: 13 }}>{v || '-'}</Text>
            {r.current_role && <Text type="secondary" style={{ fontSize: 10, display: 'block', lineHeight: 1.3 }}>{r.current_role}</Text>}
          </div>
        </Flex>
      ),
    },
    {
      title: '公司', dataIndex: 'current_company', key: 'company', width: 130, ellipsis: true,
      render: (v) => v ? <Text style={{ fontSize: 12 }}><BankOutlined style={{ marginRight: 4, color: '#8c8c8c', fontSize: 10 }} />{v}</Text> : <Text type="secondary">-</Text>,
    },
    {
      title: '经验', dataIndex: 'years_experience', key: 'exp', width: 70, align: 'center',
      render: (v) => v != null ? <Tag style={{ fontSize: 10, borderRadius: 4, border: 'none' }}>{v}年</Tag> : <Text type="secondary">-</Text>,
    },
    {
      title: '地点', dataIndex: 'location', key: 'location', width: 90, ellipsis: true,
      render: (v) => v ? <Text style={{ fontSize: 12 }}>{v}</Text> : <Text type="secondary">-</Text>,
    },
    {
      title: '评分', dataIndex: 'ats_score', key: 'score', width: 80, align: 'center',
      sorter: (a, b) => (a.ats_score || 0) - (b.ats_score || 0),
      render: (v) => {
        const s = v || 0;
        const meta = scoreMeta(s);
        return <Badge count={s} style={{ backgroundColor: meta.bg, color: meta.color, fontSize: 11, fontWeight: 600, border: `1px solid ${meta.color}20`, boxShadow: 'none' }} />;
      },
    },
    {
      title: '', key: 'action', width: 50, align: 'center',
      render: (_, r) => <Button type="link" size="small" icon={<EyeOutlined />} onClick={(e) => { e.stopPropagation(); openDetail(r); }} />,
    },
  ];

  /* ─── Job columns ─── */
  const jobColumns = [
    {
      title: '职位名称', dataIndex: 'title', key: 'title',
      render: (v) => <Text strong style={{ fontSize: 13 }}>{v}</Text>,
    },
    {
      title: '公司', dataIndex: 'company', key: 'company',
      render: (v) => v ? <Text style={{ fontSize: 12 }}><BankOutlined style={{ marginRight: 4, color: '#8c8c8c', fontSize: 10 }} />{v}</Text> : '-',
    },
    {
      title: '薪资', dataIndex: 'salary_range', key: 'salary',
      render: (v) => v ? <Text style={{ color: '#722ed1', fontWeight: 500, fontSize: 12 }}>{v}</Text> : '-',
    },
    {
      title: '地点', dataIndex: 'location', key: 'location',
      render: (v) => v || '-',
    },
    {
      title: '状态', dataIndex: 'status', key: 'status', width: 80,
      render: (v) => <Tag color={v === 'active' ? 'green' : 'default'} style={{ borderRadius: 4, fontSize: 10 }}>{v === 'active' ? '活跃' : '关闭'}</Tag>,
    },
  ];

  return (
    <div style={{ maxWidth: 1300, margin: '0 auto' }}>
      {/* Search bar */}
      <Card style={{ borderRadius: 10, marginBottom: 14 }} styles={{ body: { padding: 20 } }}>
        <Flex vertical gap={14}>
          <Segmented
            value={type}
            onChange={(v) => { setType(v); setResults([]); setSearched(false); setDetail(null); setDrawerOpen(false); }}
            size="middle"
            options={[
              { value: 'candidate', label: <><UserOutlined /> 候选人</> },
              { value: 'job', label: <><SolutionOutlined /> 岗位</> },
            ]}
          />
          <Row gutter={8} align="middle">
            <Col flex="auto">
              <Input
                size="large"
                placeholder={type === 'candidate' ? '搜索姓名、公司、技能…' : '搜索职位、公司…'}
                prefix={<SearchOutlined style={{ color: '#bfbfbf' }} />}
                value={query}
                onChange={e => setQuery(e.target.value)}
                onPressEnter={doSearch}
                allowClear
                style={{ borderRadius: 8 }}
              />
            </Col>
            <Col>
              <Button type="primary" size="large" onClick={doSearch} loading={loading} style={{ borderRadius: 8, paddingInline: 24 }}>
                <SearchOutlined /> 搜索
              </Button>
            </Col>
          </Row>
        </Flex>
      </Card>

      {/* Loading */}
      {loading && (
        <Flex justify="center" style={{ padding: 60 }}>
          <Spin tip="搜索中..." size="large" />
        </Flex>
      )}

      {/* Empty */}
      {searched && !loading && results.length === 0 && (
        <Card style={{ borderRadius: 10, textAlign: 'center', padding: 40 }}>
          <Empty description={<span>未找到匹配「<Text strong>{query}</Text>」的{type === 'candidate' ? '候选人' : '职位'}</span>} />
        </Card>
      )}

      {/* Results */}
      {searched && !loading && results.length > 0 && (
        <Card
          style={{ borderRadius: 10 }}
          title={
            <Flex align="center" gap={8}>
              <ThunderboltOutlined style={{ color: '#1677ff' }} />
              <Text style={{ fontSize: 13, fontWeight: 600 }}>搜索结果</Text>
              <Tag color="blue" style={{ borderRadius: 4 }}>{results.length} 条</Tag>
            </Flex>
          }
          styles={{ body: { padding: 0 } }}
        >
          <Table
            dataSource={results}
            columns={type === 'candidate' ? candidateColumns : jobColumns}
            rowKey={(r) => r.id || r._id || r.title || r.name}
            loading={loading}
            pagination={{ pageSize: 20, showTotal: (t) => `共 ${t} 条` }}
            size="middle"
            style={{ borderRadius: 10 }}
            rowSelection={type === 'candidate' ? {
              selectedRowKeys,
              onChange: setSelectedRowKeys,
              type: 'radio',
            } : undefined}
            onRow={type === 'candidate'
              ? (r) => ({ onClick: () => openDetail(r), style: { cursor: 'pointer' } })
              : (r) => ({ onClick: () => openDetail(r), style: { cursor: 'pointer' } })}
          />
        </Card>
      )}

      {/* ─── Detail Drawer (Candidate or Job) ─── */}
      <Drawer
        title={
          detail ? (
            <Flex align="center" gap={10}>
              <Avatar size={36} style={{ background: detail.title ? '#f6ffed' : '#e6f4ff', color: detail.title ? '#52c41a' : '#1677ff', fontWeight: 600 }}>
                {(detail.title || detail.name || '?')[0]}
              </Avatar>
              <div>
                <Text strong style={{ fontSize: 15 }}>{detail.title || detail.name}</Text>
                {(detail.current_role || detail.company) && (
                  <Text type="secondary" style={{ fontSize: 11, display: 'block' }}>
                    {detail.title ? detail.company : detail.current_role + (detail.current_company ? ` @ ${detail.current_company}` : '')}
                  </Text>
                )}
              </div>
            </Flex>
          ) : (type === 'job' ? '职位详情' : '候选人详情')
        }
        placement="right"
        width={560}
        open={drawerOpen}
        onClose={() => { setDrawerOpen(false); setDetail(null); }}
        destroyOnClose
      >
        {detail && detail.title ? (
          /* ── 岗位 Drawer ── */
          <div>
            <Card size="small" style={{ borderRadius: 8, marginBottom: 14, background: '#fafafa', border: '1px solid #f0f0f0' }}>
              <Flex gap={20} wrap="wrap">
                <Descriptions column={2} size="small" style={{ width: '100%' }}>
                  <Descriptions.Item label={<><BankOutlined /> 公司</>}>{detail.company || '-'}</Descriptions.Item>
                  <Descriptions.Item label={<><EnvironmentOutlined /> 地点</>}>{detail.location || '-'}</Descriptions.Item>
                  <Descriptions.Item label={<><DollarOutlined /> 薪资</>}>
                    <Text style={{ color: '#722ed1', fontWeight: 500 }}>{detail.salary_range || '-'}</Text>
                  </Descriptions.Item>
                  <Descriptions.Item label="状态">
                    <Badge status={detail.status === 'active' ? 'success' : 'default'} text={detail.status === 'active' ? '活跃中' : detail.status || '-'} />
                  </Descriptions.Item>
                  <Descriptions.Item label="行业">{detail.industry ? <Tag style={{ fontSize: 11 }}>{detail.industry}</Tag> : '-'}</Descriptions.Item>
                  {detail.urgency && (
                    <Descriptions.Item label="紧急度">
                      <Tag color={detail.urgency === 'high' ? 'red' : detail.urgency === 'medium' ? 'orange' : 'blue'} style={{ fontSize: 11 }}>{detail.urgency}</Tag>
                    </Descriptions.Item>
                  )}
                  <Descriptions.Item label="创建时间">{detail.created_at ? detail.created_at.slice(0, 10) : '-'}</Descriptions.Item>
                </Descriptions>
              </Flex>
            </Card>

            {detail.description && (
              <>
                <Text strong style={{ fontSize: 13, display: 'block', marginBottom: 8 }}><FileTextOutlined /> 职位描述</Text>
                <Card size="small" style={{ borderRadius: 8, marginBottom: 14, background: '#fafafa' }}>
                  <Text style={{ fontSize: 12, whiteSpace: 'pre-wrap' }}>{detail.description}</Text>
                </Card>
              </>
            )}

            <Divider style={{ margin: '12px 0' }} />
            <Flex justify="end" gap={8}>
              <Button onClick={() => navigate?.('jobs')} style={{ borderRadius: 6 }}>查看全部职位</Button>
              <Button type="primary" icon={<ThunderboltOutlined />} onClick={() => navigate?.('match', { jobId: detail.id })} style={{ borderRadius: 6 }}>智能匹配</Button>
            </Flex>
          </div>
        ) : (
          /* ── 候选人 Drawer（现有逻辑）── */
          <div>
            {/* Score */}
            <Card size="small" style={{ borderRadius: 8, background: '#fafafa', border: '1px solid #f0f0f0', marginBottom: 14 }}>
              <Flex gap={20} wrap="wrap">
                <div style={{ textAlign: 'center', minWidth: 70 }}>
                  <Progress
                    type="circle"
                    percent={detail?.ats_score || 0}
                    size={60}
                    strokeColor={scoreMeta(detail?.ats_score).color}
                    trailColor="#f0f0f0"
                    format={p => <span style={{ fontSize: 14, fontWeight: 700, color: scoreMeta(p).color }}>{p}</span>}
                  />
                  <Text type="secondary" style={{ fontSize: 9, display: 'block', marginTop: 2 }}>匹配分</Text>
                </div>
                <div style={{ flex: 1, display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(130px, 1fr))', gap: '8px 16px' }}>
                  {detail?.years_experience != null && (
                    <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>工作经验</Text><Text style={{ fontWeight: 500, fontSize: 13 }}>{detail.years_experience}年</Text></div>
                  )}
                  {detail?.current_company && (
                    <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>当前公司</Text><Text style={{ fontWeight: 500, fontSize: 13 }}><BankOutlined style={{ marginRight: 4, color: '#1677ff', fontSize: 10 }} />{detail.current_company}</Text></div>
                  )}
                  {detail?.location && (
                    <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>所在地</Text><Text style={{ fontWeight: 500, fontSize: 13 }}>{detail.location}</Text></div>
                  )}
                  {(detail?.salary_expected || detail?.expected_salary) && (
                    <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>期望薪资</Text><Text style={{ fontWeight: 500, fontSize: 13, color: '#722ed1' }}>{detail.salary_expected || detail.expected_salary}</Text></div>
                  )}
                  {detail?.email && (
                    <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>邮箱</Text><Text style={{ fontWeight: 500, fontSize: 12 }} copyable>{detail.email}</Text></div>
                  )}
                  {detail?.phone && (
                    <div><Text type="secondary" style={{ fontSize: 10, display: 'block' }}>电话</Text><Text style={{ fontWeight: 500, fontSize: 12 }}>{detail.phone}</Text></div>
                  )}
                </div>
              </Flex>
            </Card>

            {/* Tags */}
            {(detail?.industry_tags?.length > 0 || detail?.tags?.length > 0 || detail?.role_type) && (
              <Flex wrap="wrap" gap={4} style={{ marginBottom: 14 }}>
                {(Array.isArray(detail.industry_tags) ? detail.industry_tags : []).map(t => <Tag key={t} color="gold" style={{ fontSize: 10, borderRadius: 4 }}>{t}</Tag>)}
                {(Array.isArray(detail.tags) ? detail.tags : parseJSON(detail.tags) || []).map(t => <Tag key={t} color="blue" style={{ fontSize: 10, borderRadius: 4 }}>{t}</Tag>)}
                {detail.role_type && <Tag color="purple" style={{ fontSize: 10, borderRadius: 4 }}>{detail.role_type}</Tag>}
              </Flex>
            )}

            <Descriptions column={1} size="small" bordered style={{ marginBottom: 14 }}>
              <Descriptions.Item label={<><BookOutlined /> 教育</>}>
                {(() => {
                  const edu = parseJSON(detail?.education);
                  if (Array.isArray(edu)) return edu.map((e, i) => <Tag key={i} style={{ fontSize: 10 }}>{typeof e === 'object' ? `${e.school || e.institution || ''} ${e.degree || ''}`.trim() : e}</Tag>);
                  return detail?.education || '-';
                })()}
              </Descriptions.Item>
              <Descriptions.Item label={<><StarOutlined /> 技能</>}>
                <SkillGroup skills={detail?.skills} />
              </Descriptions.Item>
              {detail?.career_stability && (
                <Descriptions.Item label="稳定性">{detail.career_stability}</Descriptions.Item>
              )}
              {detail?.company_tier && (
                <Descriptions.Item label="公司梯队"><Tag>{detail.company_tier}</Tag></Descriptions.Item>
              )}
              <Descriptions.Item label={<><ClockCircleOutlined /> 入库时间</>}>
                {detail?.created_at ? detail.created_at.slice(0, 10) : '-'}
              </Descriptions.Item>
            </Descriptions>

            <Divider style={{ margin: '12px 0' }} />
            <Flex justify="end" gap={8}>
              <Button onClick={() => navigate?.('candidates', { id: detail?.id })} style={{ borderRadius: 6 }}>查看完整档案</Button>
              <Button type="primary" icon={<ThunderboltOutlined />} onClick={() => navigate?.('match')} style={{ borderRadius: 6 }}>智能匹配</Button>
            </Flex>
          </div>
        )}
      </Drawer>
    </div>
  );
}
