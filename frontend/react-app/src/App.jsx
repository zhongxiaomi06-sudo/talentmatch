import React, { useState } from 'react';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Candidates from './pages/Candidates';
import Jobs from './pages/Jobs';
import Match from './pages/Match';
import Search from './pages/Search';
import Batch from './pages/Batch';
import Stats from './pages/Stats';

const pages = {
  dashboard: Dashboard,
  candidates: Candidates,
  jobs: Jobs,
  match: Match,
  search: Search,
  batch: Batch,
  stats: Stats,
};

export default function App() {
  const [page, setPage] = useState('dashboard');
  const [pageParams, setPageParams] = useState({});
  const PageComponent = pages[page];

  const handleNavigate = (key, params = {}) => {
    setPage(key);
    setPageParams(params);
  };

  return (
    <Layout currentPage={page} onNavigate={handleNavigate}>
      {PageComponent ? (
        <PageComponent params={pageParams} navigate={handleNavigate} />
      ) : (
        <div style={{ textAlign: 'center', padding: 60, color: '#999' }}>🚧 页面开发中</div>
      )}
    </Layout>
  );
}
