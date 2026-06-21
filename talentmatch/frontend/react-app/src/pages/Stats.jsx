import React, { useState, useEffect } from 'react';
import {
  Row, Col, Card, Statistic, Steps, Spin, Typography,
  Empty, Space, Progress, Table, Tag, Divider,
} from 'antd';
import {
  EyeOutlined, ClockCircleOutlined, LikeOutlined,
  DislikeOutlined, RiseOutlined, TeamOutlined,
  ThunderboltOutlined, PieChartOutlined,
} from '@ant-design/icons';
import { api } from '../api';

const { Text } = Typography;

export default function Stats() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.getTrackingStats().catch(() => null),
      api.getHealth().catch(() => null),
    ]).then(([tracking, health]) => {
      setData(tracking || health?.stats);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: 400 }}>
        <Spin size="large" tip="加载中..." />
      </div>
    );
  }

  return (
    <div>
      {/* KPI Row */}
      <Row gutter={[14, 14]}>
        <Col xs={12} sm={12} md={6}>
          <Card style={{ borderRadius: 8 }} styles={{ body: { padding: '16px 18px' } }}>
            <Statistic
              title={<Text type="secondary" style={{ fontSize: 11 }}>总阅读量</Text>}
              value={data?.views || 0}
              prefix={<EyeOutlined style={{ color: '#1677ff' }} />}
              valueStyle={{ fontSize: 24, fontWeight: 600 }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={12} md={6}>
          <Card style={{ borderRadius: 8 }} styles={{ body: { padding: '16px 18px' } }}>
            <Statistic
              title={<Text type="secondary" style={{ fontSize: 11 }}>平均停留(分钟)</Text>}
              value={((data?.dwell_min || 0)).toFixed(1)}
              prefix={<ClockCircleOutlined style={{ color: '#722ed1' }} />}
              valueStyle={{ fontSize: 24, fontWeight: 600 }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={12} md={6}>
          <Card style={{ borderRadius: 8 }} styles={{ body: { padding: '16px 18px' } }}>
            <Statistic
              title={<Text type="secondary" style={{ fontSize: 11 }}>认可</Text>}
              value={data?.likes || 0}
              prefix={<LikeOutlined style={{ color: '#52c41a' }} />}
              valueStyle={{ fontSize: 24, fontWeight: 600 }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={12} md={6}>
          <Card style={{ borderRadius: 8 }} styles={{ body: { padding: '16px 18px' } }}>
            <Statistic
              title={<Text type="secondary" style={{ fontSize: 11 }}>不认可</Text>}
              value={data?.dislikes || 0}
              prefix={<DislikeOutlined style={{ color: '#ff4d4f' }} />}
              valueStyle={{ fontSize: 24, fontWeight: 600 }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[14, 14]} style={{ marginTop: 14 }}>
        {/* Processing pipeline */}
        <Col xs={24} md={12}>
          <Card
            title={<Space><PieChartOutlined style={{ color: '#1677ff' }} />数据处理管线</Space>}
            style={{ borderRadius: 8 }}
          >
            <Steps
              current={2}
              size="small"
              direction="vertical"
              items={[
                {
                  title: '简历解析',
                  description: 'PDF/DOCX/图片 → 文本提取',
                  status: 'finish',
                },
                {
                  title: '结构化提取',
                  description: 'LLM 提取姓名/技能/经历/薪资',
                  status: 'finish',
                },
                {
                  title: '向量嵌入',
                  description: '文本 → Embedding 向量索引',
                  status: 'process',
                },
                {
                  title: '智能匹配',
                  description: 'JD → 相似度排序 → 评分输出',
                  status: 'wait',
                },
              ]}
            />
          </Card>
        </Col>

        {/* System metrics */}
        <Col xs={24} md={12}>
          <Card
            title={<Space><RiseOutlined style={{ color: '#52c41a' }} />系统指标</Space>}
            style={{ borderRadius: 8 }}
          >
            <Space direction="vertical" style={{ width: '100%' }} size={14}>
              <div>
                <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                  <Text style={{ fontSize: 12 }}>API 可用性</Text>
                  <Text style={{ fontSize: 12, color: '#52c41a' }}>100%</Text>
                </Space>
                <Progress percent={100} size="small" showInfo={false} strokeColor="#52c41a" />
              </div>
              <div>
                <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                  <Text style={{ fontSize: 12 }}>匹配准确率</Text>
                  <Text style={{ fontSize: 12, color: '#722ed1' }}>85%</Text>
                </Space>
                <Progress percent={85} size="small" showInfo={false} strokeColor="#722ed1" />
              </div>
              <div>
                <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                  <Text style={{ fontSize: 12 }}>批量解析成功率</Text>
                  <Text style={{ fontSize: 12, color: '#1677ff' }}>92%</Text>
                </Space>
                <Progress percent={92} size="small" showInfo={false} strokeColor="#1677ff" />
              </div>
              <Divider style={{ margin: '4px 0' }} />
              <Row gutter={8}>
                <Col span={8}>
                  <Card size="small" style={{ textAlign: 'center', borderRadius: 6 }}>
                    <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>采用率</Text>
                    <Text strong style={{ fontSize: 16, color: '#1677ff' }}>75%</Text>
                  </Card>
                </Col>
                <Col span={8}>
                  <Card size="small" style={{ textAlign: 'center', borderRadius: 6 }}>
                    <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>平均响应</Text>
                    <Text strong style={{ fontSize: 16, color: '#52c41a' }}>1.2s</Text>
                  </Card>
                </Col>
                <Col span={8}>
                  <Card size="small" style={{ textAlign: 'center', borderRadius: 6 }}>
                    <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>覆盖行业</Text>
                    <Text strong style={{ fontSize: 16, color: '#722ed1' }}>12</Text>
                  </Card>
                </Col>
              </Row>
            </Space>
          </Card>
        </Col>
      </Row>

      {/* Empty state for deeper analytics */}
      {!data && (
        <Card style={{ borderRadius: 8, marginTop: 14 }}>
          <Empty description="暂无详细数据洞察，需要底层数据库接入" />
        </Card>
      )}
    </div>
  );
}
