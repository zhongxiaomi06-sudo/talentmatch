import React, { useState, useEffect } from 'react';
import {
  Row, Col, Card, Typography, Spin, Tag, Space,
  List, Progress, Flex, Avatar, Statistic, Divider,
} from 'antd';
import {
  TeamOutlined, SolutionOutlined, ThunderboltOutlined,
  RiseOutlined, AimOutlined, ArrowUpOutlined,
  ClockCircleOutlined, CheckCircleOutlined,
  RightOutlined, RobotOutlined, DatabaseOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text, Title } = Typography;

const quickActions = [
  { key: 'candidates', icon: <TeamOutlined />, title: '人才库', desc: '浏览候选人', color: '#1677ff', bg: '#e6f4ff' },
  { key: 'jobs', icon: <SolutionOutlined />, title: '职位库', desc: '管理职位', color: '#722ed1', bg: '#f9f0ff' },
  { key: 'match', icon: <ThunderboltOutlined />, title: '智能匹配', desc: 'JD 快速匹配', color: '#13c2c2', bg: '#e6fffb' },
  { key: 'batch', icon: <DatabaseOutlined />, title: '批量导入', desc: '解析简历文件', color: '#52c41a', bg: '#f6ffed' },
];

export default function Dashboard({ navigate }) {
  const [stats, setStats] = useState(null);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.getHealth().catch(() => null),
      api.getStats().catch(() => null),
    ]).then(([h, s]) => {
      setHealth(h);
      setStats(s || h?.stats);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <Flex justify="center" align="center" style={{ height: 400 }}>
        <Spin size="large" tip="加载中..." />
      </Flex>
    );
  }

  const candidates = stats?.candidates || 0;
  const activeJobs = stats?.active_jobs || 0;
  const matches = stats?.matches || 0;
  const feedback = stats?.feedback || 0;

  return (
    <div style={{ maxWidth: 1400, margin: '0 auto' }}>
      {/* Welcome */}
      <div style={{ marginBottom: 20 }}>
        <Title level={4} style={{ margin: 0, fontSize: 18 }}>👋 早上好，Mia</Title>
        <Text type="secondary" style={{ fontSize: 12 }}>
          今天是 2026年6月16日 · 系统运行正常
        </Text>
      </div>

      {/* KPI Cards — Ant Design Pro style */}
      <Row gutter={[14, 14]}>
        <Col xs={12} sm={12} md={6}>
          <Card
            hoverable
            style={{ borderRadius: 10, cursor: 'pointer' }}
            styles={{ body: { padding: '16px 18px' } }}
            onClick={() => navigate('candidates')}
          >
            <Flex justify="space-between" align="flex-start">
              <div>
                <Text type="secondary" style={{ fontSize: 11, display: 'block', marginBottom: 4 }}>候选人</Text>
                <Text style={{ fontSize: 28, fontWeight: 700, color: '#262626' }}>{candidates}</Text>
                <div style={{ marginTop: 4 }}>
                  <Text style={{ fontSize: 11, color: '#52c41a' }}>
                    <ArrowUpOutlined /> +3 <Text type="secondary" style={{ fontSize: 10 }}>vs 上月</Text>
                  </Text>
                </div>
              </div>
              <Avatar size={44} icon={<TeamOutlined />} style={{ background: '#e6f4ff', color: '#1677ff' }} />
            </Flex>
            <Divider style={{ margin: '10px 0 4px' }} />
            <Flex justify="space-between">
              <Text type="secondary" style={{ fontSize: 10 }}>本日新增</Text>
              <Text style={{ fontSize: 12, fontWeight: 500, color: '#1677ff' }}>1 人</Text>
            </Flex>
          </Card>
        </Col>
        <Col xs={12} sm={12} md={6}>
          <Card
            hoverable
            style={{ borderRadius: 10, cursor: 'pointer' }}
            styles={{ body: { padding: '16px 18px' } }}
            onClick={() => navigate('jobs')}
          >
            <Flex justify="space-between" align="flex-start">
              <div>
                <Text type="secondary" style={{ fontSize: 11, display: 'block', marginBottom: 4 }}>活跃职位</Text>
                <Text style={{ fontSize: 28, fontWeight: 700, color: '#262626' }}>{activeJobs}</Text>
                <div style={{ marginTop: 4 }}>
                  <Text style={{ fontSize: 11, color: '#faad14' }}>
                    <ArrowUpOutlined /> +2 <Text type="secondary" style={{ fontSize: 10 }}>vs 上月</Text>
                  </Text>
                </div>
              </div>
              <Avatar size={44} icon={<SolutionOutlined />} style={{ background: '#f9f0ff', color: '#722ed1' }} />
            </Flex>
            <Divider style={{ margin: '10px 0 4px' }} />
            <Flex justify="space-between">
              <Text type="secondary" style={{ fontSize: 10 }}>紧急职位</Text>
              <Text style={{ fontSize: 12, fontWeight: 500, color: '#ff4d4f' }}>2 个</Text>
            </Flex>
          </Card>
        </Col>
        <Col xs={12} sm={12} md={6}>
          <Card
            hoverable
            style={{ borderRadius: 10, cursor: 'pointer' }}
            styles={{ body: { padding: '16px 18px' } }}
            onClick={() => navigate('match')}
          >
            <Flex justify="space-between" align="flex-start">
              <div>
                <Text type="secondary" style={{ fontSize: 11, display: 'block', marginBottom: 4 }}>匹配记录</Text>
                <Text style={{ fontSize: 28, fontWeight: 700, color: '#262626' }}>{matches}</Text>
                <div style={{ marginTop: 4 }}>
                  <Text style={{ fontSize: 11, color: '#13c2c2' }}>
                    <ArrowUpOutlined /> +5 <Text type="secondary" style={{ fontSize: 10 }}>vs 上月</Text>
                  </Text>
                </div>
              </div>
              <Avatar size={44} icon={<ThunderboltOutlined />} style={{ background: '#e6fffb', color: '#13c2c2' }} />
            </Flex>
            <Divider style={{ margin: '10px 0 4px' }} />
            <Flex justify="space-between">
              <Text type="secondary" style={{ fontSize: 10 }}>平均分</Text>
              <Text style={{ fontSize: 12, fontWeight: 500, color: '#52c41a' }}>72 分</Text>
            </Flex>
          </Card>
        </Col>
        <Col xs={12} sm={12} md={6}>
          <Card
            style={{ borderRadius: 10 }}
            styles={{ body: { padding: '16px 18px' } }}
          >
            <Flex justify="space-between" align="flex-start">
              <div>
                <Text type="secondary" style={{ fontSize: 11, display: 'block', marginBottom: 4 }}>反馈标注</Text>
                <Text style={{ fontSize: 28, fontWeight: 700, color: '#262626' }}>{feedback}</Text>
              </div>
              <Avatar size={44} icon={<CheckCircleOutlined />} style={{ background: '#fff7e6', color: '#fa8c16' }} />
            </Flex>
            <Divider style={{ margin: '10px 0 4px' }} />
            <Flex justify="space-between">
              <Text type="secondary" style={{ fontSize: 10 }}>今日反馈</Text>
              <Text style={{ fontSize: 12, fontWeight: 500, color: '#722ed1' }}>0 条</Text>
            </Flex>
          </Card>
        </Col>
      </Row>

      <Row gutter={[14, 14]} style={{ marginTop: 14 }}>
        {/* Quick Actions */}
        <Col xs={24} md={12}>
          <Card
            title={
              <Flex align="center" gap={8}>
                <AimOutlined style={{ color: '#1677ff' }} />
                <Text style={{ fontSize: 13, fontWeight: 600 }}>快速操作</Text>
              </Flex>
            }
            style={{ borderRadius: 10, height: '100%' }}
          >
            <Row gutter={[10, 10]}>
              {quickActions.map((item) => (
                <Col span={12} key={item.key}>
                  <Card
                    hoverable
                    size="small"
                    style={{ borderRadius: 8, background: item.bg, border: 'none' }}
                    styles={{ body: { padding: '14px', cursor: 'pointer' } }}
                    onClick={() => navigate(item.key)}
                  >
                    <Flex align="center" gap={10}>
                      <Avatar
                        size={32}
                        icon={item.icon}
                        style={{ background: 'transparent', color: item.color, fontSize: 18 }}
                      />
                      <div>
                        <Text strong style={{ fontSize: 13, display: 'block', color: '#262626' }}>{item.title}</Text>
                        <Text type="secondary" style={{ fontSize: 11 }}>{item.desc}</Text>
                      </div>
                    </Flex>
                  </Card>
                </Col>
              ))}
            </Row>
          </Card>
        </Col>

        {/* System status */}
        <Col xs={24} md={12}>
          <Card
            title={
              <Flex align="center" gap={8}>
                <RiseOutlined style={{ color: '#52c41a' }} />
                <Text style={{ fontSize: 13, fontWeight: 600 }}>系统状态</Text>
              </Flex>
            }
            style={{ borderRadius: 10, height: '100%' }}
          >
            <Row gutter={[14, 14]}>
              <Col span={12}>
                <Card
                  size="small"
                  style={{ borderRadius: 8, background: '#fafafa', border: '1px solid #f0f0f0' }}
                >
                  <Flex vertical gap={6}>
                    <Flex align="center" gap={6}>
                      <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#52c41a', display: 'inline-block' }} />
                      <Text style={{ fontSize: 12, fontWeight: 500 }}>AI 服务</Text>
                    </Flex>
                    <Text style={{ fontSize: 11, color: '#595959' }}>
                      <RobotOutlined style={{ marginRight: 4 }} />DeepSeek · 正常
                    </Text>
                    <Text style={{ fontSize: 11, color: '#595959' }}>FastAPI · 8878</Text>
                    <Progress percent={100} size="small" showInfo={false} strokeColor="#52c41a" />
                  </Flex>
                </Card>
              </Col>
              <Col span={12}>
                <Card
                  size="small"
                  style={{ borderRadius: 8, background: '#fafafa', border: '1px solid #f0f0f0' }}
                >
                  <Flex vertical gap={6}>
                    <Flex align="center" gap={6}>
                      <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#52c41a', display: 'inline-block' }} />
                      <Text style={{ fontSize: 12, fontWeight: 500 }}>数据层</Text>
                    </Flex>
                    <Text style={{ fontSize: 11, color: '#595959' }}>
                      <DatabaseOutlined style={{ marginRight: 4 }} />SQLite + FTS5
                    </Text>
                    <Text style={{ fontSize: 11, color: '#595959' }}>{candidates}名候选人 · {activeJobs}个职位</Text>
                    <Progress percent={100} size="small" showInfo={false} strokeColor="#52c41a" />
                  </Flex>
                </Card>
              </Col>
            </Row>
          </Card>
        </Col>
      </Row>

      {/* Recent Activity */}
      <Row gutter={[14, 14]} style={{ marginTop: 14 }}>
        <Col span={24}>
          <Card
            title={
              <Flex align="center" gap={8}>
                <ClockCircleOutlined style={{ color: '#faad14' }} />
                <Text style={{ fontSize: 13, fontWeight: 600 }}>最近动态</Text>
              </Flex>
            }
            style={{ borderRadius: 10 }}
          >
            <List
              size="small"
              dataSource={[
                { time: '10:30', action: '系统部署完成 · 阿里云 ECS', type: '系统', color: '#1677ff', bg: '#e6f4ff' },
                { time: '06-15', action: 'York & Mia 沟通会议完成', type: '会议', color: '#722ed1', bg: '#f9f0ff' },
                { time: '06-14', action: '简历解析管线优化完成', type: '开发', color: '#13c2c2', bg: '#e6fffb' },
                { time: '06-13', action: 'React + Ant Design v6 前端重构上线', type: '开发', color: '#52c41a', bg: '#f6ffed' },
              ]}
              renderItem={(item) => (
                <List.Item style={{ padding: '10px 4px' }}>
                  <List.Item.Meta
                    avatar={
                      <Avatar size={8} style={{
                        background: item.color,
                        marginTop: 6,
                        flexShrink: 0,
                      }} />
                    }
                    title={
                      <Flex align="center" gap={8}>
                        <Text style={{ fontSize: 12 }}>{item.action}</Text>
                        <Tag color={item.color} style={{ fontSize: 10, lineHeight: '18px' }}>{item.type}</Tag>
                      </Flex>
                    }
                    description={
                      <Text type="secondary" style={{ fontSize: 11 }}>{item.time}</Text>
                    }
                  />
                </List.Item>
              )}
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
}
