import React, { useState } from 'react';
import { Layout as AntLayout, Menu, Typography, Avatar, Dropdown, Badge, Space, Flex, Tooltip } from 'antd';
import {
  DashboardOutlined, TeamOutlined, SolutionOutlined,
  ThunderboltOutlined, SearchOutlined, InboxOutlined,
  BarChartOutlined, BellOutlined, UserOutlined,
  MenuFoldOutlined, MenuUnfoldOutlined,
  SettingOutlined, LogoutOutlined,
} from '@ant-design/icons';

const { Sider, Content, Header } = AntLayout;
const { Text } = Typography;

const menuItems = [
  { key: 'dashboard', icon: <DashboardOutlined />, label: '仪表盘' },
  { key: 'candidates', icon: <TeamOutlined />, label: '人才库' },
  { key: 'jobs', icon: <SolutionOutlined />, label: '职位库' },
  { key: 'match', icon: <ThunderboltOutlined />, label: '智能匹配' },
  { key: 'search', icon: <SearchOutlined />, label: '全局搜索' },
  { key: 'batch', icon: <InboxOutlined />, label: '批量导入' },
  { key: 'stats', icon: <BarChartOutlined />, label: '数据洞察' },
];

const userMenu = {
  items: [
    { key: 'profile', icon: <UserOutlined />, label: '个人设置' },
    { type: 'divider' },
    { key: 'logout', icon: <LogoutOutlined />, label: '退出登录' },
  ],
};

export default function Layout({ children, currentPage, onNavigate }) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <AntLayout style={{ minHeight: '100vh' }}>
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        theme="light"
        width={220}
        style={{
          borderRight: '1px solid #f0f0f0',
          boxShadow: '2px 0 8px rgba(0,0,0,0.04)',
          position: 'sticky',
          top: 0,
          height: '100vh',
          zIndex: 100,
          overflow: 'auto',
        }}
      >
        {/* Logo area */}
        <Flex
          align="center"
          justify="center"
          gap={8}
          style={{
            height: 60,
            borderBottom: '1px solid #f0f0f0',
            cursor: 'pointer',
            padding: '0 16px',
          }}
          onClick={() => onNavigate('dashboard')}
        >
          <div style={{
            width: 32,
            height: 32,
            borderRadius: 8,
            background: 'linear-gradient(135deg, #1677ff 0%, #4096ff 100%)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#fff',
            fontWeight: 700,
            fontSize: 16,
            flexShrink: 0,
          }}>
            T
          </div>
          {!collapsed && (
            <Flex vertical style={{ lineHeight: 1.1, minWidth: 0 }}>
              <Text strong style={{ fontSize: 15, color: '#1a1a1a' }}>TalentMatch</Text>
              <Text type="secondary" style={{ fontSize: 10, lineHeight: 1.2 }}>猎头人岗匹配系统</Text>
            </Flex>
          )}
        </Flex>

        {/* Navigation */}
        <Menu
          mode="inline"
          selectedKeys={[currentPage]}
          items={menuItems}
          onClick={({ key }) => onNavigate(key)}
          style={{ border: 'none', marginTop: 8, fontSize: 13 }}
        />

        {/* Bottom branding */}
        {!collapsed && (
          <div style={{
            position: 'absolute',
            bottom: 16,
            left: 0,
            right: 0,
            textAlign: 'center',
          }}>
            <Text type="secondary" style={{ fontSize: 10, display: 'block' }}>
              上海决胜人力资源
            </Text>
            <Text type="secondary" style={{ fontSize: 9 }}>
              v7.0
            </Text>
          </div>
        )}
      </Sider>

      <AntLayout>
        {/* Top bar */}
        <Header style={{
          background: '#fff',
          borderBottom: '1px solid #f0f0f0',
          padding: '0 20px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          height: 56,
          position: 'sticky',
          top: 0,
          zIndex: 99,
        }}>
          <Flex align="center" gap={12}>
            <Tooltip title={collapsed ? '展开菜单' : '收起菜单'}>
              <span
                onClick={() => setCollapsed(!collapsed)}
                style={{
                  fontSize: 16,
                  color: '#8c8c8c',
                  cursor: 'pointer',
                  padding: 4,
                  borderRadius: 4,
                  transition: 'all 0.2s',
                }}
                onMouseEnter={e => e.currentTarget.style.background = '#f0f0f0'}
                onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
              >
                {collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
              </span>
            </Tooltip>
            <Text strong style={{ fontSize: 15, color: '#262626' }}>
              {menuItems.find(m => m.key === currentPage)?.label || 'TalentMatch'}
            </Text>
          </Flex>

          <Space size={20}>
            <Badge count={3} size="small" offset={[-2, 2]}>
              <BellOutlined style={{
                fontSize: 18,
                color: '#595959',
                cursor: 'pointer',
                padding: 4,
                borderRadius: 4,
              }} />
            </Badge>
            <Dropdown menu={userMenu} placement="bottomRight">
              <Flex
                align="center"
                gap={8}
                style={{
                  cursor: 'pointer',
                  padding: '4px 8px',
                  borderRadius: 6,
                  transition: 'background 0.2s',
                }}
                onMouseEnter={e => e.currentTarget.style.background = '#f5f5f5'}
                onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
              >
                <Avatar
                  size={30}
                  style={{ background: 'linear-gradient(135deg, #1677ff, #4096ff)', fontWeight: 600 }}
                >
                  M
                </Avatar>
                <div style={{ lineHeight: 1.1 }}>
                  <Text style={{ fontSize: 12, fontWeight: 500, display: 'block' }}>Mia</Text>
                  <Text type="secondary" style={{ fontSize: 10 }}>猎头顾问</Text>
                </div>
              </Flex>
            </Dropdown>
          </Space>
        </Header>

        {/* Page content */}
        <Content style={{
          padding: 20,
          background: '#f5f5f5',
          overflow: 'auto',
          height: 'calc(100vh - 56px)',
        }}>
          {children}
        </Content>
      </AntLayout>
    </AntLayout>
  );
}
