import React, { useState, useEffect } from 'react';
import {
  Card, Input, Button, Table, Tag, Typography, Spin, message,
  Space, Row, Col, Statistic, Progress, Tooltip, Empty, Divider,
} from 'antd';
import {
  ThunderboltOutlined, ClearOutlined, FileTextOutlined,
  StarOutlined, CheckCircleOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text } = Typography;
const { TextArea } = Input;

function getScoreColor(score) {
  return score >= 80 ? '#52c41a' : score >= 60 ? '#faad14' : '#ff4d4f';
}

export default function Match({ params }) {
  const [jd, setJd] = useState('');
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  useEffect(() => {
    if (params?.jobId) {
      api.getJob(params.jobId).then(j => {
        if (j.description) setJd(j.description);
      }).catch(() => {});
    }
  }, [params?.jobId]);

  const doMatch = async () => {
    if (!jd.trim()) { message.warning('请输入职位描述'); return; }
    setLoading(true);
    setSearched(true);
    try {
      const res = await api.fastMatch(jd);
      setMatches(res.matches || []);
    } catch (e) {
      message.error(`匹配失败: ${e.message || e}`);
    }
    setLoading(false);
  };

  // Compute score distribution
  const scoreBands = { '80-100': 0, '60-79': 0, '40-59': 0, '0-39': 0 };
  matches.forEach(m => {
    const s = Math.round((m.overall_score || 0) * 100);
    if (s >= 80) scoreBands['80-100']++;
    else if (s >= 60) scoreBands['60-79']++;
    else if (s >= 40) scoreBands['40-59']++;
    else scoreBands['0-39']++;
  });

  const columns = [
    {
      title: '候选人', dataIndex: 'candidate_name', key: 'name', width: 120,
      render: (v) => (
        <Space>
          <span style={{
            width: 24, height: 24, borderRadius: '50%',
            background: '#e6f4ff', display: 'inline-flex',
            alignItems: 'center', justifyContent: 'center',
            fontSize: 11, color: '#1677ff', fontWeight: 600,
          }}>
            {(v || '?')[0]}
          </span>
          <Text strong style={{ fontSize: 13 }}>{v}</Text>
        </Space>
      ),
    },
    {
      title: '匹配度', dataIndex: 'overall_score', key: 'score', width: 120, align: 'center',
      sorter: (a, b) => (b.overall_score || 0) - (a.overall_score || 0),
      render: (v) => {
        const score = Math.round((v || 0) * 100);
        return (
          <Tooltip title={`综合评分: ${score}%`}>
            <div style={{ textAlign: 'center' }}>
              <Text style={{
                fontSize: 18, fontWeight: 700,
                color: getScoreColor(score),
                display: 'block',
              }}>
                {score}%
              </Text>
              <Progress
                percent={score}
                size="small"
                showInfo={false}
                strokeColor={getScoreColor(score)}
                trailColor="#f0f0f0"
                style={{ width: 80, margin: '2px auto 0' }}
              />
            </div>
          </Tooltip>
        );
      },
    },
    {
      title: '技能匹配', dataIndex: 'matched_skills', key: 'skills',
      render: (v) => {
        const skills = Array.isArray(v) ? v : [];
        if (!skills.length) return <Tag style={{ fontSize: 10 }}>-</Tag>;
        return (
          <Space size={[3, 3]} wrap>
            {skills.slice(0, 5).map(s => (
              <Tag key={s} color="green" style={{ fontSize: 10, borderRadius: 4 }}>{s}</Tag>
            ))}
            {skills.length > 5 && (
              <Tooltip title={skills.slice(5).join(', ')}>
                <Tag style={{ fontSize: 10 }}>+{skills.length - 5}</Tag>
              </Tooltip>
            )}
          </Space>
        );
      },
    },
    {
      title: '当前职位', dataIndex: 'current_role', key: 'role',
      render: (v) => <Text style={{ fontSize: 12 }}>{v || '-'}</Text>,
    },
    {
      title: '公司', dataIndex: 'current_company', key: 'company',
      render: (v) => <Text style={{ fontSize: 12 }}>{v || '-'}</Text>,
    },
    {
      title: '经验', dataIndex: 'years_experience', key: 'exp', width: 70, align: 'center',
      render: (v) => <Tag style={{ fontSize: 10 }}>{v || 0}年</Tag>,
    },
  ];

  return (
    <div>
      <Row gutter={[14, 14]}>
        {/* JD Input */}
        <Col xs={24} md={12}>
          <Card
            title={<Space><FileTextOutlined />职位描述</Space>}
            style={{ borderRadius: 10, height: '100%' }}
          >
            <TextArea
              value={jd}
              onChange={e => setJd(e.target.value)}
              placeholder="粘贴职位描述或岗位需求…&#10;包括职责、要求、任职资格等详细信息"
              rows={8}
              style={{ fontSize: 13, borderRadius: 8 }}
            />
            <div style={{ marginTop: 12 }}>
              <Space>
                <Button
                  type="primary"
                  icon={<ThunderboltOutlined />}
                  onClick={doMatch}
                  loading={loading}
                  size="large"
                  style={{ borderRadius: 8 }}
                >
                  开始匹配
                </Button>
                <Button
                  icon={<ClearOutlined />}
                  onClick={() => { setJd(''); setMatches([]); setSearched(false); }}
                >
                  清除
                </Button>
              </Space>
            </div>
          </Card>
        </Col>

        {/* Match results summary */}
        <Col xs={24} md={12}>
          <Card
            title={<Space><StarOutlined />匹配结果</Space>}
            style={{ borderRadius: 10, height: '100%' }}
          >
            {!searched ? (
              <div style={{
                display: 'flex', flexDirection: 'column',
                alignItems: 'center', justifyContent: 'center',
                height: 200, color: '#bfbfbf',
              }}>
                <ThunderboltOutlined style={{ fontSize: 40, marginBottom: 12 }} />
                <Text type="secondary">输入职位描述后点击「开始匹配」</Text>
              </div>
            ) : loading ? (
              <div style={{ textAlign: 'center', padding: 60 }}>
                <Spin tip="正在匹配…" size="large" />
              </div>
            ) : matches.length === 0 ? (
              <Empty description="未找到匹配的候选人" />
            ) : (
              <div>
                <Row gutter={[8, 8]}>
                  <Col span={8}>
                    <Statistic
                      title="匹配候选人"
                      value={matches.length}
                      valueStyle={{ fontSize: 24, fontWeight: 700, color: '#1677ff' }}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="平均匹配度"
                      value={Math.round(matches.reduce((s, m) => s + (m.overall_score || 0), 0) / matches.length * 100)}
                      suffix="%"
                      valueStyle={{ fontSize: 24, fontWeight: 700, color: '#722ed1' }}
                    />
                  </Col>
                  <Col span={8}>
                    <Statistic
                      title="高分 (80%+)"
                      value={scoreBands['80-100']}
                      valueStyle={{
                        fontSize: 24, fontWeight: 700,
                        color: scoreBands['80-100'] > 0 ? '#52c41a' : '#8c8c8c',
                      }}
                    />
                  </Col>
                </Row>
                <Divider style={{ margin: '12px 0' }} />
                <Text type="secondary" style={{ fontSize: 11 }}>评分分布</Text>
                {Object.entries(scoreBands).filter(([, v]) => v > 0).map(([band, count]) => (
                  <div key={band} style={{ marginTop: 6 }}>
                    <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                      <Text style={{ fontSize: 11 }}>{band} 分</Text>
                      <Text style={{ fontSize: 11 }}>{count} 人</Text>
                    </Space>
                    <Progress
                      percent={Math.round(count / matches.length * 100)}
                      size="small"
                      showInfo={false}
                      strokeColor={getScoreColor(parseInt(band))}
                      trailColor="#f0f0f0"
                    />
                  </div>
                ))}
              </div>
            )}
          </Card>
        </Col>
      </Row>

      {/* Match results table */}
      {searched && !loading && matches.length > 0 && (
        <Card
          style={{ borderRadius: 10, marginTop: 14 }}
          title={
            <Space>
              <CheckCircleOutlined style={{ color: '#52c41a' }} />
              <Text strong>匹配候选人列表</Text>
              <Tag color="blue">{matches.length} 人</Tag>
            </Space>
          }
          styles={{ body: { padding: 0 } }}
        >
          <Table
            dataSource={matches}
            columns={columns}
            rowKey={(_, i) => i}
            pagination={{ pageSize: 20, showTotal: (t) => `共 ${t} 位候选人` }}
            size="middle"
            scroll={{ x: 700 }}
          />
        </Card>
      )}
    </div>
  );
}
