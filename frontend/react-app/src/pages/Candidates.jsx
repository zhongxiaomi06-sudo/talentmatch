import React, { useState, useEffect } from 'react';
import {
  Table, Tag, Typography, Space, Tooltip, Empty, Avatar, Divider,
  Select, message, Row, Col, Card, Input, Progress, Flex, Badge,
  Button, Spin, Statistic,
} from 'antd';
import {
  SearchOutlined, ReloadOutlined, UserOutlined, BankOutlined,
  DollarOutlined, TrophyOutlined, TeamOutlined, FilterOutlined,
  SortAscendingOutlined, ThunderboltOutlined,
} from '@ant-design/icons';
import { api } from '../api';
import { trackEvent, useView, useDwell, useClickCb, implicitWeight } from '../hooks/useTracking';
import DataSourceTag from '../components/DataSourceTag';

const { Text } = Typography;

/* ─── 评分颜色 ─── */
function getScoreMeta(s) {
  const n = s || 0;
  if (n >= 80) return { color: '#52c41a', bg: '#f6ffed', label: '优秀' };
  if (n >= 60) return { color: '#1677ff', bg: '#e6f4ff', label: '良好' };
  if (n >= 40) return { color: '#faad14', bg: '#fffbe6', label: '一般' };
  return { color: '#ff4d4f', bg: '#fff2f0', label: '待定' };
}

/* ─── 技能颜色映射 ─── */
const skillColorMap = {
  'Python': '#3776AB', 'Java': '#ED8B00', 'JavaScript': '#F7DF1E',
  'TypeScript': '#3178C6', 'React': '#61DAFB', 'Vue': '#4FC08D',
  'Go': '#00ADD8', 'Rust': '#000000', 'C++': '#00599C',
  'Docker': '#2496ED', 'K8s': '#326CE5', 'AWS': '#FF9900',
  'PyTorch': '#EE4C2C', 'TensorFlow': '#FF6F00', 'NLP': '#9C27B0',
  'Spring': '#6DB33F', 'MySQL': '#4479A1', 'Redis': '#DC382D',
  'Kafka': '#231F20', 'Spark': '#E25A1C', 'Flink': '#E6526F',
};

function SkillTag({ name }) {
  const key = Object.keys(skillColorMap).find(k => name?.toLowerCase().includes(k.toLowerCase()));
  const color = key ? skillColorMap[key] : '#8c8c8c';
  return <Tag color={color} style={{ fontSize: 10, borderRadius: 4, margin: 1 }}>{name || '?'}</Tag>;
}

export default function Candidates({ navigate }) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchText, setSearchText] = useState('');
  const [ownerView, setOwnerView] = useState(false);
  const [sortBy, setSortBy] = useState('created');
  const [detailModal, setDetailModal] = useState(null);
  useView('candidate', detailModal?.id, !!detailModal);
  const [rawText, setRawText] = useState('');
  const [pagination, setPagination] = useState({ current: 1, pageSize: 20, total: 0 });
  const [stats, setStats] = useState(null);

  const loadData = async (page = 1, size = 20) => {
    setLoading(true);
    try {
      if (!stats) {
        api.getCandidateStats?.().then(s => setStats(s)).catch(() => {});
      }
      if (searchText.trim()) {
        const result = await api.request(`/candidates/search/${encodeURIComponent(searchText)}?limit=${size}`);
        setData(result || []);
        setPagination(p => ({ ...p, current: page, pageSize: size, total: (result || []).length }));
      } else {
        const ep = ownerView ? `/candidates/my?owner_id=current&limit=${size}&offset=${(page-1) * size}` : `/candidates?limit=${size}&offset=${(page-1) * size}`;
        const result = await api.request(ep);
        setData(result || []);
        setPagination(p => ({ ...p, current: page, pageSize: size, total: stats?.total || (result || []).length }));
      }
    } catch (e) {
      message.error(`加载失败: ${e.message || e}`);
    }
    setLoading(false);
  };

  useEffect(() => { loadData(); }, []);

  const doSearch = () => loadData(1, pagination.pageSize);

  // 排序
  const sorted = [...data].sort((a, b) => {
    if (sortBy === 'score') return (b.ats_score || 0) - (a.ats_score || 0);
    if (sortBy === 'exp') return (b.years_experience || 0) - (a.years_experience || 0);
    return 0;
  });

  const columns = [
    {
      title: '候选人', dataIndex: 'name', key: 'name', width: 200,
      render: (v, r) => (
        <Flex align="center" gap={10}>
          <Avatar size={36} style={{ background: '#e6f4ff', color: '#1677ff', fontWeight: 600, flexShrink: 0 }}>
            {(v || '?')[0]}
          </Avatar>
          <Flex vertical>
            <Flex gap={6} align="center">
              <Text strong style={{ fontSize: 13, cursor: 'pointer', color: '#1677ff' }}
                onClick={() => { trackEvent('candidate', r.id, 'detail_open'); setDetailModal(r); }}>{v || '未知'}</Text>
              {r.ats_score > 0 && (
                <Badge count={`${Math.round(r.ats_score)}分`}
                  style={{ backgroundColor: getScoreMeta(r.ats_score).color, fontSize: 9, fontWeight: 600 }} />
              )}
            </Flex>
            <Text type="secondary" style={{ fontSize: 11 }}>
              {r.current_role || ''}{r.current_role && r.current_company ? ' @ ' : ''}{r.current_company || ''}
            </Text>
          </Flex>
        </Flex>
      ),
    },
    {
      title: '来源', dataIndex: 'source', key: 'source', width: 80,
      render: (v) => <DataSourceTag source={v || 'web'} />,
    },
    {
      title: '技能', dataIndex: 'skills', key: 'skills', width: 300,
      render: (v) => {
        const skills = Array.isArray(v) ? v : (typeof v === 'string' ? JSON.parse(v || '[]') : []);
        if (!skills.length) return <Text type="secondary">-</Text>;
        return (
          <Space size={[2, 2]} wrap>
            {skills.slice(0, 8).map(s => <SkillTag key={s} name={s} />)}
            {skills.length > 8 && <Tag style={{ fontSize: 9 }}>+{skills.length-8}</Tag>}
          </Space>
        );
      },
    },
    {
      title: '经验', dataIndex: 'years_experience', key: 'exp', width: 60, align: 'center',
      render: (v) => <Text style={{ fontSize: 12 }}>{v || 0}年</Text>,
    },
    {
      title: '教育', dataIndex: 'education', key: 'edu', width: 100,
      render: (v) => {
        try {
          const parsed = typeof v === 'string' ? JSON.parse(v) : v;
          if (Array.isArray(parsed) && parsed.length > 0) {
            const edu = parsed[0];
            const parts = edu.split('·');
            return <Text style={{ fontSize: 11 }}>{parts[parts.length-1]}</Text>;
          }
          if (typeof parsed === 'string' && parsed) return <Text style={{ fontSize: 11 }}>{parsed}</Text>;
        } catch(e) {}
        return null;
      },
    },
    {
      title: '匹配分', dataIndex: 'ats_score', key: 'score', width: 100, align: 'center',
      sorter: (a, b) => (b.ats_score || 0) - (a.ats_score || 0),
      render: (v) => {
        const n = v || 0;
        const meta = getScoreMeta(n);
        return (
          <Tooltip title={`综合评分: ${Math.round(n)}分 - ${meta.label}`}>
            <div style={{ textAlign: 'center' }}>
              <Progress
                type="circle"
                percent={Math.round(n)}
                size={36}
                strokeColor={meta.color}
                trailColor="#f0f0f0"
                format={p => <span style={{ fontSize: 10, fontWeight: 700, color: meta.color }}>{p}</span>}
              />
            </div>
          </Tooltip>
        );
      },
    },
    {
      title: '操作', key: 'action', width: 70, align: 'center',
      render: (_, r) => (
        <Tooltip title="查看详情">
          <Button size="small" type="link" icon={<ThunderboltOutlined />}
            onClick={() => { trackEvent('candidate', r.id, 'match_click'); navigate('match', { candidateId: r.id }); }} />
        </Tooltip>
      ),
    },
  ];

  const highScore = data.filter(d => (d.ats_score || 0) >= 80).length;
  const scoreBands = [10000, 5007, highScore, 0]; // total, active, high

  // 详情弹窗
  const DetailCard = ({ record, onClose }) => {
    if (!record) return null;
    const skills = Array.isArray(record.skills) ? record.skills : (typeof record.skills === 'string' ? JSON.parse(record.skills || '[]') : []);
    const edu = (() => {
      try {
        const e = typeof record.education === 'string' ? JSON.parse(record.education) : record.education;
        return Array.isArray(e) ? e.join('; ') : (typeof e === 'string' ? e : '');
      } catch(e) { return record.education || ''; }
    })();
    
    return (
      <Modal
        title={<Space><TeamOutlined /><Text strong>{record.name}</Text><Tag>{record.current_role || '未知'}</Tag></Space>}
        open={!!record}
        onCancel={onClose}
        width={640}
        footer={[
          <Button key="close" onClick={onClose}>关闭</Button>,
          record.raw_text && record.raw_text.length > 50 ? (
            <Dropdown key="download" menu={{
              items: [
                { key: 'txt', label: '下载简历原文 (.txt)', onClick: () => {
                  const blob = new Blob([record.raw_text], { type: 'text/plain;charset=utf-8' });
                  const a = document.createElement('a');
                  a.href = URL.createObjectURL(blob);
                  a.download = `${record.name}_简历原文.txt`;
                  a.click();
                  URL.revokeObjectURL(a.href);
                  message.success('简历已下载');
                }},
              ],
            }}>
              <Button type="primary" icon={<DownloadOutlined />}>下载简历</Button>
            </Dropdown>
          ) : null,
        ].filter(Boolean)}
      >
        <Descriptions column={2} size="small" style={{ marginTop: 8 }}>
          <Descriptions.Item label="当前职位">{record.current_role || '-'}</Descriptions.Item>
          <Descriptions.Item label="当前公司">{record.current_company || '-'}</Descriptions.Item>
          <Descriptions.Item label="工作经验">{record.years_experience || 0} 年</Descriptions.Item>
          <Descriptions.Item label="教育背景">{edu || '-'}</Descriptions.Item>
          <Descriptions.Item label="来源">{record.source || '未知'}</Descriptions.Item>
          <Descriptions.Item label="匹配分">{record.ats_score ? Math.round(record.ats_score) + '分' : '-'}</Descriptions.Item>
        </Descriptions>
        {skills.length > 0 && (
          <div style={{ marginTop: 12 }}>
            <Text strong style={{ fontSize: 12, display: 'block', marginBottom: 6 }}>技能标签</Text>
            <Space wrap>
              {skills.map(s => <Tag key={s} color="blue">{s}</Tag>)}
            </Space>
          </div>
        )}
        {record.raw_text && record.raw_text.length > 10 && (
          <div style={{ marginTop: 12 }}>
            <Text strong style={{ fontSize: 12, display: 'block', marginBottom: 6 }}>简历原文摘要</Text>
            <div style={{
              background: '#fafafa', border: '1px solid #f0f0f0', borderRadius: 6,
              padding: 10, maxHeight: 200, overflow: 'auto', fontSize: 11, lineHeight: 1.6,
              whiteSpace: 'pre-wrap', fontFamily: 'monospace',
            }}>
              {record.raw_text.length > 2000 ? record.raw_text.slice(0, 2000) + '...' : record.raw_text}
            </div>
          </div>
        )}
        {record.source_file && (
          <Alert
            type="info"
            style={{ marginTop: 12, fontSize: 11 }}
            message={<span>源文件: {record.source_file}</span>}
          />
        )}
      </Modal>
    );
  };

  return (
    <div style={{ maxWidth: 1400, margin: '0 auto' }}>
      {/* Stats */}
      <Row gutter={[14, 14]} style={{ marginBottom: 14 }}>
        <Col xs={12} md={6}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Statistic title="人才库总数" value={stats?.total || pagination.total || '-'}
              prefix={<TeamOutlined />} valueStyle={{ color: '#1677ff' }} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '14px 16px' } }}>
            <Statistic title="高匹配 (80+)" value={highScore} suffix={`/ ${data.length}`}
              valueStyle={{ color: '#52c41a' }} />
          </Card>
        </Col>
        <Col xs={24} md={12}>
          <Card size="small" style={{ borderRadius: 10 }} styles={{ body: { padding: '10px 16px' } }}>
            <Input.Search
              placeholder="搜索姓名/公司/技能…"
              value={searchText}
              onChange={e => setSearchText(e.target.value)}
              onSearch={doSearch}
              enterButton={<><SearchOutlined /> 搜索</>}
              size="middle"
            />
          </Card>
        </Col>
      </Row>

      {/* Toolbar */}
      <Card style={{ borderRadius: 10, marginBottom: 14 }} styles={{ body: { padding: '10px 16px' } }}>
        <Row justify="space-between" align="middle">
          <Flex gap={8} align="center">
            <Text type="secondary" style={{ fontSize: 11 }}>排序:</Text>
            <Select value={sortBy} onChange={setSortBy} size="small" style={{ width: 110 }}
              options={[
                { value: 'created', label: '最新添加' },
                { value: 'score', label: '匹配分↓' },
                { value: 'exp', label: '经验↓' },
              ]} />
            <Text type="secondary" style={{ fontSize: 11, marginLeft: 8 }}>
              共 {pagination.total} 人
            </Text>
          </Flex>
          <Flex gap={4}>
            <Button size="small" type={ownerView ? 'primary' : 'default'} icon={<TeamOutlined />}
              onClick={() => { setOwnerView(!ownerView); setPagination(p => ({...p, current: 1})); loadData(1); }}
              style={{ borderRadius: 6 }}>
              {ownerView ? '我添加的' : '全部'}
            </Button>
            <Button size="small" icon={<ReloadOutlined />} onClick={() => loadData()}>刷新</Button>
          </Flex>
        </Row>
      </Card>

      {/* Table */}
      <Card style={{ borderRadius: 10 }} styles={{ body: { padding: 0 } }}>
        <Table
          dataSource={sorted}
          columns={columns}
          rowKey={r => r.id}
          loading={loading}
          onRow={(r) => ({ style: { cursor: 'pointer' }, onClick: () => setDetailModal(r) })}
          pagination={{
            ...pagination,
            showSizeChanger: true,
            pageSizeOptions: ['10', '20', '50'],
            showTotal: (t) => `共 ${t} 位候选人`,
            onChange: (page, size) => loadData(page, size),
          }}
          size="middle"
          locale={{ emptyText: <Empty description="暂无候选人数据"><Button onClick={() => loadData()}>刷新</Button></Empty> }}
          scroll={{ x: 800 }}
        />
      </Card>
    </div>
  );
}
