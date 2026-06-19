import React, { useState, useEffect } from 'react';
import { message, ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import Layout from './components/Layout';
import Login, { getAuthToken, getAuthUser, saveAuth, clearAuth } from './pages/Login';
import Dashboard from './pages/Dashboard';
import Candidates from './pages/Candidates';
import Jobs from './pages/Jobs';
import Match from './pages/Match';
import Messages from './pages/Messages';
import Batch from './pages/Batch';
import Stats from './pages/Stats';
import CandidateDetail from './pages/CandidateDetail';
import { api } from './api';
import { initTracking } from './hooks/useTracking';

const pages = {
  dashboard: Dashboard,
  candidates: Candidates,
  jobs: Jobs,
  match: Match,
  messages: Messages,
  batch: Batch,
  stats: Stats,
  candidateDetail: CandidateDetail,
};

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
    // 初始化隐式反馈追踪
    initTracking();
    setLoading(false);
    return () => {};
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
        {PageComponent ? (
          <PageComponent params={pageParams} navigate={handleNavigate} user={user} />
        ) : (
          <div style={{ textAlign: 'center', padding: 60, color: '#999' }}>页面开发中</div>
        )}
      </Layout>
    </ConfigProvider>
  );
}
