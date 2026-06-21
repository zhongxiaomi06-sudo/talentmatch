// TalentMatch API · 统一请求封装
const API_BASE = '/api';

function parseError(res, errBody) {
  let msg = `请求失败 (${res.status})`;
  try {
    const j = JSON.parse(errBody);
    if (j.detail) {
      msg = Array.isArray(j.detail) 
        ? j.detail.map(d => typeof d === 'string' ? d : (d.msg || '')).join('; ')
        : j.detail;
    }
  } catch {}
  return { status: res.status, message: msg };
}

async function request(path, options = {}) {
  const url = API_BASE + path;
  const config = {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  };
  try {
    const res = await fetch(url, config);
    if (!res.ok) {
      const errBody = await res.text().catch(() => '');
      const err = parseError(res, errBody);
      throw err;
    }
    const text = await res.text();
    return text ? JSON.parse(text) : null;
  } catch (e) {
    if (e.name === 'AbortError') throw e;
    if (!e.status) {
      throw { status: 0, message: '网络连接失败，请检查服务是否运行' };
    }
    throw e;
  }
}

async function getHealth() {
  const res = await fetch('/health');
  if (!res.ok) throw { status: res.status, message: '系统服务连接失败' };
  return res.json();
}

// ── 认证 ──
let _authToken = localStorage.getItem('talentmatch_auth_token') || '';

function setAuthToken(token) {
  _authToken = token;
  localStorage.setItem('talentmatch_auth_token', token);
}

function getAuthToken() {
  return _authToken || localStorage.getItem('talentmatch_auth_token') || '';
}

async function authRequest(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...options.headers };
  const token = getAuthToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;
  return request(path, { ...options, headers });
}

export const api = {
  getHealth,
  setAuthToken,
  getAuthToken: () => getAuthToken(),

  // ── 认证 ──
  login: (username, password) =>
    request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),
  register: (username, password, display_name = '', role = '猎头顾问') =>
    request('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, password, display_name, role }),
    }),
  getProfile: () => request('/auth/me'),

  // ── 候选人 ──
  getCandidates: (query) =>
    request(query ? `/candidates/search/${encodeURIComponent(query)}` : '/candidates'),
  getCandidatesPaginated: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.page) qs.set('page', params.page);
    if (params.page_size) qs.set('page_size', params.page_size);
    if (params.q) qs.set('q', params.q);
    if (params.role_type) qs.set('role_type', params.role_type);
    if (params.sort_by) qs.set('sort_by', params.sort_by);
    return request(`/candidates?${qs.toString()}`);
  },
  getCandidateStats: () => request('/candidates/stats'),
  getCandidate: (id) => request(`/candidates/${id}`),
  deleteCandidate: (id) => request(`/candidates/${id}`, { method: 'DELETE' }),
  updateCandidate: (id, data) => request(`/candidates/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  updateCandidateTags: (id, tags) => request(`/candidates/${id}`, { method: 'PUT', body: JSON.stringify({ tags }) }),

  // ── 职位 ──
  getJobs: (status) => request(`/jobs?status=${status || 'active'}`),
  createJob: (data) => request('/jobs', { method: 'POST', body: JSON.stringify(data) }),
  getJob: (id) => request(`/jobs/${id}`),
  getJobMatches: (id) => request(`/jobs/${id}/matches`),

  // ── 匹配 ──
  fastMatch: (jdText, limit = 20) =>
    request('/fast-match', {
      method: 'POST',
      body: JSON.stringify({ jd_text: jdText, limit }),
    }),
  compareCandidates: (candidateIds, jdText) =>
    request('/compare', {
      method: 'POST',
      body: JSON.stringify({ candidate_ids: candidateIds, jd_text: jdText }),
    }),
  explainMatch: (candidateId, jdText) =>
    request(`/explain/${candidateId}?jd_text=${encodeURIComponent(jdText)}`),
  getMatchHistory: (limit = 20) =>
    request(`/history?limit=${limit}`),
  getMatchRules: () => request('/match-rules'),

  // ── 统计 ──
  getStats: () => request('/stats'),
  getCandidateStats: () => request("/candidates/stats"),
  getJobStats: () => request("/jobs/stats"),
  getTrackingStats: () => request('/tracking/stats'),

  // ── 批量上传 ──
  uploadFile: async (file) => {
    const fd = new FormData();
    fd.append('file', file);
    try {
      const res = await fetch(API_BASE + '/parse', { method: 'POST', body: fd });
      if (!res.ok) {
        const errBody = await res.text().catch(() => '');
        const err = parseError(res, errBody);
        throw err;
      }
      return res.json();
    } catch (e) {
      if (e.name === 'AbortError') throw e;
      if (!e.status) throw { status: 0, message: '上传请求异常，请检查网络' };
      throw e;
    }
  },
};
