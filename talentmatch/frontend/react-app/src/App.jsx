import React, { useState, useEffect, Suspense } from 'react';
import { message, ConfigProvider, Spin } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import Layout from './components/Layout';
import Login, { getAuthToken, getAuthUser, saveAuth, clearAuth } from './pages/Login';
import { api } from './api';

// Code-split page components to reduce initial bundle size
const Dashboard = React.lazy(() => import('./pages/Dashboard'));
const Candidates = React.lazy(() => import('./pages/Candidates'));
const Jobs = React.lazy(() => import('./pages/Jobs'));
const Match = React.lazy(() => import('./pages/Match'));
const MyCandidates = React.lazy(() => import('./pages/MyCandidates'));
const Batch = React.lazy(() => import('./pages/Batch'));
const Stats = React.lazy(() => import('./pages/Stats'));

const pages = {
  dashboard: Dashboard,
  candidates: Candidates,
  jobs: Jobs,
  match: Match,
  myCandidates: MyCandidates,
  batch: Batch,
  stats: Stats,
};

function PageFallback() {
  return (
    <div style={{ textAlign: 'center', padding: 60 }}>
      <Spin />
    </div>
  );
}

export default function App() {
  const [page, setPage] = useState('dashboard');
  const [pageParams, setPageParams] = useState({});
  const [authenticated, setAuthenticated] = useState(false);
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // 检查是否有保存的登录状态
    const token = getAuthToken();
    const savedUser = getAuthUser();
    if (token && savedUser?.username) {
      api.setAuthToken(token);
      setAuthenticated(true);
      setUser(savedUser);
      message.success(`欢迎回来，${savedUser.display_name || savedUser.username}`);
    }
    setLoading(false);
  }, []);

  const handleLoginSuccess = (userData) => {
    api.setAuthToken(userData.token);
    setAuthenticated(true);
    setUser(userData);
  };

  const handleLogout = () => {
    clearAuth();
    setAuthenticated(false);
    setUser(null);
    message.info('已退出登录');
  };

  const handleNavigate = (key, params = {}) => {
    setPage(key);
    setPageParams(params);
  };

  if (loading) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100vh', background: '#f5f5f5' }}>
        <div style={{ textAlign: 'center' }}>
          <div style={{ width: 40, height: 40, border: '3px solid #1677ff', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 0.8s linear infinite', margin: '0 auto 16px' }} />
          <div style={{ color: '#8c8c8c', fontSize: 13 }}>加载中...</div>
          <style>{'@keyframes spin { to { transform: rotate(360deg) } }'}</style>
        </div>
      </div>
    );
  }

  if (!authenticated) {
    return (
      <ConfigProvider locale={zhCN}>
        <Login onLoginSuccess={handleLoginSuccess} />
      </ConfigProvider>
    );
  }

  const PageComponent = pages[page];

  return (
    <ConfigProvider locale={zhCN}>
      <Layout currentPage={page} onNavigate={handleNavigate} user={user} onLogout={handleLogout}>
        <Suspense fallback={<PageFallback />}>
          {PageComponent ? (
            <PageComponent params={pageParams} navigate={handleNavigate} user={user} />
          ) : (
            <div style={{ textAlign: 'center', padding: 60, color: '#999' }}>页面开发中</div>
          )}
        </Suspense>
      </Layout>
    </ConfigProvider>
  );
}
