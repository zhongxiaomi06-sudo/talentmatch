# TalentMatch · AI 开发强制规则

> 本文件对 AI 具有强制约束力。每次读取 talentmatch 下任何文件时，这些规则自动生效。
> 优先级：用户指令 > 本文件 > SKILL.md > 其他 AGENTS.md。

---

## 一、服务器环境（不可改的硬事实）

| 项目 | 值 |
|------|----|
| 生产服务器 | `root@47.110.93.137` (yorkteam.cn) |
| 部署路径 | `/opt/recruit-bot-v5/` |
| SSH 密钥 | `~/.ssh/rsa` |
| 后端端口 | 8878 (FastAPI + uvicorn) |
| 前端端口 | 443 (nginx → React SPA) |
| systemd 服务名 | `recruit-bot` |
| 数据库路径 | `/opt/recruit-bot-v5/data/sqlite/recruit.db` |
| HTTPS 域名 | https://yorkteam.cn |
| 本地 workspace | `/Users/ashley/Documents/简历的工作信息/talentmatch/` |
| Python 虚拟环境 | `talentmatch/venv/` |
| 测试套件目录 | `talentmatch/tests/` (10 个测试文件) |
| 前端源码目录 | `talentmatch/frontend/react-app/` |

**🔴 永远不要做的事**:
- ❌ 不要用 IP `47.110.93.137` — 这是旧服务器，已废弃
- ❌ 不要用 IP `47.101.204.120` — 这也是旧服务器
- ❌ 不要用路径 `/opt/recruit-bot/` — 生产路径是 `/opt/recruit-bot-v5/`
- ❌ 不要改 `deploy_v6.py` — 这个文件已废弃，里面的 IP 是错的
- ❌ 不要在 async 路由里同步调用 LLM — 用 `asyncio.to_thread()`
- ❌ 不要手写 ML 权重 — 用 `training/train.py` 的训练结果
- ❌ 不要把 API Key 写入代码 — 只在 `.env` 中配置

---

## 二、改代码后的强制流程（不可跳过）

每次修改**任何代码**后，AI 必须按以下顺序执行：

### Step 1: 跑测试
```bash
cd /Users/ashley/Documents/简历的工作信息/talentmatch
source venv/bin/activate
python -m pytest tests/ -x --tb=short -q
```
- 如果有测试失败 → **先修测试，不要继续部署**
- 如果是新功能 → **先补测试文件再继续**

### Step 2: 构建前端（如果改了前端文件）
```bash
cd frontend/react-app && npx vite build
```

### Step 3: 部署到服务器
```bash
cd /Users/ashley/Documents/简历的工作信息/talentmatch
bash deploy.sh
```
或手动：
```bash
# 打包后端
tar czf /tmp/recruit-deploy.tar.gz \
  --exclude='__pycache__' --exclude='.venv' --exclude='venv' \
  --exclude='node_modules' --exclude='.git' --exclude='*.bak' \
  --exclude='.DS_Store' --exclude='data/chromadb' \
  --exclude='training/*.pkl' --exclude='training/*.csv' \
  --exclude='training/*.json' \
  bot/ matching/ storage/ agents/ app/ pipelines/ resume_parser/ \
  job_parser/ tracking/ notify/ data_collection/ training/ scripts/ \
  tests/ main.py

# 上传
scp -i ~/.ssh/rsa -o StrictHostKeyChecking=no \
  /tmp/recruit-deploy.tar.gz root@47.110.93.137:/opt/recruit-bot-v5/

# 解压 + 替换前端 + 重启
ssh -i ~/.ssh/rsa -o StrictHostKeyChecking=no root@47.110.93.137 \
  "cd /opt/recruit-bot-v5 && tar xzf recruit-deploy.tar.gz --overwrite && systemctl restart recruit-bot"
```

### Step 4: 验证部署（必须）
```bash
bash verify.sh
```
- 健康检查必须返回 200
- 候选人 API 必须返回数据
- 如果任何验证失败 → **回滚并修复**

### Step 5: 报告结果
用以下固定格式向用户报告：
```
✅ 改动完成
- 测试: X/X 通过
- 部署: 已推送到 47.110.93.137
- 验证: 健康检查 OK, API 正常
- 改动文件: xxx.py, yyy.jsx
```

---

## 三、文件结构约定

```
talentmatch/
├── main.py              ← 入口（20行，工厂模式，不要往这里塞业务逻辑）
├── app/                 ← FastAPI 应用工厂 + 路由 + 配置
│   ├── api/             ← 所有 API 路由（按功能拆分文件）
│   ├── config.py        ← Settings 类
│   └── ...
├── agents/              ← 6 个 Agent（JD/Resume/Match/Outreach/Interview/Bias）
├── bot/                 ← 飞书客户端 + 卡片生成 + WS 连接
├── storage/             ← SQLite + ChromaDB 统一接口
├── pipelines/           ← 简历处理管道 + 匹配管道
├── resume_parser/       ← PDF/DOCX/IMG 提取 + LLM 结构化
├── job_parser/          ← JD 解析
├── matching/            ← 匹配引擎（规则 + 混合）
├── tracking/            ← 隐式反馈追踪
├── notify/              ← 主动推送通知
├── data_collection/     ← 反馈 + 外部导入
├── training/            ← XGBoost 训练流水线
├── frontend/react-app/  ← React + Ant Design v6 + Vite
│   └── src/pages/       ← 8 个页面组件
├── tests/               ← pytest 测试套件
├── docs/                ← 审计报告
├── data/                ← SQLite DB + 上传文件
├── AGENTS.md            ← 本文件（AI 强制规则）
├── SKILL.md             ← UI 设计规范
├── verify.sh            ← 一键验证脚本
├── deploy.sh            ← 一键部署脚本
└── backup.sh            ← 数据库备份脚本
```

---

## 四、代码规范

### Python 后端
- **入口文件**: `main.py` 不超过 30 行，只做 `create_app()` + `uvicorn.run()`
- **路由拆分**: 新功能加到 `app/api/` 下独立文件，不要在 main.py 里写端点
- **API 约定**: 全部用 Pydantic models 做请求/响应验证
- **异常处理**: Bare `except:` 禁止使用，必须指定具体异常类型
- **异步调用**: 网络 I/O（LLM API、飞书 API）必须用 `await` 或 `asyncio.to_thread()`
- **日志**: 用 `loguru`，不要用 `print()`
- **配置**: 用 `app/config.py` 的 `Settings` 类，不要在代码里硬编码路径
- **数据库**: 通过 `storage/db.py` 的接口操作，不要直接写 SQL

### React 前端
- **组件**: 只用 Ant Design v6 原生组件（Table, Card, Form, Modal, Drawer, Tag, Badge, Progress 等）
- **不要**手写 `<table>/<tr>/<td>` 做列表
- **不要**手写 div 做头像（用 `<Avatar>`）
- **技能标签**: 必须用 SKILL.md 中的 8 种分类颜色
- **分数**: 必须用 `scoreMeta()` 五级评分颜色
- **详情**: 用 `<Drawer>` 而不是 `<Modal>`（不遮挡背景）
- **API 封装**: 统一用 `src/api/index.js`

---

## 五、已知问题清单（AI 必须了解）

以下问题是多轮审计反复发现但尚未完全解决的，AI 在改相关代码时需特别留意：

| # | 问题 | 严重度 | 状态 |
|---|------|--------|------|
| 1 | `DASHSHOE_API_KEY` 和 `DEEPSEEK_API_KEY` 值相同（可能是 copy-paste 错误） | 🔴 P0 | 待确认 |
| 2 | API Key 明文存储在 `.env` | 🔴 P0 | 待修复（上 KMS 或加密） |
| 3 | `JWT_SECRET` 硬编码且弱 | 🔴 P0 | 待修复 |
| 4 | API 无认证（任何人可查候选人数据） | 🔴 P0 | 待修复 |
| 5 | 7 个 TTC 字段缺失（location/tags/company_tier/contact_notes/last_contacted_at/salary_low/salary_high） | 🟡 P1 | 待补全 |
| 6 | `candidates` 表无 `industry` 字段 | 🟡 P1 | 待加 |
| 7 | Streamlit 500 错误（index.html 缺失） | 🟡 P1 | 待修复 |
| 8 | Stats 页面全是假数据（5 个 Analytics API 前端零对接） | 🟡 P1 | 待对接 |
| 9 | Jobs 详情卡片缺失（行点击无响应） | 🟡 P1 | 待实现 |
| 10 | Match 候选人名字不可点击详情 | 🟡 P1 | 待实现 |
| 11 | Candidates 缺少筛选栏（location/source/tags） | 🟡 P1 | 待实现 |
| 12 | Candidates 详情是 Modal 不是 Drawer | 🟡 P1 | 待替换 |
| 13 | 多候选人对比前端入口缺失（后端 `/api/compare` 已有） | 🟢 P2 | 待实现 |
| 14 | `_conversations` 无锁（协程并发有竞态风险） | 🟡 P1 | 待修复 |
| 15 | TaskQueue 内存降级的 dequeue 未实现 | 🟡 P1 | 待补完 |
| 16 | 意图识别 LLM 调用是同步阻塞的（应改为 asyncio.to_thread） | 🟡 P1 | 待修复 |
| 17 | 飞书事件回调缺少幂等性保障 | 🟡 P1 | 待修复 |
| 18 | SQLite 连接每次请求新建（应加连接池或 WAL mode 检查） | 🟡 P1 | 待优化 |
| 19 | 日志不落地到文件（只依赖 journalctl） | 🟢 P2 | 待改进 |
| 20 | LightweightPredictor 权重是手写的（应接入 training/train.py 结果） | 🟢 P2 | 待修复 |
| 21 | 服务器实际使用 `storage/sqlite_backend.py`，不是 `storage/db.py`（__init__.py 导入的是 SqliteBackend） | 🔴 关键 | 已知，改 storage 模块时注意同步两个文件 |
| 22 | Dashboard KPI 数字来自 `/api/stats`（实时 COUNT），前端 OK | 🟢 已确认 | 已验证 |
| 23 | Candidates 列表需服务端分页（3042 条不能一次全加载） | 🟡 P1 | 已修复 |

---

## 六、飞书文档读取规则

用户经常通过飞书文档（feishu.cn/wiki/* 或 feishu.cn/docx/*）传达需求。

**🔴 强制规则：遇到飞书文档链接时，必须用 lark-cli bot 身份优先读取。**

```bash
# 正确方式 — bot 身份读取 wiki/docx
lark-cli docs +fetch --doc <TOKEN> --as bot

# 不要用 user 身份（可能缺 scope）
# 不要用 WebFetch 回退（可能内容不完整）
```

- 文档 URL 格式: `https://xxx.feishu.cn/wiki/<TOKEN>` 或 `https://xxx.feishu.cn/docx/<TOKEN>`
- 从 URL 中提取 TOKEN（`/wiki/` 或 `/docx/` 之后的部分）
- 优先使用 `lark-cli docs +fetch --doc <TOKEN> --as bot`
- 只有当 bot 调用失败时，才使用 `lark-reader` skill 作为备选（通过截图方式读取）
- 读取到内容后，逐条提取需求并核对完成状态
- 在审计报告中标注"已读取飞书文档: <URL>"

## 七、AI 行为指令

以下是 AI 在任何对话中都必须遵守的硬性行为规则：

1. **改完代码 ≠ 完成**。必须跑完 Step 1-5（测试→构建→部署→验证→报告）才算完成。
2. **不跳过验证**。不管多小的改动（哪怕只改一行），都要跑 `verify.sh`。
3. **测试不过不部署**。任何单元测试失败必须先修复。
4. **验证不过不回用户**。健康检查和 API 验证必须全部通过才向用户报告"完成"。
5. **不推倒重来**。系统架构是好的（工厂模式+模块化+6 Agent），改动要精准、最小化。
6. **只改目标文件**。不要顺手重构无关代码。
7. **改动后更新审计记录**。在 `docs/` 目录下新建或追加审计日志。
8. **不做表面修复**。修根因而非症状（如：不是"改前端展示"而是"补后端字段+前端对接"）。

---

## 八、部署检查清单（每次部署前自检）

- [ ] `python -m pytest tests/ -x --tb=short -q` 全部通过
- [ ] SSH 密钥路径正确: `~/.ssh/rsa`
- [ ] 前端已构建（如果改过前端）: `frontend/react-app/dist/` 存在
- [ ] `deploy.sh` 内 SERVER 变量为 `root@47.110.93.137`
- [ ] 部署包不含 `__pycache__` `.venv` `node_modules` 等无用文件
- [ ] 部署后 `curl https://yorkteam.cn/health` 返回 200
- [ ] 部署后 `curl https://yorkteam.cn/api/candidates/stats` 返回有效数据

---

## 九、审计日志约定

每次完成一轮改动后，在 `docs/` 下创建审计日志：
```
docs/audit-YYYY-MM-DD.md
```
内容包含：
- 改了什么文件
- 测试结果
- 部署状态
- 已知剩余问题

使用 `audit-reporter` skill 的固定格式输出。
