import React, { useState } from 'react';
import {
  Input, Button, Table, Tag, Typography, Segmented, message,
  Card, Space, Row, Col, Empty, Spin, Flex, Avatar,
} from 'antd';
import {
  SearchOutlined, ThunderboltOutlined, UserOutlined,
  SolutionOutlined, EnvironmentOutlined, DollarOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text } = Typography;

export default function Search() {
  const [query, setQuery] = useState('');
  const [type, setType] = useState('candidate');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  const doSearch = async () => {
    if (!query.trim()) { message.warning('请输入搜索词'); return; }
    setLoading(true);
    setSearched(true);
    try {
      const data = type === 'candidate'
        ? await api.getCandidates(query)
        : await api.getJobs();
      setResults(Array.isArray(data) ? data : []);
    } catch (e) {
      message.error('搜索失败');
    }
    setLoading(false);
  };

  const candidateColumns = [
    {
      title: '候选人',
      dataIndex: 'name',
      key: 'name',
      width: 200,
      render: (v) => (
        <Flex align="center" gap={8}>
          <Avatar size={28} style={{ background: '#e6f4ff', color: '#1677ff', fontWeight: 600 }}>
            {(v || '?')[0]}
          </Avatar>
          <Text strong>{v}</Text>
        </Flex>
      ),
    },
    { title: '当前公司', dataIndex: 'current_company', key: 'company', render: (v) => v || '-' },
    { title: '职位', dataIndex: 'current_role', key: 'role', render: (v) => v || '-' },
    {
      title: '评分', dataIndex: 'ats_score', key: 'score', width: 90, align: 'center',
      render: (v) => {
        const score = v || 0;
        const color = score >= 80 ? '#52c41a' : score >= 60 ? '#faad14' : '#ff4d4f';
        return <Tag color={color} style={{ fontWeight: 600, borderRadius: 4 }}>{score}%</Tag>;
      },
    },
  ];

  const jobColumns = [
    { title: '职位名称', dataIndex: 'title', key: 'title', render: (v) => <Text strong>{v}</Text> },
    { title: '公司', dataIndex: 'company', key: 'company', render: (v) => v || '-' },
    {
      title: '薪资', dataIndex: 'salary_range', key: 'salary',
      render: (v) => v ? <Text style={{ color: '#722ed1' }}>{v}</Text> : '-',
    },
    {
      title: '状态', dataIndex: 'status', key: 'status', width: 80,
      render: (v) => <Tag color={v === 'active' ? 'green' : 'default'} style={{ borderRadius: 4 }}>
        {v === 'active' ? '活跃' : '关闭'}
      </Tag>,
    },
  ];

  return (
    <div style={{ maxWidth: 1000, margin: '0 auto' }}>
      <Card
        style={{ borderRadius: 10, marginBottom: 14 }}
        styles={{ body: { padding: 20 } }}
      >
        <Flex vertical gap={14}>
          <Segmented
            value={type}
            onChange={setType}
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
                placeholder="自然语言搜索姓名、公司、技能..."
                prefix={<SearchOutlined style={{ color: '#bfbfbf' }} />}
                value={query}
                onChange={e => setQuery(e.target.value)}
                onPressEnter={doSearch}
                allowClear
                style={{ borderRadius: 8 }}
              />
            </Col>
            <Col>
              <Button
                type="primary"
                size="large"
                onClick={doSearch}
                loading={loading}
                style={{ borderRadius: 8, paddingInline: 24 }}
              >
                <SearchOutlined /> 搜索
              </Button>
            </Col>
          </Row>
        </Flex>
      </Card>

      {loading && (
        <Flex justify="center" style={{ padding: 60 }}>
          <Spin tip="搜索中..." size="large" />
        </Flex>
      )}

      {searched && !loading && results.length === 0 && (
        <Card style={{ borderRadius: 10, textAlign: 'center', padding: 40 }}>
          <Empty description={
            <span>
              未找到匹配「<Text strong>{query}</Text>」的{type === 'candidate' ? '候选人' : '职位'}
            </span>
          } />
        </Card>
      )}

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
            rowKey={(r) => r.id || r.title}
            loading={loading}
            pagination={{ pageSize: 20, showTotal: (t) => `共 ${t} 条` }}
            size="middle"
            style={{ borderRadius: 10 }}
          />
        </Card>
      )}
    </div>
  );
}
