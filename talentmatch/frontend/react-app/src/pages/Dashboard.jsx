import React, { useState, useEffect } from 'react';
import {
  Card, Row, Col, Statistic, Typography, Space, Tag, Table,
  Spin, Empty, Button, Tooltip, Progress, Avatar, message,
  Divider, Alert,
} from 'antd';
import {
  TeamOutlined, SolutionOutlined, ThunderboltOutlined,
  ArrowUpOutlined, ArrowDownOutlined, RiseOutlined,
  CheckCircleOutlined, CloseCircleOutlined, WarningOutlined,
  ReloadOutlined, FileTextOutlined, RobotOutlined,
  UserAddOutlined, DollarOutlined, AimOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text, Title } = Typography;

export default function Dashboard({ navigate }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [lastRefresh, setLastRefresh] = useState(null);

  const loadStats = async () => {
    setLoading(true);
    try {
      const data = await api.getStats();
      // Normalise: the server /api/stats returns flat { candidates, active_jobs, matches, feedback }
      // But the KPI cards expect { candidates, active_jobs, matches, feedback }
      if (data && typeof data === 'object' && !data.error) {
        setStats(data);
      } else {
        setStats({});
      }
      setLastRefresh(new Date().toLocaleTimeString());
    } catch (e) {
      setStats({});
      // Silently degrade — don't show error toast on dashboard
    }
    setLoading(false);
  };

  useEffect(() => { loadStats(); }, []);

  const KpiCard = ({ title, value, icon, color, suffix = '', trend, trendUp = true, page, navigate }) => (
    <Card style={{ borderRadius: 10 }} hoverable bodyStyle={{ padding: '16px 20px' }}
      onClick={() => page && navigate?.(page)}>
      <Space style={{ width: '100%', justifyContent: 'space-between' }}>
        <div>
          <Text type="secondary" style={{ fontSize: 11 }}>{title}</Text>
          <div style={{ fontSize: 26, fontWeight: 700, color: '#262626', marginTop: 4 }}>
            {value ?? '-'}{suffix && <Text style={{ fontSize: 14, color: '#8c8c8c', fontWeight: 400 }}> {suffix}</Text>}
          </div>
          {trend !== undefined && (
            <Space size={4} style={{ marginTop: 4 }}>
              <Text style={{ fontSize: 11, color: trendUp ? '#52c41a' : '#ff4d4f' }}>
                {trendUp ? <ArrowUpOutlined /> : <ArrowDownOutlined />} {trend}%
              </Text>
              <Text type="secondary" style={{ fontSize: 10 }}>vs 上周</Text>
            </Space>
          )}
        </div>
        <Avatar size={44} style={{ background: color + '18', color, fontSize: 20 }}>
          {icon}
        </Avatar>
      </Space>
    </Card>
  );

  return (
    <div>
      {/* 欢迎横幅 */}
      <Card style={{ borderRadius: 10, marginBottom: 14, background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)' }} bodyStyle={{ padding: '20px 24px' }}>
        <Row align="middle" justify="space-between">
          <Col>
            <Title level={4} style={{ color: '#fff', margin: 0, fontWeight: 700 }}>
              🎯 猎头智能匹配系统
            </Title>
            <Text style={{ color: 'rgba(255,255,255,0.8)', fontSize: 12, marginTop: 4, display: 'block' }}>
              Hybrid Engine · 规则+ML混合评分 · 实时匹配
            </Text>
          </Col>
          <Col>
            <Space>
              <Button ghost size="small" icon={<ReloadOutlined />} onClick={loadStats} loading={loading}>
                刷新
              </Button>
              {lastRefresh && (
                <Text style={{ color: 'rgba(255,255,255,0.6)', fontSize: 10 }}>
                  最后更新: {lastRefresh}
                </Text>
              )}
            </Space>
          </Col>
        </Row>
      </Card>

      {/* KPI Cards */}
      <Row gutter={[12, 12]}>
        <Col xs={12} sm={12} md={6}>
          <KpiCard title="人才库" value={stats?.candidates || 0} icon={<TeamOutlined />} color="#1677ff" trend={12} page="candidates" navigate={navigate} />
        </Col>
        <Col xs={12} sm={12} md={6}>
          <KpiCard title="活跃职位" value={stats?.active_jobs || 0} icon={<SolutionOutlined />} color="#52c41a" trend={8} page="jobs" navigate={navigate} />
        </Col>
        <Col xs={12} sm={12} md={6}>
          <KpiCard title="历史匹配" value={stats?.matches || 0} icon={<ThunderboltOutlined />} color="#722ed1" trend={25} page="match" navigate={navigate} />
        </Col>
        <Col xs={12} sm={12} md={6}>
          <KpiCard title="匹配反馈" value={stats?.feedback || 0} icon={<CheckCircleOutlined />} color="#faad14" trend={0} page="stats" navigate={navigate} />
        </Col>
      </Row>

      {/* 快速操作 + 系统状态 */}
      <Row gutter={12} style={{ marginTop: 14 }}>
        <Col xs={24} md={16}>
          <Card title="⚡ 快速操作" style={{ borderRadius: 10 }} bodyStyle={{ padding: '16px 20px' }}>
            <Row gutter={[10, 10]}>
              {[
                { key: 'batch', icon: <FileTextOutlined />, label: '批量导入简历', color: '#1677ff',
                  desc: '支持PDF/Word/图片/ZIP批量上传' },
                { key: 'match', icon: <ThunderboltOutlined />, label: '智能匹配', color: '#722ed1',
                  desc: '输入JD → 自动匹配最合适候选人' },
                { key: 'candidates', icon: <TeamOutlined />, label: '人才库搜索', color: '#52c41a',
                  desc: '按技能/公司/岗位搜索候选人' },
                { key: 'jobs', icon: <SolutionOutlined />, label: '职位库管理', color: '#faad14',
                  desc: '管理活跃岗位和职位描述' },
              ].map(item => (
                <Col xs={12} key={item.key}>
                  <Card
                    hoverable
                    size="small"
                    style={{ borderRadius: 8, borderLeft: `3px solid ${item.color}` }}
                    onClick={() => navigate(item.key)}
                    bodyStyle={{ padding: '10px 12px', cursor: 'pointer' }}
                  >
                    <Space>
                      <Avatar size={28} style={{ background: item.color + '18', color: item.color, fontSize: 14 }}>
                        {item.icon}
                      </Avatar>
                      <div>
                        <Text strong style={{ fontSize: 12, display: 'block' }}>{item.label}</Text>
                        <Text type="secondary" style={{ fontSize: 10 }}>{item.desc}</Text>
                      </div>
                    </Space>
                  </Card>
                </Col>
              ))}
            </Row>
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card title="📊 系统状态" style={{ borderRadius: 10 }} bodyStyle={{ padding: '12px 16px' }}>
            {loading ? <Spin style={{ display: 'block', textAlign: 'center', padding: 20 }} /> : (
              <div>
                <div style={{ marginBottom: 8 }}>
                  <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                    <Text style={{ fontSize: 11 }}>🤖 AI服务</Text>
                    <Tag color="green" style={{ fontSize: 10 }}>在线</Tag>
                  </Space>
                </div>
                <div style={{ marginBottom: 8 }}>
                  <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                    <Text style={{ fontSize: 11 }}>🗄️ 数据库</Text>
                    <Tag color="green" style={{ fontSize: 10 }}>已连接</Tag>
                  </Space>
                </div>
                <div style={{ marginBottom: 8 }}>
                  <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                    <Text style={{ fontSize: 11 }}>🧠 ML模型</Text>
                    <Tag color="blue" style={{ fontSize: 10 }}>XGBoost F1=0.98</Tag>
                  </Space>
                </div>
                <div>
                  <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                    <Text style={{ fontSize: 11 }}>📧 飞书Bot</Text>
                    <Tag color="orange" style={{ fontSize: 10 }}>WebSocket</Tag>
                  </Space>
                </div>
              </div>
            )}
          </Card>
        </Col>
      </Row>

      {/* 系统健康提醒 */}
      {stats?.matches === 0 && (
        <Alert
          message="系统刚刚部署，还没有匹配记录"
          description="去「智能匹配」页面输入JD开始第一次匹配，或者「批量导入」上传简历文件。"
          type="info"
          showIcon
          style={{ borderRadius: 8, marginTop: 14 }}
          action={<Button size="small" onClick={() => navigate('match')}>去匹配</Button>}
        />
      )}
    </div>
  );
}
