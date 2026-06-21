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
} from '@ant-design/icons';
import { api } from '../api';

const { Text, Title } = Typography;

/* ─── Color helpers ─── */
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

/* ─── Avatar with antd Avatar ─── */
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

/* ─── NameCell ─── */
function NameCell({ name, sub, score, onClick }) {
  const meta = scoreMeta(score);
  return (
    <Flex align="center" gap={10} style={{ cursor: 'pointer' }} onClick={onClick}>
      <NameAvatar name={name} size={36} />
      <div style={{ lineHeight: 1.3 }}>
        <Flex align="center" gap={6}>
          <Text strong style={{ fontSize: 14, color: '#1a1a1a' }}>
            {name}
          </Text>
          {score !== undefined && (
            <Badge
              count={`${score}分`}
              style={{
                backgroundColor: meta.bg,
                color: meta.color,
                fontSize: 10,
                fontWeight: 600,
                border: `1px solid ${meta.color}20`,
                boxShadow: 'none',
                padding: '0 6px',
                lineHeight: '18px',
                borderRadius: 4,
              }}
            />
          )}
        </Flex>
        {sub && (
          <Text type="secondary" style={{ fontSize: 11, display: 'block', marginTop: 1 }}>
            {sub}
          </Text>
        )}
      </div>
    </Flex>
  );
}

/* ─── Parse helpers ─── */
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

/* ─── Skill category colors ─── */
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

/* ─── CandidateCard ─── */
function CandidateCard({ record, onClick }) {
  const skills = parseSkills(record.skills);
  const score = record.ats_score || 0;
  const meta = scoreMeta(score);
  const borderColor = score >= 80 ? '#52c41a' : score >= 70 ? '#1677ff' : '#f0f0f0';

  return (
    <Card
      hoverable
      style={{
        borderRadius: 10,
        border: `1.5px solid ${borderColor}`,
        transition: 'all 0.25s ease',
        overflow: 'hidden',
      }}
      styles={{
        body: { padding: 0 },
      }}
      onClick={() => onClick(record)}
    >
      {/* Color accent bar */}
      <div style={{ height: 3, background: score >= 80 ? 'linear-gradient(90deg, #52c41a, #73d13d)' : borderColor }} />

      <div style={{ padding: 16 }}>
        {/* Header */}
        <Flex justify="space-between" align="flex-start">
          <NameAvatar name={record.name} size={40} />
          <Progress
            type="circle"
            percent={score}
            size={44}
            strokeColor={meta.color}
            trailColor="#f5f5f5"
            format={p => (
              <span style={{ fontSize: 11, fontWeight: 700, color: meta.color }}>
                {p}
              </span>
            )}
          />
        </Flex>

        {/* Name + role */}
        <div style={{ marginTop: 10 }}>
          <Text strong style={{ fontSize: 15, display: 'block', lineHeight: 1.3 }}>
            {record.name}
          </Text>
          <Text type="secondary" style={{ fontSize: 11, display: 'block', marginTop: 2 }}>
            {record.current_role || '待定'}
            {record.current_role && record.current_company ? ' · ' : ''}
            {record.current_company || ''}
          </Text>
        </div>

        {/* Stats row */}
        <Flex wrap="wrap" gap={8} style={{ marginTop: 10, fontSize: 11, color: '#8c8c8c' }}>
          {record.years_experience && (
            <span><ClockCircleOutlined style={{ marginRight: 3 }} />{record.years_experience}年</span>
          )}
          {record.expected_salary && (
            <span style={{ color: '#722ed1' }}>
              <DollarOutlined style={{ marginRight: 3 }} />{record.expected_salary}
            </span>
          )}
        </Flex>

        {/* Skills */}
        {skills.length > 0 && (
          <Flex wrap="wrap" gap={4} style={{ marginTop: 10 }}>
            {skills.slice(0, 3).map(s => (
              <Tag key={s} color={getSkillColor(s)} style={{ fontSize: 10, borderRadius: 4, margin: 0, lineHeight: '20px' }}>
                {s}
              </Tag>
            ))}
            {skills.length > 3 && (
              <Tooltip title={skills.slice(3).join(', ')}>
                <Tag style={{ fontSize: 10, borderRadius: 4, lineHeight: '20px' }}>+{skills.length - 3}</Tag>
              </Tooltip>
            )}
          </Flex>
        )}

        {/* Location */}
        {record.current_location && (
          <div style={{ marginTop: 10, fontSize: 11, color: '#8c8c8c' }}>
            <EnvironmentOutlined style={{ marginRight: 4 }} />
            {record.current_location}
          </div>
        )}

        {/* Score badge */}
        {score >= 80 && (
          <Flex align="center" gap={4} style={{
            marginTop: 8,
            padding: '4px 8px',
            background: '#f6ffed',
            borderRadius: 6,
            fontSize: 11,
            color: '#52c41a',
            fontWeight: 500,
          }}>
            <CheckCircleOutlined />
            强烈推荐
          </Flex>
        )}
      </div>
    </Card>
  );
}

/* ─── Tab content renderers ─── */
function renderSummary(detail) {
  const highlights = [];
  if (detail.current_role) highlights.push(detail.current_role);
  if (detail.years_experience >= 5) highlights.push(`${detail.years_experience}年行业深耕`);
  const skillCount = parseSkills(detail.skills).length;
  if (skillCount > 5) highlights.push(`${skillCount}项技能覆盖`);
  if (detail.current_company) highlights.push(`${detail.current_company}背景`);

  return (
    <div>
      <Flex wrap="wrap" gap={6} style={{ marginBottom: 12 }}>
        {highlights.map(h => (
          <Tag key={h} color="gold" style={{ fontSize: 11, borderRadius: 4 }}>{h}</Tag>
        ))}
        <Tag color="volcano" style={{ fontSize: 11, borderRadius: 4 }}>
          {detail.highlight_label || '核心候选人'}
        </Tag>
      </Flex>

      <Card
        size="small"
        style={{ background: '#fafafa', borderRadius: 8, border: '1px solid #f0f0f0' }}
      >
        <Text type="secondary" style={{ fontSize: 11, display: 'block', marginBottom: 6 }}>
          AI 职业画像
        </Text>
        <Text style={{ fontSize: 12, color: '#434343', whiteSpace: 'pre-wrap', lineHeight: 1.8 }}>
          {detail.ai_summary || `候选人担任${detail.current_role || '专业'}职位，拥有${detail.years_experience || '-'}年工作经验。${detail.current_company ? `现就职于${detail.current_company}` : ''}。具备较强的${parseSkills(detail.skills).slice(0, 3).join('、') || '专业'}能力，是值得关注的高价值候选人。`}
        </Text>
      </Card>
    </div>
  );
}

function renderSkills(detail) {
  const skills = parseSkills(detail.skills);
  if (!skills.length) return <Empty description="暂无技能数据" />;

  const groups = {};
  const catLabels = {
    frontend: '前端', backend: '后端', data: '数据',
    ai: 'AI/ML', cloud: '云计算', mobile: '移动端',
    devops: 'DevOps', database: '数据库',
  };

  skills.forEach(sk => {
    const color = getSkillColor(sk);
    let cat = '其他';
    for (const [name, c] of Object.entries(skillColorMap)) {
      if (color === c) { cat = name; break; }
    }
    if (!groups[cat]) groups[cat] = [];
    groups[cat].push(sk);
  });

  return (
    <Row gutter={[12, 12]}>
      {Object.entries(groups).map(([cat, items]) => (
        <Col xs={24} sm={12} key={cat}>
          <Card
            size="small"
            title={<Text style={{ fontSize: 12, fontWeight: 600 }}>{catLabels[cat] || cat}</Text>}
            styles={{ body: { padding: 10 } }}
            style={{ borderRadius: 8 }}
          >
            <Flex wrap="wrap" gap={4}>
              {items.map(s => (
                <Tag key={s} color={getSkillColor(s)} style={{ fontSize: 11, borderRadius: 4 }}>{s}</Tag>
              ))}
            </Flex>
          </Card>
        </Col>
      ))}
    </Row>
  );
}

function renderExperience(detail) {
  const exp = parseField(detail.experience) || parseField(detail.work_experience);
  if (!exp || (Array.isArray(exp) && exp.length === 0)) {
    return <Empty description="暂无工作经历数据" />;
  }

  const items = Array.isArray(exp) ? exp : [exp];
  return (
    <div style={{ paddingLeft: 12 }}>
      {items.map((item, i) => (
        <div key={i} style={{
          position: 'relative',
          paddingLeft: 20,
          paddingBottom: i < items.length - 1 ? 20 : 0,
          borderLeft: '2px solid #e8e8e8',
          marginLeft: 6,
        }}>
          <div style={{
            position: 'absolute',
            left: -7,
            top: 4,
            width: 12,
            height: 12,
            borderRadius: '50%',
            background: '#1677ff',
            border: '2px solid #fff',
            boxShadow: '0 0 0 2px #e6f4ff',
          }} />
          <div style={{ marginBottom: 2 }}>
            <Text strong style={{ fontSize: 13 }}>{item.title || item.position || item.role || ''}</Text>
            <Text style={{ fontSize: 12, color: '#595959', marginLeft: 8 }}>
              {item.company || item.organization || ''}
            </Text>
          </div>
          <Text type="secondary" style={{ fontSize: 11, display: 'block', marginBottom: 4 }}>
            {item.start_date || item.start || ''}
            {item.start_date || item.start ? ' — ' : ''}
            {item.end_date || item.end || '至今'}
          </Text>
          {item.description && (
            <Text style={{ fontSize: 12, color: '#595959', whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>
              {item.description}
            </Text>
          )}
        </div>
      ))}
    </div>
  );
}

function renderEducation(detail) {
  const edu = parseField(detail.education);
  if (!edu) {
    return <Empty description="暂无教育背景数据" />;
  }

  const items = Array.isArray(edu) ? edu : [edu];
  return (
    <Row gutter={[12, 12]}>
      {items.map((item, i) => (
        <Col xs={24} sm={12} key={i}>
          <Card
            size="small"
            style={{ borderRadius: 8, borderLeft: '3px solid #1677ff' }}
          >
            <Space direction="vertical" size={2} style={{ width: '100%' }}>
              <Text strong style={{ fontSize: 13 }}>
                <BookOutlined style={{ marginRight: 6, color: '#1677ff' }} />
                {item.school || item.institution || ''}
              </Text>
              <Text style={{ fontSize: 12, color: '#595959' }}>
                {item.major || item.field || ''}
                {item.degree ? ` · ${item.degree}` : ''}
              </Text>
              {item.start_date || item.end_date ? (
                <Text type="secondary" style={{ fontSize: 11 }}>
                  {item.start_date || ''} — {item.end_date || '至今'}
                </Text>
              ) : null}
            </Space>
          </Card>
        </Col>
      ))}
    </Row>
  );
}

/* ═══════════════════════ Main Component ═══════════════════════ */
export default function Candidates({ params, navigate }) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchText, setSearchText] = useState('');
  const [viewMode, setViewMode] = useState('list');
  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [selectedRowKeys, setSelectedRowKeys] = useState([]);
  const [sortBy, setSortBy] = useState('score');

  const loadData = useCallback(() => {
    setLoading(true);
    api.getCandidates(searchText || undefined)
      .then(d => {
        let sorted = d || [];
        if (sortBy === 'score') sorted = [...sorted].sort((a, b) => (b.ats_score || 0) - (a.ats_score || 0));
        else if (sortBy === 'name') sorted = [...sorted].sort((a, b) => (a.name || '').localeCompare(b.name || ''));
        else if (sortBy === 'exp') sorted = [...sorted].sort((a, b) => (b.years_experience || 0) - (a.years_experience || 0));
        setData(sorted);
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

  /* ─── Table columns (York 8-column spec) ─── */
  const tableColumns = [
    {
      title: '姓名',
      dataIndex: 'name',
      key: 'name',
      width: 110,
      fixed: 'left',
      sorter: (a, b) => (a.name || '').localeCompare(b.name || ''),
      render: (v, r) => (
        <a onClick={() => openDetail(r)} style={{ fontWeight: 600, color: '#1677ff', cursor: 'pointer' }}>
          {v || '-'}
        </a>
      ),
    },
    {
      title: '年龄',
      dataIndex: 'age',
      key: 'age',
      width: 60,
      align: 'center',
      sorter: (a, b) => (a.age || 0) - (b.age || 0),
      render: (v) => v != null ? <Text style={{ fontSize: 13 }}>{v}岁</Text> : <Text type="secondary">-</Text>,
    },
    {
      title: '经验',
      dataIndex: 'years_experience',
      key: 'exp',
      width: 70,
      align: 'center',
      sorter: (a, b) => (a.years_experience || 0) - (b.years_experience || 0),
      render: (v) => v != null ? <Tag style={{ fontSize: 11, borderRadius: 4, border: 'none' }}>{v}年</Tag> : <Text type="secondary">-</Text>,
    },
    {
      title: '公司',
      dataIndex: 'current_company',
      key: 'company',
      width: 150,
      ellipsis: true,
      sorter: (a, b) => (a.current_company || '').localeCompare(b.current_company || ''),
      render: (v) => v ? (
        <Text style={{ fontSize: 13 }}>
          <BankOutlined style={{ marginRight: 4, color: '#8c8c8c', fontSize: 11 }} />
          {v}
        </Text>
      ) : <Text type="secondary">-</Text>,
    },
    {
      title: '岗位',
      dataIndex: 'current_role',
      key: 'role',
      width: 130,
      ellipsis: true,
      sorter: (a, b) => (a.current_role || '').localeCompare(b.current_role || ''),
      render: (v, r) => {
        const rt = r.role_type;
        return (
          <Flex vertical gap={1}>
            <Text style={{ fontSize: 13 }}>{v || '-'}</Text>
            {rt && <Text type="secondary" style={{ fontSize: 10 }}>{rt}</Text>}
          </Flex>
        );
      },
    },
    {
      title: '学校',
      dataIndex: 'school',
      key: 'school',
      width: 130,
      ellipsis: true,
      sorter: (a, b) => (a.school || '').localeCompare(b.school || ''),
      render: (v) => v ? (
        <Text style={{ fontSize: 13 }}>
          <BookOutlined style={{ marginRight: 4, color: '#8c8c8c', fontSize: 11 }} />
          {v}
        </Text>
      ) : <Text type="secondary">-</Text>,
    },
    {
      title: '地点',
      dataIndex: 'location',
      key: 'location',
      width: 100,
      ellipsis: true,
      sorter: (a, b) => (a.location || '').localeCompare(b.location || ''),
      render: (v) => v ? (
        <Text style={{ fontSize: 13 }}>
          <EnvironmentOutlined style={{ marginRight: 4, color: '#8c8c8c', fontSize: 11 }} />
          {v}
        </Text>
      ) : <Text type="secondary">-</Text>,
    },
    {
      title: '上传人',
      dataIndex: 'uploaded_by',
      key: 'uploader',
      width: 80,
      ellipsis: true,
      sorter: (a, b) => (a.uploaded_by || '').localeCompare(b.uploaded_by || ''),
      render: (v) => v ? <Text style={{ fontSize: 12 }}>{v}</Text> : <Text type="secondary">-</Text>,
    },
  ];

  /* ─── Stats helpers ─── */
  const highScore = data.filter(d => (d.ats_score || 0) >= 80).length;
  const goodScore = data.filter(d => {
    const s = d.ats_score || 0;
    return s >= 60 && s < 80;
  }).length;
  const avgScore = data.length
    ? Math.round(data.reduce((a, d) => a + (d.ats_score || 0), 0) / data.length)
    : 0;

  /* ─── Render ─── */
  return (
    <div style={{ maxWidth: 1400, margin: '0 auto' }}>
      {/* ── Stats row ── */}
      <Row gutter={[14, 14]} style={{ marginBottom: 14 }}>
        <Col xs={12} sm={6} lg={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Flex align="center" gap={12}>
              <Avatar size={40} icon={<TeamOutlined />} style={{ background: '#e6f4ff', color: '#1677ff' }} />
              <div>
                <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>总候选人</Text>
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
                <Text strong style={{ fontSize: 20, color: avgScore >= 60 ? '#52c41a' : '#faad14' }}>
                  {avgScore}
                </Text>
              </div>
            </Flex>
          </Card>
        </Col>
      </Row>

      {/* ── Toolbar ── */}
      <Card
        style={{ borderRadius: 10, marginBottom: 14 }}
        styles={{ body: { padding: '12px 16px' } }}
      >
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
              <Button
                size="small"
                icon={<ReloadOutlined />}
                onClick={loadData}
              >
                刷新
              </Button>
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

      {/* ── Content ── */}
      {viewMode === 'list' ? (
        <Card
          style={{ borderRadius: 10 }}
          styles={{ body: { padding: 0 } }}
        >
          <Table
            dataSource={data}
            columns={tableColumns}
            rowKey={r => r.id || r._id || r.name}
            loading={loading}
            size="middle"
            locale={{ emptyText: <Empty description="暂无候选人数据" /> }}
            pagination={{
              pageSize: 20,
              showTotal: (total, range) => `${range[0]}-${range[1]} / 共 ${total} 人`,
              showSizeChanger: true,
              pageSizeOptions: ['10', '20', '50'],
            }}
            rowSelection={{
              selectedRowKeys,
              onChange: setSelectedRowKeys,
            }}
            onRow={r => ({ onClick: () => openDetail(r), style: { cursor: 'pointer' } })}
            scroll={{ x: 860 }}
            style={{ borderRadius: 10 }}
          />
        </Card>
      ) : (
        <Spin spinning={loading}>
          <Row gutter={[14, 14]}>
            {data.map(r => (
              <Col xs={24} sm={12} lg={8} xl={6} key={r.id || r._id || r.name}>
                <CandidateCard record={r} onClick={openDetail} />
              </Col>
            ))}
          </Row>
          {data.length === 0 && !loading && (
            <Card style={{ borderRadius: 10 }}>
              <Empty description="暂无候选人数据" />
            </Card>
          )}
        </Spin>
      )}

      {/* ── Detail Modal ── */}
      <Modal
        title={
          detail ? (
            <Flex align="center" gap={12}>
              <NameAvatar name={detail.name} size={40} />
              <div>
                <Text strong style={{ fontSize: 16 }}>{detail.name}</Text>
                <div>
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    {detail.current_role || ''}
                    {detail.current_role && detail.current_company ? ' @ ' : ''}
                    {detail.current_company || ''}
                  </Text>
                </div>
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
          {detail && (<><div>
              {/* Score + Info Bar */}
              <Card
                size="small"
                style={{ borderRadius: 8, background: '#fafafa', border: '1px solid #f0f0f0', marginBottom: 16 }}
                styles={{ body: { padding: 16 } }}
              >
                <Flex gap={24} wrap="wrap">
                  <div style={{ textAlign: 'center', minWidth: 80 }}>
                    <Progress
                      type="circle"
                      percent={detail.ats_score || 0}
                      size={64}
                      strokeColor={scoreMeta(detail.ats_score).color}
                      trailColor="#f0f0f0"
                      format={p => (
                        <Flex vertical align="center" style={{ lineHeight: 1.1, marginTop: 2 }}>
                          <span style={{ fontSize: 16, fontWeight: 700, color: scoreMeta(p).color }}>{p}</span>
                          <span style={{ fontSize: 9, color: '#8c8c8c' }}>分</span>
                        </Flex>
                      )}
                    />
                  </div>
                  <div style={{
                    flex: 1,
                    display: 'grid',
                    gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))',
                    gap: '10px 20px',
                  }}>
                    {detail.years_experience && (
                      <div>
                        <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>工作经验</Text>
                        <Text style={{ fontWeight: 500, fontSize: 13 }}>{detail.years_experience}年</Text>
                      </div>
                    )}
                    {detail.current_company && (
                      <div>
                        <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>当前公司</Text>
                        <Text style={{ fontWeight: 500, fontSize: 13 }}>
                          <BankOutlined style={{ marginRight: 4, color: '#1677ff', fontSize: 11 }} />
                          {detail.current_company}
                        </Text>
                      </div>
                    )}
                    {detail.current_location && (
                      <div>
                        <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>所在地</Text>
                        <Text style={{ fontWeight: 500, fontSize: 13 }}>
                          <EnvironmentOutlined style={{ marginRight: 4, color: '#8c8c8c', fontSize: 11 }} />
                          {detail.current_location}
                        </Text>
                      </div>
                    )}
                    {detail.expected_salary && (
                      <div>
                        <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>期望薪资</Text>
                        <Text style={{ fontWeight: 500, fontSize: 13, color: '#722ed1' }}>
                          <DollarOutlined style={{ marginRight: 4, fontSize: 11 }} />
                          {detail.expected_salary}
                        </Text>
                      </div>
                    )}
                    {detail.email && (
                      <div>
                        <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>邮箱</Text>
                        <Text style={{ fontWeight: 500, fontSize: 13 }}>{detail.email}</Text>
                      </div>
                    )}
                    {detail.phone && (
                      <div>
                        <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>电话</Text>
                        <Text style={{ fontWeight: 500, fontSize: 13 }}>{detail.phone}</Text>
                      </div>
                    )}
                  </div>
                </Flex>
              </Card>

              {/* ── 单页详情（York要求）── */}
              <div style={{ marginTop: 16 }}>
                {/* 人才标签 */}
                <Card size="small" title={<span><StarOutlined style={{ marginRight: 4 }} />人才标签</span>}
                  style={{ borderRadius: 8, marginBottom: 12 }}
                  styles={{ body: { padding: '12px 16px' } }}>
                  {detail.tags && parseField(detail.tags).length > 0 ? (
                    <Flex wrap="wrap" gap={6}>
                      {parseField(detail.tags).map((t, i) => (
                        <Tag key={i} color="blue" style={{ fontSize: 12, borderRadius: 4 }}>{t}</Tag>
                      ))}
                    </Flex>
                  ) : (
                    <Text type="secondary" style={{ fontSize: 12 }}>暂未打标 — 可在编辑中添加</Text>
                  )}
                </Card>

                {/* 基本信息 */}
                <Card size="small" title={<span><UserOutlined style={{ marginRight: 4 }} />基本信息</span>}
                  style={{ borderRadius: 8, marginBottom: 12 }}
                  styles={{ body: { padding: '12px 16px' } }}>
                  <Descriptions size="small" column={2} colon={false}>
                    {detail.age != null && <Descriptions.Item label="年龄">{detail.age}岁</Descriptions.Item>}
                    {detail.school && <Descriptions.Item label="学校">{detail.school}</Descriptions.Item>}
                    {detail.role_type && <Descriptions.Item label="工种"><Tag color="purple">{detail.role_type}</Tag></Descriptions.Item>}
                    {detail.company_tier && <Descriptions.Item label="公司梯队"><Tag color="gold">{detail.company_tier}</Tag></Descriptions.Item>}
                    {detail.uploaded_by && <Descriptions.Item label="上传人">{detail.uploaded_by}</Descriptions.Item>}
                    {detail.email && <Descriptions.Item label="邮箱">{detail.email}</Descriptions.Item>}
                    {detail.phone && <Descriptions.Item label="电话">{detail.phone}</Descriptions.Item>}
                  </Descriptions>
                </Card>

                {/* 职业画像 */}
                <Card size="small" title={<span><TrophyOutlined style={{ marginRight: 4 }} />职业画像</span>}
                  style={{ borderRadius: 8, marginBottom: 12 }}
                  styles={{ body: { padding: '12px 16px' } }}>
                  {renderSummary(detail)}
                </Card>

                {/* 技能 */}
                <Card size="small" title={<span><StarOutlined style={{ marginRight: 4 }} />技能</span>}
                  style={{ borderRadius: 8, marginBottom: 12 }}
                  styles={{ body: { padding: '12px 16px' } }}>
                  {renderSkills(detail)}
                </Card>

                {/* 工作经历 */}
                <Card size="small" title={<span><BookOutlined style={{ marginRight: 4 }} />工作经历</span>}
                  style={{ borderRadius: 8, marginBottom: 12 }}
                  styles={{ body: { padding: '12px 16px' } }}>
                  {renderExperience(detail)}
                </Card>

                {/* 教育背景 */}
                <Card size="small" title={<span><BankOutlined style={{ marginRight: 4 }} />教育背景</span>}
                  style={{ borderRadius: 8, marginBottom: 12 }}
                  styles={{ body: { padding: '12px 16px' } }}>
                  {renderEducation(detail)}
                </Card>
              </div></>)}
        </Spin>
      </Modal>
    </div>
  );
}
