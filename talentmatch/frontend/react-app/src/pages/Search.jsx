import React, { useState } from 'react';
import {
  Input, Button, Table, Tag, Typography, Segmented, message,
  Card, Flex, Empty, Spin, Avatar, Badge, Space,
} from 'antd';
import {
  SearchOutlined, ThunderboltOutlined, UserOutlined,
  SolutionOutlined, BankOutlined, EnvironmentOutlined,
  StarOutlined, EyeOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text } = Typography;

function NameAvatar({ name, size = 28 }) {
  const initial = (name || '?')[0].toUpperCase();
  const hue = (name || 'A').charCodeAt(0) * 37 % 360;
  return (
    <Avatar size={size} style={{
      backgroundColor: `hsl(${hue}, 42%, 88%)`,
      color: `hsl(${hue}, 55%, 30%)`,
      fontWeight: 600, fontSize: size * 0.4,
    }}>{initial}</Avatar>
  );
}

const ROLE_COLORS = {
  '算法': '#eb2f96', 'AI': '#eb2f96', '后端': '#722ed1', '前端': '#1677ff',
  '产品': '#13c2c2', '数据': '#fa8c16', '全栈': '#52c41a', '运维': '#fa541c',
  '测试': '#2f54eb', '管理': '#d4380d', '安全': '#531dab',
};

function roleColor(rt) { return ROLE_COLORS[rt] || '#595959'; }

function scoreMeta(s) {
  const n = s || 0;
  if (n >= 90) return { color: '#389e0d', bg: '#f6ffed' };
  if (n >= 80) return { color: '#52c41a', bg: '#f6ffed' };
  if (n >= 70) return { color: '#1677ff', bg: '#e6f4ff' };
  if (n >= 60) return { color: '#faad14', bg: '#fffbe6' };
  return { color: '#ff4d4f', bg: '#fff2f0' };
}

export default function Search({ navigate }) {
  const [query, setQuery] = useState('');
  const [type, setType] = useState('candidate');
  const [results, setResults] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  const doSearch = async (p = 1, ps = 50) => {
    if (!query.trim()) { message.warning('请输入搜索词'); return; }
    setLoading(true);
    setSearched(true);
    try {
      if (type === 'candidate') {
        const data = await api.getCandidatesPaginated({ q: query, page: p, page_size: ps });
        setResults(data?.items || []);
        setTotal(data?.total || 0);
      } else {
        const data = await api.getJobs('all');
        // Client-side filter for jobs (server doesn't have full-text for jobs yet)
        const q = query.toLowerCase();
        const filtered = (data || []).filter(j =>
          (j.title || '').toLowerCase().includes(q) ||
          (j.company || '').toLowerCase().includes(q) ||
          (j.description || '').toLowerCase().includes(q) ||
          (j.required_skills || '').toLowerCase().includes(q)
        );
        setResults(filtered);
        setTotal(filtered.length);
      }
    } catch (e) {
      message.error('搜索失败: ' + (e.message || '请检查服务'));
    }
    setLoading(false);
  };

  const candidateColumns = [
    {
      title: '候选人',
      dataIndex: 'name',
      key: 'name',
      width: 200,
      render: (v, r) => (
        <Flex align="center" gap={10} style={{ cursor: 'pointer' }} onClick={() => navigate?.('candidates')}>
          <NameAvatar name={v} size={32} />
          <Flex vertical>
            <Text strong style={{ fontSize: 13 }}>{v}</Text>
            <Flex gap={4} align="center">
              <Text type="secondary" style={{ fontSize: 11 }}>{r.current_role || '-'}</Text>
              {r.role_type && (
                <Tag color={roleColor(r.role_type)} style={{ fontSize: 9, borderRadius: 4, lineHeight: '14px', padding: '0 4px', margin: 0 }}>
                  {r.role_type}
                </Tag>
              )}
            </Flex>
          </Flex>
        </Flex>
      ),
    },
    {
      title: '公司',
      dataIndex: 'current_company',
      key: 'company',
      width: 140,
      ellipsis: true,
      render: (v) => v ? <Text><BankOutlined style={{ marginRight: 4, color: '#1677ff', fontSize: 11 }} />{v}</Text> : <Text type="secondary">-</Text>,
    },
    {
      title: '经验',
      dataIndex: 'years_experience',
      key: 'exp',
      width: 80,
      align: 'center',
      render: (v) => v !== undefined ? `${v}年` : '-',
    },
    {
      title: '技能',
      dataIndex: 'skills',
      key: 'skills',
      width: 200,
      ellipsis: true,
      render: (v) => {
        try {
          const skills = typeof v === 'string' ? JSON.parse(v) : (v || []);
          return (
            <Flex gap={4} wrap="wrap">
              {(skills || []).slice(0, 4).map((s, i) => (
                <Tag key={i} style={{ fontSize: 10, borderRadius: 4, margin: 0, lineHeight: '18px' }}>{s}</Tag>
              ))}
            </Flex>
          );
        } catch { return <Text type="secondary">-</Text>; }
      },
    },
    {
      title: '评分',
      dataIndex: 'ats_score',
      key: 'score',
      width: 85,
      align: 'center',
      render: (v) => {
        const s = v || 0;
        const meta = scoreMeta(s);
        return (
          <Badge count={`${s}分`} style={{
            backgroundColor: meta.bg, color: meta.color,
            fontWeight: 600, fontSize: 11, borderRadius: 4,
            lineHeight: '18px',
          }} />
        );
      },
    },
    {
      title: '地点',
      dataIndex: 'location',
      key: 'loc',
      width: 100,
      ellipsis: true,
      render: (v, r) => {
        const loc = v || r.current_location;
        return loc ? <Text style={{ fontSize: 12 }}><EnvironmentOutlined style={{ marginRight: 2, color: '#8c8c8c' }} />{loc}</Text> : <Text type="secondary">-</Text>;
      },
    },
  ];

  const jobColumns = [
    { title: '职位名称', dataIndex: 'title', key: 'title', width: 220, render: (v) => <Text strong>{v}</Text> },
    { title: '公司', dataIndex: 'company', key: 'company', width: 160, render: (v) => v || '-' },
    {
      title: '薪资', dataIndex: 'salary_range', key: 'salary', width: 130,
      render: (v) => v ? <Text style={{ color: '#722ed1' }}>{v}</Text> : '-',
    },
    {
      title: '状态', dataIndex: 'status', key: 'status', width: 80,
      render: (v) => <Tag color={v === 'active' ? 'green' : 'default'} style={{ borderRadius: 4 }}>
        {v === 'active' ? '活跃' : '关闭'}
      </Tag>,
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'desc',
      ellipsis: true,
      render: (v) => {
        const text = (v || '').slice(0, 80);
        return <Text type="secondary" style={{ fontSize: 12 }}>{text}{v && v.length > 80 ? '...' : ''}</Text>;
      },
    },
  ];

  return (
    <div style={{ maxWidth: 1200, margin: '0 auto' }}>
      <Card style={{ borderRadius: 10, marginBottom: 14 }} styles={{ body: { padding: 20 } }}>
        <Flex vertical gap={14}>
          <Segmented
            value={type}
            onChange={(v) => { setType(v); setResults([]); setSearched(false); }}
            size="middle"
            options={[
              { value: 'candidate', label: <><UserOutlined /> 候选人</> },
              { value: 'job', label: <><SolutionOutlined /> 岗位</> },
            ]}
          />
          <Input
            size="large"
            placeholder={
              type === 'candidate'
                ? '搜索姓名、公司、岗位、技能、学校…（含PDF全文）'
                : '搜索职位名称、公司、技能要求…'
            }
            prefix={<SearchOutlined style={{ color: '#bfbfbf' }} />}
            value={query}
            onChange={e => setQuery(e.target.value)}
            onPressEnter={() => doSearch()}
            allowClear
            style={{ borderRadius: 8 }}
            suffix={
              <Button
                type="primary"
                onClick={() => doSearch()}
                loading={loading}
                style={{ borderRadius: 8 }}
                icon={<SearchOutlined />}
              >搜索</Button>
            }
          />
        </Flex>
      </Card>

      {loading && (
        <Flex justify="center" style={{ padding: 60 }}>
          <Spin tip="搜索中…" size="large" />
        </Flex>
      )}

      {searched && !loading && (
        <Card
          style={{ borderRadius: 10 }}
          title={
            <Flex align="center" gap={8}>
              <ThunderboltOutlined style={{ color: '#1677ff' }} />
              <Text style={{ fontSize: 13, fontWeight: 600 }}>搜索结果</Text>
              <Tag color="blue" style={{ borderRadius: 4 }}>{total} 条</Tag>
              <Text type="secondary" style={{ fontSize: 12, flex: 1, textAlign: 'right' }}>
                搜索「{query}」的{type === 'candidate' ? '候选人' : '岗位'}
              </Text>
            </Flex>
          }
          styles={{ body: { padding: 0 } }}
        >
          {results.length === 0 ? (
            <Empty style={{ padding: 40 }} description={`未找到匹配「${query}」的${type === 'candidate' ? '候选人' : '职位'}`} />
          ) : (
            <Table
              dataSource={results}
              columns={type === 'candidate' ? candidateColumns : jobColumns}
              rowKey={(r) => r.id || r.title}
              pagination={{
                pageSize: 50,
                total: total,
                showTotal: (t) => `共 ${t} 条`,
                showSizeChanger: true,
                pageSizeOptions: ['20', '50', '100'],
                onChange: (p, ps) => doSearch(p, ps),
              }}
              size="middle"
              style={{ borderRadius: 10 }}
            />
          )}
        </Card>
      )}
    </div>
  );
}
