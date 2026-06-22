# TalentMatch · AI 开发强制规则

> **本地 workspace 唯一路径**: `/Users/ashley/Documents/简历的工作信息/talentmatch/`  
> **服务器**: `root@47.110.93.137` (yorkteam.cn)，路径 `/opt/recruit-bot-v5/`  
> **SSH key**: `~/.ssh/id_ed25519`

---

## 一、权威文档索引

为避免重复，以下信息请优先查阅对应文件：

| 文件 | 内容 |
|------|------|
| `CLAUDE.md` | 当前状态、工作流、停止条件、冲突管理、关键注意 |
| `工程档案_v7.md` | 详细审计历史与架构档案 |
| `子系统问题清单_2026-06-22.md` | 问题追踪与修复进度 |
| `talentmatch/docs/NAMING.md` | 部署命名规范 |

---

## 二、飞书文档优先

**任何 `feishu.cn/wiki/*` 或 `feishu.cn/docx/*` 链接，必须优先用 bot 身份读取：**
```bash
lark-cli docs +fetch --api-version v2 --doc "<完整URL>" --doc-format markdown --as bot
```
若 bot 返回权限错误，再 fallback 到 `--as user`。

---

## 三、服务器信息

| 项目 | 值 |
|------|----|
| 服务器 | `root@47.110.93.137` |
| 路径 | `/opt/recruit-bot-v5/` |
| SSH | `ssh -i ~/.ssh/id_ed25519 root@47.110.93.137` |
| 重启 | `systemctl restart recruit-bot` |
| 日志 | `journalctl -u recruit-bot -n 50 --no-pager` |
| 端口 | 8878 (后端), 443/nginx (前端) |

---

## 四、关键注意事项

- **永远不要** 用 IP `112.124.3.17` 或 `47.101.204.120`
- **deploy.sh 的 LOCAL_SRC 是 talentmatch/ 不是 recruit-system/**
- **前端 Candidates.jsx 列规范（York要求）**：
  - 8列：姓名/年龄/工作经验/公司/岗位/学校/地点/上传人
  - 列表+卡片双视图
  - 详情为 Tabs（职业画像/技能标签/工作经历/教育背景）
  - 岗位列下方显示工种识别结果（role_type）
- **API 响应格式**：`/api/candidates` 返回 `{items:[], total:N, page:N, page_size:N}`，前端已做兼容处理
- **打标系统**：tags 字段在 candidates 表已就绪
- **工种自动识别**：API `/api/candidates/batch-classify` 可批量运行 classifier
- **后台任务**：每5min聚合隐式信号，每30min健康日志，每小时BT反馈学习
- **后台任务监控**：`GET /health/scheduler`
- **存储连接**：busy_timeout 统一 30000ms，WAL 模式，线程本地连接池（可设置 `DISABLE_SQLITE_POOL=1` 禁用）

---

## 五、Codex 自反规则（2026-06-21 血泪教训）

### 规则1：JSX 修改只用精确行号，禁止字符串拼接
- ❌ 禁止用 Python `str.replace()` 改 JSX 文件
- ✅ 用 `sed -n '行号p'` 定位 → 精确行号 python 替换
- 原因：rolldown JSX parser 对 `)}` token 极其敏感，字符串替换必出语法错误

### 规则2：改配置后必须检查进程实际参数
- ❌ 不能只看文件内容
- ✅ 改完 settings.json 后，`ps aux | grep claude` 确认进程实际参数
- 原因：命令行参数（如 `--max-thinking-tokens 31999`）会覆盖配置文件

### 规则3：阈值/提示/判断 三元一致
- verify.sh 的 `if [ $X -ge N ]` / pass提示 / fail提示 必须一致
- 例：判断 `-ge 8`，pass 写 `≥8 OK`，fail 写 `need ≥8`（不能一个10一个8）

### 规则4：严格执行 6 步工作流
- 改代码 → 跑测试 → 构建前端 → 部署 → 验证 → 报告结果
- 不跳过任何步骤，不交付未验证的改动

### 规则5：3次同错必换策略
- 同一种修复方案连续失败 3 次 → 必须换完全不同的方法
- 原因：反复试同样的方案 = 浪费用户时间

---

## 六、AI 工具组合规则（Claude Code + OpenCode + Kimi）

### 规则6：Claude Code 是执行 owner
- 最终改代码、跑测试、部署、验证，必须由 Claude Code 完成或确认
- OpenCode 可以做分析/设计/审计，但不要把它的 patch 不经 review 直接 apply

### 规则7：OpenCode 做重型脑力任务
- 适合：复杂架构设计、跨文件重构方案、安全审计、性能分析、 adversarial review
- 推荐 agent：`metis`（深度分析）、`oracle`（review）、`prometheus`（安全/风险）、`atlas`（重构）

### 规则8：同一文件不要双开同时改
- Claude Code 和 OpenCode 同时写同一个文件 = 冲突/覆盖
- 协作顺序：OpenCode 输出方案 → Claude Code 审阅并落地

### 规则9：所有工具共用同一分支和 baseline
- 日常开发分支：`stable-v7`
- 测试基线：**271 passed, 0 failed, 3 deselected**
- 任何工具改完后都要跑同一套 pytest + verify.sh

### 规则10：改完立即保存
- 不要等所有工具都跑完再 commit
- Claude Code 每完成一个可验证的改动 → `/save` 或手动 `git commit && git push origin stable-v7`
- 防止多个 AI 会话并行时互相覆盖
