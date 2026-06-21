import React, { useState, useEffect, useCallback } from 'react';
import {
  Table, Button, Tag, Spin, Typography,
  Space, Tooltip, Empty,
  Select, message, Row, Col, Card,
  Input, Progress, Flex, Badge,
  Drawer, Descriptions, Divider, Popconfirm, Segmented,
} from 'antd';
import {
  SearchOutlined, ReloadOutlined,
  UserOutlined, MailOutlined, PhoneOutlined,
  EnvironmentOutlined, BankOutlined, DollarOutlined,
  TrophyOutlined, BookOutlined, StarOutlined,
  TeamOutlined, ClockCircleOutlined,
  EyeOutlined, TagOutlined,
  FilterOutlined,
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

/* ─── Role type colors ─── */
const ROLE_COLORS = {
  '算法': '#eb2f96', 'AI': '#eb2f96',
  '后端': '#722ed1', '前端': '#1677ff',
  '产品': '#13c2c2', '数据': '#fa8c16',
  '全栈': '#52c41a', '运维': '#fa541c',
  '测试': '#2f54eb', '管理': '#d4380d', '安全': '#531dab',
  '其他': '#595959',
};

function roleColor(rt) { return ROLE_COLORS[rt] || '#595959'; }

/* ─── NameAvatar ─── */
function NameAvatar({ name, size = 32 }) {
  const initial = (name || '?')[0].toUpperCase();
  const hue = name ? name.charCodeAt(0) * 37 % 360 : 200;
  return (
    <div style={{
      width: size, height: size, borderRadius: '50%',
      backgroundColor: `hsl(${hue}, 42%, 88%)`,
      color: `hsl(${hue}, 55%, 30%)`,
      fontWeight: 600, fontSize: size * 0.4,
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      flexShrink: 0, border: '2px solid #fff',
      boxShadow: '0 2px 4px rgba(0,0,0,0.06)',
    }}>{initial}</div>
  );
}

/* ─── Parse helpers ─── */
function parseSkills(v) {
  try { const p = typeof v === 'string' ? JSON.parse(v) : v; return Array.isArray(p) ? p : []; }
  catch { return []; }
}
function parseField(v) {
  try { return typeof v === 'string' ? JSON.parse(v) : v; }
  catch { return null; }
}
function computeAge(birthday) {
  if (!birthday) return null;
  try {
    const b = new Date(birthday);
    const today = new Date();
    let age = today.getFullYear() - b.getFullYear();
    const m = today.getMonth() - b.getMonth();
    if (m < 0 || (m === 0 && today.getDate() < b.getDate())) age--;
    return age > 0 && age < 100 ? age : null;
  } catch { return null; }
}

/* ─── Skill color ─── */
function getSkillColor(skill) {
  const kw = (skill || '').toLowerCase();
  const m = (ks) => ks.some(k => kw.includes(k));
  if (m(['react','vue','angular','html','css','js','ts','javascript','typescript','前端','h5','css3','node','webpack','vite'])) return '#1677ff';
  if (m(['java','go','rust','c++','c#','python','spring','django','flask','后端','微服务'])) return '#722ed1';
  if (m(['spark','flink','hadoop','etl','数据','bi','数仓','sql','hive','presto','clickhouse'])) return '#13c2c2';
  if (m(['ai','llm','gpt','bert','transformer','机器学习','深度学习','nlp','cv','推荐','大模型','rag'])) return '#eb2f96';
  if (m(['aws','azure','gcp','k8s','docker','kubernetes','云原生','cloud'])) return '#fa8c16';
  if (m(['android','ios','flutter','rn','react native','移动端','小程序','swift','kotlin'])) return '#52c41a';
  if (m(['ci/cd','jenkins','gitlab','devops','ansible','terraform'])) return '#fa541c';
  if (m(['mysql','postgresql','pg','redis','mongodb','es','elasticsearch','mongo','sqlite','tidb'])) return '#2f54eb';
  return '#595959';
}

/* ─── Drawer: 单页详情 ─── */
function CandidateDrawer({ open, detail, loading, onClose, onTagSave }) {
  const [newTag, setNewTag] = useState('');
  const [tags, setTags] = useState([]);

  useEffect(() => {
    if (detail) {
      const t = detail.tags;
      setTags(typeof t === 'string' ? (() => { try { return JSON.parse(t); } catch { return []; } })() : (Array.isArray(t) ? t : []));
    }
  }, [detail]);

  if (!detail) return null;

  const meta = scoreMeta(detail.ats_score || 0);
  const age = detail.birthday ? computeAge(detail.birthday) : (detail.age || null);
  const edu = parseField(detail.education);
  const work = parseField(detail.work_experience);
  const skills = parseSkills(detail.skills);

  const handleAddTag = () => {
    const t = newTag.trim();
    if (t && !tags.includes(t)) {
      const updated = [...tags, t];
      setTags(updated);
      setNewTag('');
      onTagSave?.(detail.id, updated);
    }
  };
  const handleRemoveTag = (tag) => {
    const updated = tags.filter(t => t !== tag);
    setTags(updated);
    onTagSave?.(detail.id, updated);
  };

  return (
    <Drawer
      title={null}
      open={open}
      onClose={onClose}
      width={680}
      styles={{ body: { padding: '20px 24px' } }}
    >
      <Spin spinning={loading}>
        {/* Header */}
        <Flex align="center" gap={14} style={{ marginBottom: 20 }}>
          <NameAvatar name={detail.name} size={52} />
          <div style={{ flex: 1 }}>
            <Flex align="center" gap={10}>
              <Title level={4} style={{ margin: 0 }}>{detail.name}</Title>
              {detail.ats_score !== undefined && (
                <Badge count={`${detail.ats_score}分`}
                  style={{ backgroundColor: meta.bg, color: meta.color, fontWeight: 600, fontSize: 12, borderRadius: 6 }} />
              )}
            </Flex>
            <Text type="secondary">
              {detail.current_role || '未知岗位'}
              {detail.current_company ? ` @ ${detail.current_company}` : ''}
            </Text>
            {detail.role_type && (
              <Tag color={roleColor(detail.role_type)} style={{ marginLeft: 8, borderRadius: 4, fontSize: 11 }}>
                {detail.role_type}
              </Tag>
            )}
          </div>
        </Flex>

        <Divider style={{ margin: '0 0 16px 0' }} />

        {/* 基本信息 Grid */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))',
          gap: '10px 24px', marginBottom: 16,
        }}>
          {detail.years_experience !== undefined && (
            <div>
              <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>工作经验</Text>
              <Text strong>{detail.years_experience}年</Text>
            </div>
          )}
          {age && (
            <div>
              <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>年龄</Text>
              <Text strong>{age}岁</Text>
            </div>
          )}
          {detail.current_company && (
            <div>
              <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>当前公司</Text>
              <Text strong><BankOutlined style={{ marginRight: 4, color: '#1677ff' }} />{detail.current_company}</Text>
            </div>
          )}
          {(detail.location || detail.current_location) && (
            <div>
              <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>所在地</Text>
              <Text strong><EnvironmentOutlined style={{ marginRight: 4, color: '#8c8c8c' }} />{detail.location || detail.current_location}</Text>
            </div>
          )}
          {detail.salary_expected && (
            <div>
              <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>期望薪资</Text>
              <Text strong style={{ color: '#722ed1' }}>{detail.salary_expected}</Text>
            </div>
          )}
          {detail.email && (
            <div>
              <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>邮箱</Text>
              <Text strong>{detail.email}</Text>
            </div>
          )}
          {detail.phone && (
            <div>
              <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>电话</Text>
              <Text strong>{detail.phone}</Text>
            </div>
          )}
          {edu && Array.isArray(edu) && edu.length > 0 && (
            <div>
              <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>学校</Text>
              <Text strong style={{ fontSize: 13 }}>
                {typeof edu[0] === 'string' ? edu[0] : (edu[0].school || (edu[0].degree + ' ' + edu[0].major))}
              </Text>
            </div>
          )}
          {detail.uploaded_by && (
            <div>
              <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>上传人</Text>
              <Text strong>{detail.uploaded_by}</Text>
            </div>
          )}
          {detail.source && (
            <div>
              <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>来源</Text>
              <Text strong>{detail.source}</Text>
            </div>
          )}
        </div>

        {/* AI 摘要 */}
        {detail.summary && (
          <Card size="small" style={{ borderRadius: 8, background: '#fafafa', marginBottom: 16 }}>
            <Text type="secondary" style={{ fontSize: 10 }}>AI 摘要</Text>
            <div style={{ marginTop: 4 }}>
              <Text style={{ fontSize: 13, lineHeight: 1.6 }}>{detail.summary}</Text>
            </div>
            {detail.highlights && (
              <Flex gap={4} wrap="wrap" style={{ marginTop: 8 }}>
                {(typeof detail.highlights === 'string' ? (() => { try { return JSON.parse(detail.highlights); } catch { return []; } })() : (detail.highlights || []))
                  .map((h, i) => <Tag key={i} color="green" style={{ fontSize: 11, borderRadius: 4 }}>{h}</Tag>)}
              </Flex>
            )}
          </Card>
        )}

        {/* 技能标签 */}
        {skills.length > 0 && (
          <div style={{ marginBottom: 16 }}>
            <Text strong style={{ fontSize: 13, display: 'block', marginBottom: 8 }}>
              <StarOutlined style={{ marginRight: 4 }} />技能标签
            </Text>
            <Flex gap={6} wrap="wrap">
              {skills.map((s, i) => (
                <Tag key={i} color={getSkillColor(s)} style={{ fontSize: 12, borderRadius: 4 }}>{s}</Tag>
              ))}
            </Flex>
          </div>
        )}

        {/* 工作经历 */}
        {work && Array.isArray(work) && work.length > 0 && (
          <div style={{ marginBottom: 16 }}>
            <Text strong style={{ fontSize: 13, display: 'block', marginBottom: 8 }}>
              <BookOutlined style={{ marginRight: 4 }} />工作经历
            </Text>
            {work.map((w, i) => (
              <Card key={i} size="small" style={{ borderRadius: 8, marginBottom: 8, border: '1px solid #f0f0f0' }}>
                <Flex justify="space-between" align="center">
                  <div>
                    <Text strong>{typeof w === 'string' ? w : (w.role || w.position || '')}</Text>
                    <Text type="secondary" style={{ marginLeft: 8 }}>
                      @ {typeof w === 'string' ? '' : (w.company || '')}
                    </Text>
                  </div>
                  <Tag style={{ fontSize: 11 }}>{typeof w === 'string' ? '' : `${w.start || ''} - ${w.end || '至今'}`}</Tag>
                </Flex>
                {typeof w !== 'string' && w.desc && (
                  <Text type="secondary" style={{ fontSize: 12, display: 'block', marginTop: 4 }}>{w.desc}</Text>
                )}
              </Card>
            ))}
          </div>
        )}

        {/* 教育背景 */}
        {edu && Array.isArray(edu) && edu.length > 0 && (
          <div style={{ marginBottom: 16 }}>
            <Text strong style={{ fontSize: 13, display: 'block', marginBottom: 8 }}>
              <TrophyOutlined style={{ marginRight: 4 }} />教育背景
            </Text>
            {edu.map((e, i) => (
              <Text key={i} style={{ display: 'block', fontSize: 13, marginBottom: 4 }}>
                {typeof e === 'string' ? e : `${e.school || ''} · ${e.degree || ''} · ${e.major || ''}`}
              </Text>
            ))}
          </div>
        )}

        {/* 打标系统 */}
        <Divider style={{ margin: '12px 0' }} />
        <div>
          <Text strong style={{ fontSize: 13, display: 'block', marginBottom: 8 }}>
            <TagOutlined style={{ marginRight: 4 }} />猎头标签
          </Text>
          <Flex gap={6} wrap="wrap" style={{ marginBottom: 10 }}>
            {tags.map((t, i) => (
              <Tag key={i} closable onClose={() => handleRemoveTag(t)} color="blue" style={{ borderRadius: 4, fontSize: 12 }}>
                {t}
              </Tag>
            ))}
            {tags.length === 0 && <Text type="secondary" style={{ fontSize: 12 }}>暂无标签，添加标签方便后续筛选</Text>}
          </Flex>
          <Flex gap={8}>
            <Input
              size="small"
              placeholder="输入标签（如：重点关注、已联系、技术强）"
              value={newTag}
              onChange={e => setNewTag(e.target.value)}
              onPressEnter={handleAddTag}
              style={{ width: 260, borderRadius: 6 }}
            />
            <Button size="small" type="primary" ghost onClick={handleAddTag} style={{ borderRadius: 6 }}>添加</Button>
          </Flex>
        </div>
      </Spin>
    </Drawer>
  );
}

/* ─── Main Page ─── */
export default function Candidates({ navigate }) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState('score');
  const [roleFilter, setRoleFilter] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [stats, setStats] = useState({ total: 0, excellent: 0, good: 0, avg: 0 });

  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(100);
  const [total, setTotal] = useState(0);

  const loadData = useCallback((p, ps) => {
    const curPage = p || page;
    const curPageSize = ps || pageSize;
    setLoading(true);
    api.getCandidatesPaginated({
      page: curPage,
      page_size: curPageSize,
      q: search || undefined,
      role_type: roleFilter || undefined,
      sort_by: sortBy,
    }).then(d => {
      const items = d?.items || [];
      setData(items);
      setTotal(d?.total || items.length);
      setLoading(false);
      // Stats from server (total is already correct)
      api.getCandidateStats().then(s => {
        setStats({
          total: s?.total || d?.total || 0,
          excellent: s?.excellent || 0,
          good: s?.good || 0,
          avg: s?.avg_score || 0,
        });
      }).catch(() => {});
    }).catch(() => setLoading(false));
  }, [search, roleFilter, sortBy, page, pageSize]);

  useEffect(() => { loadData(); }, [loadData]);

  const openDetail = async (record) => {
    setDrawerOpen(true);
    setDetailLoading(true);
    try {
      const d = await api.getCandidate(record.id);
      setDetail(d || record);
    } catch {
      setDetail(record);
    }
    setDetailLoading(false);
  };

  const handleTagSave = async (candidateId, tags) => {
    try {
      await api.updateCandidateTags(candidateId, tags);
      message.success('标签已保存');
      // Update local detail
      setDetail(prev => prev ? { ...prev, tags } : prev);
      // Update in list
      setData(prev => prev.map(c => c.id === candidateId ? { ...c, tags } : c));
    } catch {
      message.error('标签保存失败');
    }
  };

  /* ─── Unique role types for filter ─── */
  const roleTypes = ['算法', '后端', '前端', '产品', '数据', 'AI', '全栈', '运维', '测试', '管理', '安全', '其他'];

  /* ─── 8 Columns ─── */
  const columns = [
    {
      title: '候选人',
      dataIndex: 'name',
      key: 'name',
      width: 180,
      fixed: 'left',
      render: (name, record) => (
        <Flex align="center" gap={10} style={{ cursor: 'pointer' }} onClick={() => openDetail(record)}>
          <NameAvatar name={name} size={32} />
          <div>
            <Text strong style={{ fontSize: 13 }}>{name}</Text>
            {record.ats_score !== undefined && (
              <Badge count={`${record.ats_score}分`}
                style={{
                  backgroundColor: scoreMeta(record.ats_score).bg,
                  color: scoreMeta(record.ats_score).color,
                  fontSize: 9, fontWeight: 600, borderRadius: 4,
                  display: 'block', marginTop: 2, lineHeight: '16px',
                }} />
            )}
          </div>
        </Flex>
      ),
    },
    {
      title: '年龄',
      dataIndex: 'birthday',
      key: 'age',
      width: 65,
      align: 'center',
      render: (v, r) => {
        const age = r.age || computeAge(v);
        return age ? <Text>{age}岁</Text> : <Text type="secondary">-</Text>;
      },
    },
    {
      title: '经验',
      dataIndex: 'years_experience',
      key: 'exp',
      width: 70,
      align: 'center',
      sorter: (a, b) => (a.years_experience || 0) - (b.years_experience || 0),
      render: (v) => v !== undefined ? <Tag style={{ fontSize: 11 }}>{v}年</Tag> : '-',
    },
    {
      title: '公司',
      dataIndex: 'current_company',
      key: 'company',
      width: 140,
      ellipsis: true,
      render: (v) => v ? <Text style={{ fontSize: 12 }}>{v}</Text> : <Text type="secondary">-</Text>,
    },
    {
      title: '岗位',
      dataIndex: 'current_role',
      key: 'role',
      width: 140,
      ellipsis: true,
      render: (v, r) => (
        <Flex gap={4} align="center">
          <Text style={{ fontSize: 12 }} ellipsis>{v || '-'}</Text>
          {r.role_type && (
            <Tag color={roleColor(r.role_type)} style={{ fontSize: 9, borderRadius: 4, lineHeight: '16px', padding: '0 4px', margin: 0 }}>
              {r.role_type}
            </Tag>
          )}
        </Flex>
      ),
    },
    {
      title: '学校',
      dataIndex: 'education',
      key: 'school',
      width: 130,
      ellipsis: true,
      render: (v) => {
        const edu = parseField(v);
        if (!edu || !Array.isArray(edu) || edu.length === 0) return <Text type="secondary">-</Text>;
        const first = edu[0];
        const school = typeof first === 'string' ? first.split('·')[0] : (first.school || '');
        return <Text style={{ fontSize: 12 }} ellipsis>{school || '-'}</Text>;
      },
    },
    {
      title: '地点',
      dataIndex: 'location',
      key: 'location',
      width: 100,
      ellipsis: true,
      render: (v, r) => {
        const loc = v || r.current_location;
        return loc ? <Text style={{ fontSize: 12 }}>{loc}</Text> : <Text type="secondary">-</Text>;
      },
    },
    {
      title: '上传人',
      dataIndex: 'uploaded_by',
      key: 'uploader',
      width: 80,
      align: 'center',
      render: (v) => v ? <Text style={{ fontSize: 12 }}>{v}</Text> : <Text type="secondary">-</Text>,
    },
  ];

  return (
    <div style={{ maxWidth: 1500, margin: '0 auto' }}>
      {/* Stats cards */}
      <Row gutter={[12, 12]} style={{ marginBottom: 12 }}>
        <Col xs={6} sm={4} md={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '10px 14px' } }}>
            <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>总候选人</Text>
            <Text strong style={{ fontSize: 20, color: '#262626' }}>{stats.total}</Text>
          </Card>
        </Col>
        <Col xs={6} sm={4} md={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '10px 14px' } }}>
            <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>优秀 (80+)</Text>
            <Text strong style={{ fontSize: 20, color: '#52c41a' }}>{stats.excellent}</Text>
          </Card>
        </Col>
        <Col xs={6} sm={4} md={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '10px 14px' } }}>
            <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>合格 (60-79)</Text>
            <Text strong style={{ fontSize: 20, color: '#1677ff' }}>{stats.good}</Text>
          </Card>
        </Col>
        <Col xs={6} sm={4} md={3}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '10px 14px' } }}>
            <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>平均分</Text>
            <Text strong style={{ fontSize: 20, color: '#faad14' }}>{stats.avg}</Text>
          </Card>
        </Col>
      </Row>

      {/* Toolbar */}
      <Card style={{ borderRadius: 10, marginBottom: 12 }} styles={{ body: { padding: '10px 16px' } }}>
        <Row justify="space-between" align="middle" gutter={[8, 8]}>
          <Col>
            <Flex gap={8} align="center" wrap="wrap">
              <Input
                placeholder="搜索候选人姓名/公司/技能..."
                prefix={<SearchOutlined style={{ color: '#bfbfbf' }} />}
                value={search}
                onChange={e => setSearch(e.target.value)}
                onPressEnter={() => { setPage(1); loadData(1, pageSize); }}
                style={{ width: 240, borderRadius: 6 }}
                size="small"
                allowClear
              />
              {roleTypes.length > 0 && (
                <Select
                  size="small"
                  placeholder="工种筛选"
                  value={roleFilter}
                  onChange={setRoleFilter}
                  allowClear
                  style={{ width: 120, borderRadius: 6 }}
                  options={roleTypes.map(r => ({ value: r, label: r }))}
                />
              )}
              <Select
                size="small"
                value={sortBy}
                onChange={setSortBy}
                style={{ width: 110, borderRadius: 6 }}
                options={[
                  { value: 'score', label: '按匹配分' },
                  { value: 'experience', label: '按经验' },
                  { value: 'name', label: '按姓名' },
                ]}
              />
            </Flex>
          </Col>
          <Col>
            <Button size="small" icon={<ReloadOutlined />} onClick={() => { setPage(1); loadData(1, pageSize); }} style={{ borderRadius: 6 }}>
              刷新
            </Button>
          </Col>
        </Row>
      </Card>

      {/* Table */}
      <Card style={{ borderRadius: 10 }} styles={{ body: { padding: 0 } }}>
        <Table
          dataSource={data}
          columns={columns}
          rowKey={r => r.id || r.name}
          loading={loading}
          size="middle"
          pagination={{
            current: page,
            pageSize: pageSize,
            total: total,
            showTotal: (t) => `共 ${t} 人`,
            showSizeChanger: true,
            pageSizeOptions: ['20', '50', '100', '200'],
            onChange: (p, ps) => {
              setPage(p);
              setPageSize(ps);
              loadData(p, ps);
            },
          }}
          locale={{ emptyText: <Empty description="暂无候选人数据" /> }}
          scroll={{ x: 1050 }}
          style={{ borderRadius: 10 }}
          onRow={(record) => ({
            onClick: () => openDetail(record),
            style: { cursor: 'pointer' },
          })}
        />
      </Card>

      {/* Drawer Detail */}
      <CandidateDrawer
        open={drawerOpen}
        detail={detail}
        loading={detailLoading}
        onClose={() => setDrawerOpen(false)}
        onTagSave={handleTagSave}
      />
    </div>
  );
}
