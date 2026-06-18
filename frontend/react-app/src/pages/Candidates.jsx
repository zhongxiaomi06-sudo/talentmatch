import React, { useState, useEffect, useMemo } from 'react';
import {
  Table, Tag, Typography, Space, Tooltip, Empty, Avatar, Divider,
  Select, message, Row, Col, Card, Input, Progress, Flex, Badge,
  Button, Spin, Statistic, Modal, Descriptions,
} from 'antd';
import {
  SearchOutlined, ReloadOutlined, UserOutlined, BankOutlined,
  DollarOutlined, TrophyOutlined, TeamOutlined, FilterOutlined,
  SortAscendingOutlined, ThunderboltOutlined, CloseCircleOutlined,
  EnvironmentOutlined, TagsOutlined, GlobalOutlined, StarOutlined,
} from '@ant-design/icons';
import { api } from '../api';
import { trackEvent, useView, useDwell, useClickCb, implicitWeight } from '../hooks/useTracking';
import DataSourceTag from '../components/DataSourceTag';

const { Text } = Typography;

function getScoreMeta(s) {
  const n = s || 0;
  if (n >= 80) return { color: '#52c41a', bg: '#f6ffed', label: '优秀' };
  if (n >= 60) return { color: '#1677ff', bg: '#e6f4ff', label: '良好' };
  if (n >= 40) return { color: '#faad14', bg: '#fffbe6', label: '一般' };
  return { color: '#ff4d4f', bg: '#fff2f0', label: '待定' };
}

const skillColorMap = {
  'Python': '#3776AB', 'Java': '#ED8B00', 'JavaScript': '#F7DF1E',
  'TypeScript': '#3178C6', 'React': '#61DAFB', 'Vue': '#4FC08D',
  'Go': '#00ADD8', 'Rust': '#000000', 'C++': '#00599C',
  'Docker': '#2496ED', 'K8s': '#326CE5', 'AWS': '#FF9900',
  'PyTorch': '#EE4C2C', 'TensorFlow': '#FF6F00', 'NLP': '#9C27B0',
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
  const [sortBy, setSortBy] = useState('created');
  const [detailModal, setDetailModal] = useState(null);
  
  // ── Filters ──
  const [industryFilter, setIndustryFilter] = useState([]);
  const [sourceFilter, setSourceFilter] = useState([]);
  const [locationFilter, setLocationFilter] = useState([]);
  const [showFilters, setShowFilters] = useState(false);

  // Extract filter options from data
  const filterOptions = useMemo(() => {
    const industries = new Set();
    const sources = new Set();
    const locations = new Set();
    data.forEach(c => {
      try {
        const tags = typeof c.industry_tags === 'string' 
          ? JSON.parse(c.industry_tags) 
          : (c.industry_tags || []);
        tags.forEach(t => industries.add(t));
      } catch { /* ignore */ }
      if (c.source) sources.add(c.source);
      if (c.location) locations.add(c.location);
    });
    return {
      industries: Array.from(industries).sort(),
      sources: Array.from(sources).sort(),
      locations: Array.from(locations).sort(),
    };
  }, [data]);

  // ── Filtered + sorted data ──
  const filteredData = useMemo(() => {
    let list = [...data];
    if (industryFilter.length > 0) {
      list = list.filter(c => {
        try {
          const tags = typeof c.industry_tags === 'string' ? JSON.parse(c.industry_tags) : (c.industry_tags || []);
          return tags.some(t => industryFilter.includes(t));
        } catch { return false; }
      });
    }
    if (sourceFilter.length > 0) list = list.filter(c => sourceFilter.includes(c.source));
    if (locationFilter.length > 0) list = list.filter(c => locationFilter.includes(c.location));
    if (searchText.trim()) {
      const q = searchText.toLowerCase();
      list = list.filter(c => 
        (c.name || '').toLowerCase().includes(q) ||
        (c.current_role || '').toLowerCase().includes(q) ||
        (c.current_company || '').toLowerCase().includes(q) ||
        (c.skills || '').toLowerCase().includes(q)
      );
    }
    if (sortBy === 'score') list.sort((a, b) => (b.ats_score || 0) - (a.ats_score || 0));
    else if (sortBy === 'name') list.sort((a, b) => (a.name || '').localeCompare(b.name || ''));
    else list.sort((a, b) => (a.created_at || '').localeCompare(b.created_at || '') * -1);
    return list;
  }, [data, industryFilter, sourceFilter, locationFilter, searchText, sortBy]);

  const loadData = async () => {
    setLoading(true);
    try {
      const res = await api.getCandidates();
      setData(Array.isArray(res) ? res : []);
    } catch { message.error('加载候选人失败'); }
    setLoading(false);
  };

  useEffect(() => { loadData(); }, []);

  const highScore = filteredData.filter(d => (d.ats_score || 0) >= 80).length;
  const avgScore = filteredData.length > 0
    ? (filteredData.reduce((s, d) => s + (d.ats_score || 0), 0) / filteredData.length).toFixed(0)
    : 0;

  const columns = [
    { title: '姓名', dataIndex: 'name', key: 'name', width: 90, fixed: 'left',
      render: (v, r) => {
        const m = getScoreMeta(r.ats_score);
        return (
          <Space size={6}>
            <Avatar size={26} style={{ background: m.bg, color: m.color, fontWeight: 700, fontSize: 12 }}>
              {(v || '?')[0]}
            </Avatar>
            <div>
              <Text strong style={{ fontSize: 13, cursor: 'pointer', color: m.color }}
                onClick={() => setDetailModal(r)}>{v}</Text>
              <div><Text type="secondary" style={{ fontSize: 9 }}>{r.current_role || ''}</Text></div>
            </div>
          </Space>
        );
      }
    },
    { title: '匹配', dataIndex: 'ats_score', key: 'score', width: 70, align: 'center',
      sorter: (a, b) => (b.ats_score || 0) - (a.ats_score || 0),
      render: v => {
        const m = getScoreMeta(v);
        return (
          <Tooltip title={`${m.label} — ${(v || 0).toFixed(0)}分`}>
            <Progress type="circle" percent={Math.round(v || 0)} size={36}
              strokeColor={m.color} trailColor="#f0f0f0" format={p => <span style={{ fontSize: 9, fontWeight: 700 }}>{p}</span>} />
          </Tooltip>
        );
      }
    },
    { title: '技能', dataIndex: 'skills', key: 'skills', width: 200,
      render: v => {
        const skills = Array.isArray(v) ? v : (typeof v === 'string' ? (() => { try { return JSON.parse(v); } catch { return []; } })() : []);
        return skills.length > 0 ? (
          <>{skills.slice(0, 5).map(s => <SkillTag key={s} name={s} />)}{skills.length > 5 && <Tag style={{ fontSize: 9 }}>+{skills.length - 5}</Tag>}</>
        ) : <Text type="secondary" style={{ fontSize: 10 }}>-</Text>;
      }
    },
    { title: '公司', dataIndex: 'current_company', key: 'company', width: 120,
      render: v => <Text style={{ fontSize: 11 }}>{v || '-'}</Text> },
    { title: '经验', dataIndex: 'years_experience', key: 'exp', width: 60, align: 'center',
      render: v => <Text style={{ fontSize: 11 }}>{v || 0}年</Text> },
    { title: '行业', dataIndex: 'industry_tags', key: 'industry', width: 120,
      render: v => {
        try {
          const tags = typeof v === 'string' ? JSON.parse(v) : (v || []);
          return tags.length > 0
            ? <Tag style={{ fontSize: 9, borderRadius: 4 }}>{tags[0]}</Tag>
            : <Text type="secondary" style={{ fontSize: 10 }}>-</Text>;
        } catch { return <Text type="secondary" style={{ fontSize: 10 }}>-</Text>; }
      }
    },
    { title: '来源', dataIndex: 'source', key: 'source', width: 70, render: v => <DataSourceTag source={v || 'web'} /> },
    { title: '地点', dataIndex: 'location', key: 'location', width: 80,
      render: v => v ? <Text style={{ fontSize: 11 }}>{v}</Text> : <Text type="secondary" style={{ fontSize: 10 }}>-</Text> },
    { title: '经验范围', dataIndex: 'years_experience', key: 'exp_range', width: 80,
      render: (v, r) => {
        const y = v || 0;
        return <Tag style={{ fontSize: 9 }}>{y <= 2 ? '初级' : y <= 5 ? '中级' : y <= 10 ? '高级' : '资深'}</Tag>;
      }
    },
  ];

  return (
    <div>
      {/* Stats cards */}
      <Row gutter={[12, 12]} style={{ marginBottom: 12 }}>
        <Col xs={8} sm={4}>
          <Card size="small" bodyStyle={{ padding: '10px 12px', textAlign: 'center' }} style={{ borderRadius: 8 }}>
            <TeamOutlined style={{ color: '#1677ff', fontSize: 16 }} />
            <div><Text strong style={{ fontSize: 16 }}>{filteredData.length}</Text></div>
            <Text type="secondary" style={{ fontSize: 9 }}>当前结果</Text>
          </Card>
        </Col>
        <Col xs={8} sm={4}>
          <Card size="small" bodyStyle={{ padding: '10px 12px', textAlign: 'center' }} style={{ borderRadius: 8 }}>
            <TrophyOutlined style={{ color: '#52c41a', fontSize: 16 }} />
            <div><Text strong style={{ fontSize: 16, color: '#52c41a' }}>{highScore}</Text></div>
            <Text type="secondary" style={{ fontSize: 9 }}>优秀(≥80)</Text>
          </Card>
        </Col>
        <Col xs={8} sm={4}>
          <Card size="small" bodyStyle={{ padding: '10px 12px', textAlign: 'center' }} style={{ borderRadius: 8 }}>
            <RiseOutlined style={{ color: '#722ed1', fontSize: 16 }} />
            <div><Text strong style={{ fontSize: 16, color: '#722ed1' }}>{avgScore}</Text></div>
            <Text type="secondary" style={{ fontSize: 9 }}>平均分</Text>
          </Card>
        </Col>
        <Col xs={24} sm={12}>
          <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end', alignItems: 'center', height: '100%' }}>
            <Button size="small" icon={<FilterOutlined />} type={showFilters ? 'primary' : 'default'}
              onClick={() => setShowFilters(!showFilters)}>筛选</Button>
            <Input size="small" placeholder="搜索姓名/公司/技能…" prefix={<SearchOutlined />}
              value={searchText} onChange={e => setSearchText(e.target.value)}
              allowClear style={{ width: 180, borderRadius: 6 }} />
            <Select value={sortBy} onChange={setSortBy} size="small" style={{ width: 100 }}
              options={[
                { value: 'created', label: '最新' },
                { value: 'score', label: '匹配分↓' },
                { value: 'name', label: '姓名↑' },
              ]} />
            <Button size="small" icon={<ReloadOutlined />} onClick={loadData} />
          </div>
        </Col>
      </Row>

      {/* Filter bar */}
      {showFilters && (
        <Card size="small" style={{ borderRadius: 8, marginBottom: 12 }} bodyStyle={{ padding: '10px 14px' }}>
          <Row gutter={[12, 8]}>
            <Col xs={24} sm={8}>
              <Space size={4} style={{ marginBottom: 4 }}>
                <EnvironmentOutlined style={{ fontSize: 11, color: '#888' }} />
                <Text style={{ fontSize: 10, color: '#888' }}>地点</Text>
              </Space>
              <Select mode="multiple" size="small" placeholder="全部地点"
                value={locationFilter} onChange={setLocationFilter}
                style={{ width: '100%' }} maxTagCount={2}
                options={filterOptions.locations.map(l => ({ value: l, label: l }))}
                tagRender={({ label, closable, onClose }) => (
                  <Tag closable={closable} onClose={onClose} style={{ fontSize: 10, margin: 1 }}>{label}</Tag>
                )}
              />
            </Col>
            <Col xs={24} sm={8}>
              <Space size={4} style={{ marginBottom: 4 }}>
                <TagsOutlined style={{ fontSize: 11, color: '#888' }} />
                <Text style={{ fontSize: 10, color: '#888' }}>行业</Text>
              </Space>
              <Select mode="multiple" size="small" placeholder="全部行业"
                value={industryFilter} onChange={setIndustryFilter}
                style={{ width: '100%' }} maxTagCount={2}
                options={filterOptions.industries.map(l => ({ value: l, label: l }))}
                tagRender={({ label, closable, onClose }) => (
                  <Tag closable={closable} onClose={onClose} style={{ fontSize: 10, margin: 1 }}>{label}</Tag>
                )}
              />
            </Col>
            <Col xs={24} sm={8}>
              <Space size={4} style={{ marginBottom: 4 }}>
                <GlobalOutlined style={{ fontSize: 11, color: '#888' }} />
                <Text style={{ fontSize: 10, color: '#888' }}>来源</Text>
              </Space>
              <Select mode="multiple" size="small" placeholder="全部来源"
                value={sourceFilter} onChange={setSourceFilter}
                style={{ width: '100%' }} maxTagCount={2}
                options={filterOptions.sources.map(l => ({ value: l, label: l }))}
                tagRender={({ label, closable, onClose }) => (
                  <Tag closable={closable} onClose={onClose} style={{ fontSize: 10, margin: 1 }}>{label}</Tag>
                )}
              />
            </Col>
          </Row>
          <div style={{ textAlign: 'right', marginTop: 6 }}>
            <Button size="small" type="link" onClick={() => { setIndustryFilter([]); setSourceFilter([]); setLocationFilter([]); }}>
              清除全部筛选
            </Button>
          </div>
        </Card>
      )}

      {/* Table */}
      <Card size="small" style={{ borderRadius: 8 }} bodyStyle={{ padding: 0 }}>
        <Table dataSource={filteredData} columns={columns} rowKey="id" loading={loading}
          pagination={{ pageSize: 20, showTotal: t => `共 ${t} 位候选人`, size: 'small' }}
          size="middle" scroll={{ x: 900 }}
          locale={{ emptyText: <Empty description="暂无候选人数据" image={Empty.PRESENTED_IMAGE_SIMPLE} /> }}
        />
      </Card>

      {/* Detail Modal */}
      {detailModal && (
        <Modal title={<Space><UserOutlined />{detailModal.name}</Space>}
          open={!!detailModal} onCancel={() => setDetailModal(null)}
          footer={null} width={640} style={{ top: 40 }}>
          <Descriptions column={2} size="small" bordered>
            <Descriptions.Item label="当前职位" span={2}>{detailModal.current_role || '-'}</Descriptions.Item>
            <Descriptions.Item label="公司">{detailModal.current_company || '-'}</Descriptions.Item>
            <Descriptions.Item label="经验">{detailModal.years_experience || 0}年</Descriptions.Item>
            <Descriptions.Item label="邮箱">{detailModal.email || '-'}</Descriptions.Item>
            <Descriptions.Item label="电话">{detailModal.phone || '-'}</Descriptions.Item>
            <Descriptions.Item label="地点" span={2}>{detailModal.location || '-'}</Descriptions.Item>
            <Descriptions.Item label="来源"><DataSourceTag source={detailModal.source || 'web'} /></Descriptions.Item>
            <Descriptions.Item label="ATS评分">{detailModal.ats_score?.toFixed(0) || 0}</Descriptions.Item>
          </Descriptions>

          <Divider style={{ margin: '12px 0' }} />
          <Text strong style={{ fontSize: 12 }}>技能</Text>
          <div style={{ marginTop: 6 }}>
            {(() => {
              const skills = Array.isArray(detailModal.skills) ? detailModal.skills : (() => {
                try { return JSON.parse(detailModal.skills || '[]'); } catch { return []; }
              })();
              return skills.length > 0
                ? skills.map(s => <SkillTag key={s} name={s} />)
                : <Text type="secondary">-</Text>;
            })()}
          </div>

          <Divider style={{ margin: '12px 0' }} />
          <Text strong style={{ fontSize: 12 }}>教育背景</Text>
          <div style={{ marginTop: 6 }}>
            {(() => {
              const edu = Array.isArray(detailModal.education) ? detailModal.education : (() => {
                try { return JSON.parse(detailModal.education || '[]'); } catch { return []; }
              })();
              return edu.length > 0
                ? edu.map((e, i) => <Tag key={i} style={{ fontSize: 10, margin: 2 }}>{e}</Tag>)
                : <Text type="secondary">-</Text>;
            })()}
          </div>

          <Divider style={{ margin: '12px 0' }} />
          <Text strong style={{ fontSize: 12 }}>行业标签</Text>
          <div style={{ marginTop: 6 }}>
            {(() => {
              const tags = typeof detailModal.industry_tags === 'string'
                ? (() => { try { return JSON.parse(detailModal.industry_tags); } catch { return []; } })()
                : (detailModal.industry_tags || []);
              return tags.length > 0
                ? tags.map((t, i) => <Tag key={i} color="blue" style={{ fontSize: 10 }}>{t}</Tag>)
                : <Text type="secondary">-</Text>;
            })()}
          </div>
        </Modal>
      )}
    </div>
  );
}
