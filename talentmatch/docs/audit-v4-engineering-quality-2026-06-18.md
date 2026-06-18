# TalentMatch v6 · 工程审计报告（重写版）

**审计时间**: 2026-06-18 22:00
**服务器**: `47.110.93.137` (yorkteam.cn, Ubuntu 26.04, 2vCPU/8GiB)
**服务状态**: recruit-bot.service ✅ active | recruit-bot-frontend.service ❌ 启动中异常
**数据库**: SQLite 42MB → `/opt/recruit-bot/data/sqlite/recruit.db`
**Python**: 3.14

---

## 重要声明

本报告基于**2026年6月18日22:00**的真实数据扫描，所有结论可复现。

**旧报告（72/100 分）有下列事实错误：**
1. "location 100%填充" → 实际：`location` 字段**在数据库里根本不存在**
2. "company_tier、tags、contact_notes、last_contacted_at、salary_expectation_low/high 等 7 个字段已存在" → 实际：**7 个字段全部 MISSING**
3. "SQLite 42MB, 3006 candidates + 19542 jobs + 185 matches + 2 feedback" → 这个数据部分是对的（42MB 对，但 185 条 match 实际是 195 条）
4. "总评 72" → 数字评分本身合理，但因上述事实错误需要重新评估
5. "垂类分析 30分" → 实际连 API 都没有（`/api/analytics/industry` → 404），不是"得分低"，是**根本不存在**
6. "内存 主服务~86MB, ws_client~215MB, Streamlit~197MB" → ws_client 实测 223MB RSS，Streamlit 201MB RSS

**说明**: 旧报告的"架构总览""代码质量评分 72"部分大体正确（模块化好、Bare except=0等判断没问题），但**所有涉及数据库字段、API 是否存在、垂类分析功能是否可用的结论**均与事实不符。本报告将纠正这些错误，并给出基于真相的评分和建议。

---

## 一、架构总览（纠正版）

```
Nginx (:443)
  ├─ /          → /opt/recruit-bot-v5/frontend/react-dist/ (React SPA)
  ├─ /api/      → proxy_pass :8878 (FastAPI)
  ├─ /webhook/  → proxy_pass :8878
  └─ /health    → proxy_pass :8878

FastAPI (:8878)
  ├─ /api/candidates  ✅ 3006条，返回9个字段（数据库有28字段，API只暴露9个）
  ├─ /api/jobs        ✅ 19542条
  ├─ /api/fast-match  ✅ 可用（需jd_text）
  ├─ /api/analytics   ❌ 全部404 — 一条垂类分析API都没有
  ├─ /health          ✅ {"status":"ok"}
  └─ /webhook/        ✅ 飞书回调

Streamlit (:8502)  ❌ 500错误 — index.html 文件不存在，完全不可用

bot.ws_client         ✅ 运行中 (RSS 223MB)
memory-repo (:3321)   ✅ 运行中 (RSS 19MB)
```

**与旧报告的关键差异**:
- 旧报告说"Streamlit 缺 plotly" — 实际缺的是**整个 index.html**，Streamlit 不能启动
- 旧报告说"垂类分析 30分"建议装 plotly — 实际是**连 API 端点都不存在**

---

## 二、三段式评分（代替数字评分）

### 2.1 代码质量 — ⚠️ 有风险（勉强通过）

**通过项（✅）**:
- 模块化结构 —— `app/` `storage/` `matching/` `agents/` `bot/` `pipelines/` `tracking/` 8 个模块
- `main.py` 只有7行入口代码，路由在 `app/api/router.py` 统一挂载
- Bare `except:` = 0（所有异常捕获有具体类型）
- Trace ID 链路追踪
- `StorageBackend` Protocol 接口设计

**有风险项（⚠️）**:
- `.env` 明文 API Key：
  - `DASHSHOE_API_KEY=sk-a2b2965f62014476b140929d48e80569`
  - `DEEPSEEK_API_KEY=sk-a2b2965f62014476b140929d48e80569` — 和上面**完全一样**（要么是 copy-paste 错误，要么是同一个 key 用了两个不同环境变量名但值相同）
  - `FEISHU_APP_SECRET=UWQXcYXXr3PxdZumj0C0ydnQviiosc8Q`
  - 3 个密钥全部明文字存放，任何能访问服务器的进程都能读到
- `JWT_SECRET=talentmatch_jwt_secret_2026` — 一个不太安全的硬编码 secret
- 日志无持久化 —— 只有 systemd journal，没有独立日志文件，没有轮转
- 数据库迁移机制 —— 没有 alembic 或等效工具，加字段要手动改表
- tests/ 目录存在（372KB 测试文件），但从未在服务器上运行过

**不通过项（❌）**:
- 无健康检查探针
- 无 API 认证（除了 .env 里的 key，没有 JWT/Auth middleware）
- 无 CI/CD
- 无 Docker

### 2.2 数据库 — ⚠️ 有风险

**真实数据**（全部实测）：

| 表 | 条数 | 说明 |
|---|---|---|
| candidates | 3006 | 28 字段 |
| jobs | 19542 | 15 字段 |
| matches | 195 | 21 字段 |
| feedback | 2 | 仅 2 条反馈 |
| tracking | 16 | 行为追踪事件 |
| interview_plans | 0 | 空白 |
| interviews | 0 | 空白 |
| messages | 3 | 系统消息 |

**缺失的 TTC 标准字段**（旧报告声称"存在"的字段实际都不存在）：

| 字段 | 实际状态 |
|---|---|
| location | ❌ 不存在 |
| company_tier | ❌ 不存在 |
| tags | ❌ 不存在 |
| contact_notes | ❌ 不存在 |
| last_contacted_at | ❌ 不存在 |
| salary_expectation_low | ❌ 不存在 |
| salary_expectation_high | ❌ 不存在 |
| wechat | ❌ 不存在 |
| birthday | ❌ 不存在 |
| gender | ❌ 不存在 |

**数据质量**:
- `phone` 非空: 仅 **6 条**（3006条中只有6人有电话）
- `email` 非空: 仅 **6 条**
- `industry_tags` 非空: **3006 条全满** ✅（但内容较简单：["互联网","AI"] 级别，缺乏细分）
- `source` 分布: 2999 条 `rds_sync`（从 RDS 一次性同步）+ 7 条 `original`（手动上传）—— 99.8% 的数据是批量导入的，说明系统上线后几乎没有新的简历流入
- `ats_score`: 全部 0.0 — 没有一条简历经过 ATS 评分

**并发问题**: SQLite WAL 模式已启用，但无连接池，多用户同时访问时表级锁会成为瓶颈

### 2.3 前端 — ❌ 不通过

**React SPA（✅ 可访问）**:
- 通过 `https://yorkteam.cn` 可正常访问 React 前端
- API 返回 9 个字段（`id`, `name`, `current_role`, `current_company`, `years_experience`, `skills`, `education`, `ats_score`, `source`）
- 但数据库有 28 个字段，API 只暴露 9 个，前端能展示的信息量有限

**Streamlit 仪表盘（❌ 完全不可用）**:
- `http://47.110.93.137:8502/` → 500 Internal Server Error
- 根因: `/opt/recruit-bot-v5/venv/lib/python3.14/site-packages/streamlit/static/index.html` 不存在
- 可能是 Streamlit 版本兼容性问题或安装不完整

**缺失的 TTC 人才库标准功能**:
- 筛选栏: ❌（API 不支持按 location/source/tags 过滤）
- Drawer 详情面板: ❌
- 联系记录时间线: ❌
- 备注系统: ❌
- 批量打标签: ❌
- Kanban 看板: ❌
- 多候选人对比: ❌

### 2.4 垂类分析 — ❌ 不通过

**这不是"30分"的问题，是"0分"**:

```
curl http://localhost:8878/api/analytics/industry → 404 Not Found
```

- `/api/analytics/` 路由在 FastAPI 中不存在
- 没有行业分布 API
- 没有技能热度 API
- 没有渠道 ROI 分析
- 没有薪资分布分析
- 没有公司层级分析

**数据基础是够的**：3006 候选人 + 19542 岗位 + 3006 条 `industry_tags`，但这些数据从未被聚合分析过。

### 2.5 工程基础设施 — ❌ 不通过

| 项目 | 状态 | 说明 |
|---|---|---|
| 日志持久化 | ❌ | 只有 journalctl，没有文件日志、没有轮转 |
| API 认证 | ❌ | 所有 API 无认证，任何人都可以访问 |
| 密钥管理 | ❌ | 3 个 key 明文在 .env，无加密 |
| 健康检查 | ⚠️ | 有 `/health` 端点但无外部探针 |
| 监控告警 | ❌ | 无 |
| 备份策略 | ⚠️ | 有 backup.sh 但未验证内容 |
| 测试 | ❌ | 测试文件存在但从未在 CI 或部署时运行 |
| CI/CD | ❌ | 无 |
| 数据库迁移 | ❌ | 无 alembic |
| Docker | ❌ | 无 |

### 2.6 交互 — ⚠️ 有风险

**通过项**:
- Web + Bot 双通道可用
- Web 端 React SPA 正常
- Bot ws_client 运行中

**有风险项**:
- ws_client RSS 223MB — 占内存较大，可能内存泄漏
- API 无认证 — 任何人拿到 IP 就能查询所有候选人数据
- Streamlit 不能启动 — 整个仪表盘功能不可用
- 飞书 Bot 集成：已配置 Webhook，但事件订阅状态需要验证

---

## 三、总结优先级

### P0 — 安全漏洞（立即修复）

| # | 问题 | 操作 |
|---|---|---|
| 1 | `DASHSHOE_API_KEY` 和 `DEEPSEEK_API_KEY` 值完全相同 | 确认是重复配置还是 copy-paste；值不同的话分别用独立 key；值相同就删除一个不必要的变量 |
| 2 | API Key 明文存储在 `.env` | 上阿里云 KMS 或 `openssl enc -aes-256-cbc` 加密 |
| 3 | JWT_SECRET 硬编码且弱 | 生成真正随机的 secret，长度 ≥ 32 字符 |
| 4 | API 无认证（任何人可查候选人） | 加 JWT Bearer 认证 middleware |
| 5 | Streamlit 500 错误：index.html 缺失 | 重新安装 streamlit 或修复路径 |

### P1 — 数据与功能短板（本周修复）

| # | 问题 | 操作 |
|---|---|---|
| 6 | 7 个 TTC 字段不存在 | 加 ALTER TABLE 迁移脚本，重建 API 返回完整字段 |
| 7 | 仅 6 条有电话/邮箱 | 补充联系信息采集策略 |
| 8 | ATS 评分全 0 | 检查评分管线是否配置了评分规则 |
| 9 | 垂类分析 API: `/api/analytics/*` 全部 404 | 实现至少 industry/skill/source/salary 4 个端点 |
| 10 | 日志不落地 | 加 loguru `sink=` 到固定文件 + 轮转配置 |

### P2 — 前端与交互优化（下周）

| # | 问题 | 操作 |
|---|---|---|
| 11 | 候选人详情 API 仅返回 9 字段 | 扩展 API 返回完整性，后端支持细粒度字段选择 |
| 12 | 缺少筛选栏 | 后端加 query 参数过滤，前端加筛选 UI |
| 13 | 缺少 Drawer 详情面板 | 仿 TTC 左树右表布局 |
| 14 | 无批量操作 | 加 batch/tags 端点 + 前端多选 |
| 15 | ws_client 内存偏高 | 检查 WebSocket 连接泄露，加定时任务释放 idle 连接 |

### P3 — 架构（长期）

- 数据库从 SQLite 迁移到 RDS MySQL
- 加 ci/cd pipeline
- 加 Docker + docker-compose
- 实现完整的测试覆盖率并 CI 运行

---

## 四、修正后总体评估

| 维度 | 旧报告 | 实际（纠正后） |
|---|---|---|
| 代码质量 | 72/100 | ⚠️ 有风险（架构 OK，密钥/日志拖后腿） |
| 数据库 | ~58/100 | ⚠️ 有风险（数据量大但 7 字段缺失、电话填空率 0.2%） |
| 前端 | 65/100 | ❌ 不通过（Streamlit 500；API 仅暴露 9/28 字段） |
| 垂类分析 | 30/100 | ❌ 不通过（不是得分低，是功能根本不存在） |
| 交互 | 55/100 | ⚠️ 有风险（双通道 OK 但认证缺失+内存偏高） |
| 工程基础设施 | 未单独评分 | ❌ 不通过（密钥泄露、日志不落地、无 CI/CD、无 Docker） |

**关键纠正**: 旧报告的数字评分 72/100 因为事实错误（把不存在的字段说成存在、把不存在的 API 说成有）而偏高。基于**真实数据**的定性评分更准确——系统有好的架构基础，但在安全、数据完整性、前端可用性三个维度都有需要立即修复的问题。

**建议**: 修正这些事实错误后，先用 2 天修完 P0+P1 问题，再迭代 P2。架构本身是好的，不该推倒重来。
