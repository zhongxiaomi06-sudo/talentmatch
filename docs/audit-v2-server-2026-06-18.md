# 服务器深度审计 v2 — CORRECTED
> 审计时间: 2026-06-18 | 正确服务器: 47.110.93.137 (yorkteam.cn)
> 上一轮审计了错误的服务器，这轮全部修正

---

## 服务器架构

```
服务器: 47.110.93.137 (yorkteam.cn)
系统: Ubuntu, nginx/1.28.3, Let's Encrypt SSL

运行中的服务:
├── recruit-bot.service          (8878) — TalentMatch API v6
│   ├── /opt/recruit-bot-v5/main.py  ← workspace 模块化版本 ✅
│   └── /opt/recruit-bot-v5/venv/    ← 独立虚拟环境
├── recruit-bot-frontend.service (8502) — Streamlit 前端
│   └── 需要 plotly 库修复
└── nginx → https://yorkteam.cn
    ├── /api/ → proxy 127.0.0.1:8878
    ├── /webhook/ → proxy 127.0.0.1:8878
    └── / → /opt/recruit-bot-v5/frontend/react-dist/ (React SPA)
```

---

## 当前状态

### 数据库

| 指标 | 值 |
|------|----|
| 候选人 | **3006** ✅ 远多于上次的 71 |
| 活跃岗位 | **19542** ✅ 远超预期 |
| 匹配记录 | 185 |
| 反馈数据 | 2 |
| 数据库大小 | 43.8MB |

### TTC 标准字段覆盖

| 字段 | 状态 |
|------|------|
| source | ✅ 已存在 |
| location | ❌ 缺失 |
| company_tier | ❌ 缺失 |
| tags | ❌ 缺失 |
| last_contacted_at | ❌ 缺失 |
| contact_notes | ❌ 缺失 |
| salary_expectation_low | ❌ 缺失 |
| salary_expectation_high | ❌ 缺失 |

### 前端

nginx 已配置为从 `/opt/recruit-bot-v5/frontend/react-dist/` 提供 React SPA，**HTTPS 访问 https://yorkteam.cn 应可看到前端**。前端是 React SPA 不是 Streamlit。Streamlit 是独立的前端服务在 8502 端口，需要 `plotly` 库（已报错）。

### WebSocket

只有 **1 个 ws_client 进程**，不是上次说的 4 个。但同样需要确认连接是否正常。

---

## 修正后的评分

| 维度 | 评分 | 与第一次审计对比 |
|------|------|-----------------|
| 服务器代码质量 | 65/100 | 用的是 workspace 模块化版本，不是 1757 行单体 |
| 数据量 | 80/100 | 3006 候选人 + 19542 岗位，远超预期 |
| TTC 字段覆盖 | 30/100 | source 已存在，其余 7 个缺失 |
| 前端部署 | 70/100 | nginx 配置了 React SPA + HTTPS |
| 交互方式 | 50/100 | Bot 可用 + Streamlit 待修 |
| 垂类分析 | 40/100 | 数据量大但缺少行业/来源分析 |

**对我上一轮在错误的服务器上审计到所有问题，说声抱歉。**

现在基于真实情况，缺失字段（7个TTC字段）、ws_client 状态检查、Streamlit plotly 修复、垂类分析仪表盘，这些才是真正要改的东西。
