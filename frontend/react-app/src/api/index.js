// TalentMatch API · 统一请求封装
const API_BASE = '/api';

function parseError(res, errBody) {
  // 返回结构化错误信息，供页面组件展示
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
    // 把网络错误也包装成统一格式
    if (!e.status) {
      throw { status: 0, message: '网络连接失败，请检查服务是否运行' };
    }
    throw e;
  }
}

// /health is mounted at root, not under /api/
async function getHealth() {
  const res = await fetch('/health');
  if (!res.ok) throw { status: res.status, message: '系统服务连接失败' };
  return res.json();
}

export const api = {
  getHealth,

  // 候选人
  getCandidates: (query) =>
    request(query ? `/candidates/search/${encodeURIComponent(query)}` : '/candidates'),
  getCandidate: (id) => request(`/candidates/${id}`),
  deleteCandidate: (id) => request(`/candidates/${id}`, { method: 'DELETE' }),

  // 职位
  getJobs: (status) => request(`/jobs?status=${status || 'active'}`),
  createJob: (data) => request('/jobs', { method: 'POST', body: JSON.stringify(data) }),
  getJob: (id) => request(`/jobs/${id}`),
  getJobMatches: (id) => request(`/jobs/${id}/matches`),

  // 匹配 — 发 JSON body（后端 Pydantic model）
  fastMatch: (jdText, limit = 20) =>
    request('/fast-match', {
      method: 'POST',
      body: JSON.stringify({ jd_text: jdText, limit }),
    }),

  // 统计
  getStats: () => request('/stats'),
  getTrackingStats: () => request('/tracking/stats'),

  // 批量上传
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
