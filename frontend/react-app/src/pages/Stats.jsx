import React, { useState, useEffect } from 'react';
import {
  Row, Col, Card, Statistic, Spin, Typography,
  Space, Progress, Table, Tag, Divider, Empty,
} from 'antd';
import {
  EyeOutlined, ClockCircleOutlined, LikeOutlined,
  DislikeOutlined, RiseOutlined, TeamOutlined,
  PieChartOutlined, ThunderboltOutlined,
  BankOutlined, ToolOutlined, DollarOutlined,
  ReadOutlined, GlobalOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text, Title } = Typography;

const COLORS = ['#1677ff', '#52c41a', '#722ed1', '#fa8c16', '#eb2f96', '#13c2c2'];

export default function Stats() {
  const [loading, setLoading] = useState(true);
  const [sourceData, setSourceData] = useState([]);
  const [skillData, setSkillData] = useState([]);
  const [industryData, setIndustryData] = useState([]);
  const [salaryData, setSalaryData] = useState([]);
  const [educationData, setEducationData] = useState([]);
  const [statsData, setStatsData] = useState(null);
  const [health, setHealth] = useState(null);
  const [tracking, setTracking] = useState(null);

  useEffect(() => {
    Promise.all([
      api.getHealth().catch(() => null),
      api.getTrackingStats().catch(() => null),
      api.request('/analytics/source').catch(() => null),
      api.request('/analytics/skill?limit=20').catch(() => null),
      api.request('/analytics/industry').catch(() => null),
      api.request('/analytics/salary').catch(() => null),
      api.request('/analytics/education').catch(() => null),
      api.request('/stats').catch(() => null),
    ]).then(([h, trk, src, skl, ind, sal, edu, st]) => {
      setHealth(h);
      setTracking(trk);
      setStatsData(st);
      if (src && Array.isArray(src)) setSourceData(src.filter(s => s.count > 0));
      if (skl && Array.isArray(skl)) setSkillData(skl);
      if (ind && Array.isArray(ind)) setIndustryData(ind);
      if (sal && Array.isArray(sal)) setSalaryData(sal);
      if (edu && Array.isArray(edu)) setEducationData(edu);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  if (loading) {
    return <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: 400 }}>
      <Spin size="large" tip="加载中..." />
    </div>;
  }

  const totalCandidates = statsData?.total_candidates || health?.stats?.candidates || 0;
  const realCandidates = statsData?.candidates || 0;

  return (
    <div style={{ maxWidth: 1400, margin: '0 auto', padding: '0 4px' }}>
      {/* KPI Bar */}
      <Row gutter={[14, 14]}>
        <Col xs={12} sm={6} md={4}>
          <Card size="small" style={{ borderRadius: 8, height: '100%' }} bodyStyle={{ padding: '12px 16px' }}>
            <Statistic title={<Text type="secondary" style={{ fontSize: 10 }}>候选人(真实/总量)</Text>}
              value={`${realCandidates} / ${totalCandidates}`}
              prefix={<TeamOutlined style={{ color: '#1677ff', fontSize: 16 }} />}
              valueStyle={{ fontSize: 16, fontWeight: 600 }} />
          </Card>
        </Col>
        <Col xs={12} sm={6} md={4}>
          <Card size="small" style={{ borderRadius: 8, height: '100%' }} bodyStyle={{ padding: '12px 16px' }}>
            <Statistic title={<Text type="secondary" style={{ fontSize: 10 }}>活跃岗位</Text>}
              value={statsData?.active_jobs || 0}
              prefix={<BankOutlined style={{ color: '#52c41a', fontSize: 16 }} />}
              valueStyle={{ fontSize: 16, fontWeight: 600 }} />
          </Card>
        </Col>
        <Col xs={12} sm={6} md={4}>
          <Card size="small" style={{ borderRadius: 8, height: '100%' }} bodyStyle={{ padding: '12px 16px' }}>
            <Statistic title={<Text type="secondary" style={{ fontSize: 10 }}>匹配记录</Text>}
              value={statsData?.matches || 0}
              prefix={<ThunderboltOutlined style={{ color: '#fa8c16', fontSize: 16 }} />}
              valueStyle={{ fontSize: 16, fontWeight: 600 }} />
          </Card>
        </Col>
        <Col xs={12} sm={6} md={4}>
          <Card size="small" style={{ borderRadius: 8, height: '100%' }} bodyStyle={{ padding: '12px 16px' }}>
            <Statistic title={<Text type="secondary" style={{ fontSize: 10 }}>猎头反馈</Text>}
              value={statsData?.feedback || 0}
              prefix={<LikeOutlined style={{ color: '#eb2f96', fontSize: 16 }} />}
              valueStyle={{ fontSize: 16, fontWeight: 600 }} />
          </Card>
        </Col>
        <Col xs={12} sm={6} md={4}>
          <Card size="small" style={{ borderRadius: 8, height: '100%' }} bodyStyle={{ padding: '12px 16px' }}>
            <Statistic title={<Text type="secondary" style={{ fontSize: 10 }}>阅读时长/次</Text>}
              value={tracking?.dwell_avg_seconds ? `${tracking.dwell_avg_seconds.toFixed(1)}s` : '-'}
              prefix={<ClockCircleOutlined style={{ color: '#722ed1', fontSize: 16 }} />}
              valueStyle={{ fontSize: 16, fontWeight: 600 }} />
          </Card>
        </Col>
        <Col xs={12} sm={6} md={4}>
          <Card size="small" style={{ borderRadius: 8, height: '100%' }} bodyStyle={{ padding: '12px 16px' }}>
            <Statistic title={<Text type="secondary" style={{ fontSize: 10 }}>追踪事件</Text>}
              value={tracking?.total || 0}
              prefix={<RiseOutlined style={{ color: '#13c2c2', fontSize: 16 }} />}
              valueStyle={{ fontSize: 16, fontWeight: 600 }} />
          </Card>
        </Col>
      </Row>

      {/* Row 2: Industry + Source + Education */}
      <Row gutter={[14, 14]} style={{ marginTop: 14 }}>
        {/* Industry Distribution */}
        <Col xs={24} md={12}>
          <Card size="small" title={<Space><BankOutlined style={{ color: '#1677ff' }} />行业分布</Space>}
            style={{ borderRadius: 8 }}>
            {industryData.length > 0 ? (
              <Table dataSource={industryData.slice(0, 12)} pagination={false} size="small"
                rowKey="industry" showHeader={false}
                columns={[
                  { dataIndex: 'industry', width: '55%',
                    render: v => <Text style={{ fontSize: 12 }}>{v}</Text> },
                  { dataIndex: 'count', width: '20%',
                    render: v => <Text strong style={{ fontSize: 12 }}>{v}</Text> },
                  { width: '25%',
                    render: (_, r) => {
                      const maxC = Math.max(...industryData.slice(0, 12).map(x => x.count), 1);
                      return <Progress percent={Math.round(r.count / maxC * 100)} size="small" showInfo={false}
                        strokeColor={COLORS[industryData.indexOf(r) % COLORS.length]} />;
                    }
                  },
                ]} />
            ) : <Empty description="暂无行业数据" />}
          </Card>
        </Col>

        {/* Source + Education combined */}
        <Col xs={24} md={12}>
          <Space direction="vertical" size={14} style={{ width: '100%' }}>
            <Card size="small" title={<Space><GlobalOutlined style={{ color: '#52c41a' }} />渠道来源</Space>}
              style={{ borderRadius: 8 }}>
              {sourceData.length > 0 ? (
                <Row gutter={[8, 8]}>
                  {sourceData.map((s, i) => (
                    <Col span={12} key={s.source}>
                      <Card size="small" style={{ borderRadius: 6, textAlign: 'center' }} bodyStyle={{ padding: '8px 12px' }}>
                        <Text style={{ fontSize: 10, display: 'block', color: '#888' }}>{s.source}</Text>
                        <Text strong style={{ fontSize: 18, color: COLORS[i % COLORS.length] }}>{s.count}</Text>
                      </Card>
                    </Col>
                  ))}
                </Row>
              ) : <Empty description="暂无来源数据" />}
            </Card>

            <Card size="small" title={<Space><ReadOutlined style={{ color: '#722ed1' }} />学历分布</Space>}
              style={{ borderRadius: 8 }}>
              {educationData.length > 0 ? (
                <Row gutter={[8, 8]}>
                  {educationData.map((e, i) => (
                    <Col span={8} key={e.level}>
                      <div style={{ textAlign: 'center', padding: '6px 0' }}>
                        <Text style={{ fontSize: 11, display: 'block', color: '#888' }}>{e.level}</Text>
                        <Text strong style={{ fontSize: 20, color: COLORS[i % COLORS.length] }}>{e.count}</Text>
                      </div>
                    </Col>
                  ))}
                </Row>
              ) : <Empty description="暂无学历数据" />}
            </Card>
          </Space>
        </Col>
      </Row>

      {/* Row 3: Skills + Salary */}
      <Row gutter={[14, 14]} style={{ marginTop: 14 }}>
        <Col xs={24} md={12}>
          <Card size="small" title={<Space><ToolOutlined style={{ color: '#fa8c16' }} />热门技能 TOP15</Space>}
            style={{ borderRadius: 8 }}>
            {skillData.length > 0 ? (
              <Table dataSource={skillData.slice(0, 15)} pagination={false} size="small"
                rowKey="skill" showHeader={false}
                columns={[
                  { dataIndex: 'skill', width: '55%',
                    render: v => <Text style={{ fontSize: 12 }}>{v}</Text> },
                  { dataIndex: 'count', width: '20%',
                    render: v => <Text strong style={{ fontSize: 12 }}>{v}</Text> },
                  { width: '25%',
                    render: (_, r) => {
                      const maxC = Math.max(...skillData.slice(0, 15).map(x => x.count), 1);
                      return <Progress percent={Math.round(r.count / maxC * 100)} size="small"
                        showInfo={false} strokeColor="#fa8c16" />;
                    }
                  },
                ]} />
            ) : <Empty description="暂无技能数据" />}
          </Card>
        </Col>

        <Col xs={24} md={12}>
          <Card size="small" title={<Space><DollarOutlined style={{ color: '#52c41a' }} />薪资期望分布</Space>}
            style={{ borderRadius: 8 }}>
            {salaryData.length > 0 ? (
              <Table dataSource={salaryData} pagination={false} size="small"
                rowKey="range" showHeader={false}
                columns={[
                  { dataIndex: 'range', width: '40%',
                    render: v => <Text style={{ fontSize: 12 }}>{v}</Text> },
                  { dataIndex: 'count', width: '25%',
                    render: v => <Text strong style={{ fontSize: 14 }}>{v}</Text> },
                  { width: '35%',
                    render: (_, r) => {
                      const maxC = Math.max(...salaryData.map(x => x.count), 1);
                      return <Progress percent={Math.round(r.count / maxC * 100)} size="small"
                        showInfo={false} strokeColor="#52c41a" />;
                    }
                  },
                ]} />
            ) : <Empty description="暂无薪资数据" />}
          </Card>
        </Col>
      </Row>

      {/* Divider with note */}
      <div style={{ marginTop: 14, textAlign: 'center' }}>
        <Text type="secondary" style={{ fontSize: 11 }}>
          数据来源: TalentMatch 后端 Analytics API · 仅展示真实候选人数据（排除训练样本）
        </Text>
      </div>
    </div>
  );
}
