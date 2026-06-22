import React, { useState, useEffect } from 'react';
import {
  Card, Input, Button, Table, Tag, Typography, Spin, message,
  Space, Row, Col, Statistic, Progress, Tooltip, Empty, Divider,
  Modal, Descriptions, Flex, Avatar, Tabs, Badge,
} from 'antd';
import {
  ThunderboltOutlined, ClearOutlined, FileTextOutlined,
  StarOutlined, CheckCircleOutlined, EyeOutlined,
  BankOutlined, EnvironmentOutlined, DollarOutlined,
  TrophyOutlined, BookOutlined, MailOutlined, PhoneOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text } = Typography;
const { TextArea } = Input;

function getScoreColor(score) {
  return score >= 80 ? '#52c41a' : score >= 60 ? '#faad14' : '#ff4d4f';
}

function scoreMeta(s) {
  const n = s || 0;
  const bands = [
    { min: 90, color: '#389e0d', bg: '#f6ffed' },
    { min: 80, color: '#52c41a', bg: '#f6ffed' },
    { min: 70, color: '#1677ff', bg: '#e6f4ff' },
    { min: 60, color: '#faad14', bg: '#fffbe6' },
    { min: 0,  color: '#ff4d4f', bg: '#fff2f0' },
  ];
  return bands.find(b => n >= b.min) || bands[bands.length - 1];
}

function parseSkills(v) {
  try {
    const p = typeof v === 'string' ? JSON.parse(v) : v;
    return Array.isArray(p) ? p : [];
  } catch { return []; }
}

export default function Match({ params, navigate }) {
  const [jd, setJd] = useState('');
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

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

  const openDetail = async (record) => {
    setDetail(record);
    setDetailLoading(true);
    try {
      if (record.candidate_id) {
        const full = await api.getCandidate(record.candidate_id);
        if (full) setDetail(full);
      }
    } catch { /* keep record data */ }
    setDetailLoading(false);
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
      render: (v, r) => (
        <a onClick={() => openDetail(r)} style={{ cursor: 'pointer' }}>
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
        </a>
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
            onRow={(r) => ({ onClick: () => openDetail(r), style: { cursor: 'pointer' } })}
          />
        </Card>
      )}

      {/* ── Candidate Detail Modal ── */}
      <Modal
        title={
          detail ? (
            <Flex align="center" gap={12}>
              <Avatar size={36} style={{ background: '#e6f4ff', color: '#1677ff', fontWeight: 600 }}>
                {(detail.name || detail.candidate_name || '?')[0]}
              </Avatar>
              <div>
                <Text strong style={{ fontSize: 16 }}>{detail.name || detail.candidate_name}</Text>
                {detail.current_role && (
                  <Text type="secondary" style={{ fontSize: 11, display: 'block' }}>
                    {detail.current_role}{detail.current_company ? ` @ ${detail.current_company}` : ''}
                  </Text>
                )}
              </div>
            </Flex>
          ) : '候选人详情'
        }
        open={!!detail || detailLoading}
        onCancel={() => setDetail(null)}
        footer={null}
        width={720}
        styles={{ body: { padding: '16px 20px', maxHeight: '70vh', overflowY: 'auto' } }}
        destroyOnClose
      >
        <Spin spinning={detailLoading}>
          {detail && (
            <div>
              <Card size="small" style={{ borderRadius: 8, background: '#fafafa', border: '1px solid #f0f0f0', marginBottom: 14 }}>
                <Flex gap={24} wrap="wrap">
                  <div style={{ textAlign: 'center', minWidth: 80 }}>
                    <Progress
                      type="circle"
                      percent={detail.ats_score || Math.round((detail.overall_score || 0) * 100) || 0}
                      size={60}
                      strokeColor={scoreMeta(detail.ats_score || Math.round((detail.overall_score || 0) * 100)).color}
                      trailColor="#f0f0f0"
                      format={p => <Flex vertical align="center"><span style={{ fontSize: 16, fontWeight: 700, color: scoreMeta(p).color }}>{p}</span><span style={{ fontSize: 9, color: '#8c8c8c' }}>分</span></Flex>}
                    />
                  </div>
                  <div style={{ flex: 1, display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(130px, 1fr))', gap: '8px 14px' }}>
                    {detail.years_experience != null && <div><Text type="secondary" style={{ fontSize: 10 }}>工作经验</Text><Text style={{ fontWeight: 500, fontSize: 13, display: 'block' }}>{detail.years_experience}年</Text></div>}
                    {detail.current_company && <div><Text type="secondary" style={{ fontSize: 10 }}>当前公司</Text><Text style={{ fontWeight: 500, fontSize: 13, display: 'block' }}><BankOutlined style={{ marginRight: 4, color: '#1677ff', fontSize: 10 }} />{detail.current_company}</Text></div>}
                    {detail.location && <div><Text type="secondary" style={{ fontSize: 10 }}>地点</Text><Text style={{ fontWeight: 500, fontSize: 13, display: 'block' }}><EnvironmentOutlined style={{ marginRight: 4, color: '#8c8c8c', fontSize: 10 }} />{detail.location}</Text></div>}
                    {(detail.salary_expected || detail.expected_salary) && <div><Text type="secondary" style={{ fontSize: 10 }}>期望薪资</Text><Text style={{ fontWeight: 500, fontSize: 13, color: '#722ed1', display: 'block' }}><DollarOutlined style={{ marginRight: 4, fontSize: 10 }} />{detail.salary_expected || detail.expected_salary}</Text></div>}
                    {detail.email && <div><Text type="secondary" style={{ fontSize: 10 }}>邮箱</Text><Text style={{ fontWeight: 500, fontSize: 12, display: 'block' }}>{detail.email}</Text></div>}
                    {detail.phone && <div><Text type="secondary" style={{ fontSize: 10 }}>电话</Text><Text style={{ fontWeight: 500, fontSize: 12, display: 'block' }}>{detail.phone}</Text></div>}
                  </div>
                </Flex>
              </Card>

              <Tabs
                defaultActiveKey="skills"
                items={[
                  {
                    key: 'summary',
                    label: <span><TrophyOutlined style={{ marginRight: 4 }} />职业画像</span>,
                    children: <div>
                      <Card size="small" style={{ borderRadius: 8, background: '#fafafa', border: '1px solid #f0f0f0' }}>
                        <Text style={{ fontSize: 12, color: '#434343', whiteSpace: 'pre-wrap', lineHeight: 1.8 }}>
                          {detail.summary || detail.ai_summary || `${detail.current_role || '专业'}职位，${detail.years_experience || '?'}年经验。${detail.current_company ? `现就职于${detail.current_company}` : ''}`}
                        </Text>
                      </Card>
                      {detail.explanation && (
                        <Card size="small" style={{ borderRadius: 8, marginTop: 10, background: '#fffbe6', border: '1px solid #ffe58f' }}>
                          <Text type="secondary" style={{ fontSize: 10 }}>AI 匹配分析</Text>
                          <Text style={{ fontSize: 12, display: 'block', marginTop: 4, whiteSpace: 'pre-wrap' }}>{detail.explanation}</Text>
                        </Card>
                      )}
                    </div>,
                  },
                  {
                    key: 'skills',
                    label: <span><StarOutlined style={{ marginRight: 4 }} />技能</span>,
                    children: (
                      <div>
                        {detail.matched_skills && detail.matched_skills.length > 0 && (
                          <div style={{ marginBottom: 12 }}>
                            <Text type="secondary" style={{ fontSize: 10 }}>已匹配</Text>
                            <Flex wrap="wrap" gap={4} style={{ marginTop: 4 }}>
                              {(Array.isArray(detail.matched_skills) ? detail.matched_skills : []).map(s => (
                                <Tag key={s} color="green" style={{ fontSize: 11, borderRadius: 4 }}>{s}</Tag>
                              ))}
                            </Flex>
                          </div>
                        )}
                        {detail.missing_skills && detail.missing_skills.length > 0 && (
                          <div>
                            <Text type="secondary" style={{ fontSize: 10 }}>缺失</Text>
                            <Flex wrap="wrap" gap={4} style={{ marginTop: 4 }}>
                              {(Array.isArray(detail.missing_skills) ? detail.missing_skills : []).map(s => (
                                <Tag key={s} color="red" style={{ fontSize: 11, borderRadius: 4 }}>{s}</Tag>
                              ))}
                            </Flex>
                          </div>
                        )}
                        <Divider style={{ margin: '12px 0' }} />
                        <Text type="secondary" style={{ fontSize: 10 }}>全部技能</Text>
                        <Flex wrap="wrap" gap={4} style={{ marginTop: 4 }}>
                          {parseSkills(detail.skills).map(s => (
                            <Tag key={s} color="blue" style={{ fontSize: 11, borderRadius: 4 }}>{s}</Tag>
                          ))}
                        </Flex>
                      </div>
                    ),
                  },
                  {
                    key: 'experience',
                    label: <span><BookOutlined style={{ marginRight: 4 }} />经历</span>,
                    children: (
                      <div>
                        {detail.work_experience && (() => {
                          try {
                            const w = typeof detail.work_experience === 'string' ? JSON.parse(detail.work_experience) : detail.work_experience;
                            if (Array.isArray(w) && w.length > 0) {
                              return w.map((item, i) => (
                                <Card key={i} size="small" style={{ borderRadius: 8, marginBottom: 8, borderLeft: '3px solid #1677ff' }}>
                                  <Flex justify="space-between">
                                    <Text strong style={{ fontSize: 13 }}>{item.position || item.role || ''}</Text>
                                    <Text type="secondary" style={{ fontSize: 11 }}>{item.start_date || ''} - {item.end_date || '至今'}</Text>
                                  </Flex>
                                  <Text style={{ fontSize: 12, color: '#595959', display: 'block', marginTop: 2 }}>{item.company || ''}</Text>
                                  {item.description && <Text style={{ fontSize: 11, color: '#8c8c8c', display: 'block', marginTop: 4 }}>{item.description}</Text>}
                                </Card>
                              ));
                            }
                            return <Text type="secondary">暂无工作经历数据</Text>;
                          } catch { return <Text type="secondary">暂无工作经历数据</Text>; }
                        })()}
                      </div>
                    ),
                  },
                ]}
              />

              <Divider style={{ margin: '12px 0' }} />
              <Flex justify="end" gap={8}>
                <Button onClick={() => { setDetail(null); navigate('candidates', { id: detail.id }); }}>查看完整档案</Button>
                <Button type="primary" icon={<ThunderboltOutlined />} onClick={() => setDetail(null)}>关闭</Button>
              </Flex>
            </div>
          )}
        </Spin>
      </Modal>
    </div>
  );
}
