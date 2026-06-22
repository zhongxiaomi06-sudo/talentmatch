# CLAUDE.md — TalentMatch 猎头人岗智能匹配系统

> 本地: `/Users/ashley/Documents/简历的工作信息/talentmatch/`  
> 服务器: `root@47.110.93.137` (yorkteam.cn)  
> 部署路径: `/opt/recruit-bot-v5/` | 服务名: `recruit-bot` | 端口: `8878`  
> SSH: `ssh -i ~/.ssh/id_ed25519 root@47.110.93.137`  
> 命名规范: 见 `talentmatch/docs/NAMING.md`

---

## 当前状态

| 指标 | 值 |
|------|-----|
| 测试 | **271 passed, 0 failed, 3 deselected** |
| 服务 | active (recruit-bot) |
| Health | 200 OK + `/health/scheduler` |
| 候选人 | 57 (数据库) / 显示正常 |
| 前端 | 8 列表格 + 卡片视图，Candidates/Jobs/Dashboard/Search/Match/Batch/Stats/MyCandidates 全可用 |
| 后端入口 | `app/__init__.py:create_app()`（`main.py` 仅为 CLI 包装） |
| 存储后端 | 统一 SQLite 核心 schema：`storage/sqlite_common.py:UNIFIED_SCHEMA`；连接池已启用 |
| 匹配引擎 | v7 UnifiedMatchEngine · 8维度 · 批量编码 · Bradley-Terry 反馈每小时自动学习 |
| 后台任务 | 每5min聚合隐式信号 · 每30min健康日志 · 每小时BT反馈学习 |

## 当前阻塞与下一步

| 阻塞 | 状态 | 下一步 |
|------|------|--------|
| 飞书 App 审核 | `activate_status=2` 审核中 | 用户在飞书开放平台「安全设置」添加测试成员；等待 Feishu 批准 |
| RDS MySQL 迁移 | 延后 | 当前 13K 候选人 SQLite 足够，200K+ 真实数据或 Bot 上线后再迁移 |
| 真实候选人数据 | 部分完成 | `training/data/resume_corpus_*.jsonl` 已存在；TTC 路径需确认；可运行 `training/data_scraper.py` 拉 HuggingFace |

### 数据补充命令

```bash
cd /Users/ashley/Documents/简历的工作信息/recruit-system
source venv/bin/activate

# 1. 导入 florex resume corpus（如 /tmp/resume_corpus/resume_data 已下载）
python training/import_resume_corpus.py

# 2. 拉 HuggingFace 公开数据集
python training/data_scraper.py

# 3. 导入本地 TTC 简历（路径需替换为实际位置）
export TTC_DIR=/Users/ashley/Downloads/ttc
python training/data_scraper.py

# 4. 生成合成数据补充
python training/data_collector.py
```

## 安全注意

- `.env` 和数据库凭据不要提交；`.gitignore` 应排除 `.env*`
- GitHub remote URL 已修复，不再包含 OAuth token
- 旧 GitHub token 已标记轮换，请登录 GitHub Settings → Developer settings 删除并重建

---

## 飞书文档优先
**任何 `feishu.cn/wiki/*` 链接，优先用 bot 身份读取：**
```bash
lark-cli docs +fetch --api-version v2 --doc "<URL>" --doc-format markdown --as bot
```

---

## 工作流

```
改代码 → 测试 → 构建前端 → 部署 → 验证
```

**不跳过步骤。测试不过就修，验证不过就修。3次尝试后报告给用户。**

```bash
# 1. 测试
cd talentmatch && source venv/bin/activate
python -m pytest tests/ --ignore=tests/test_ttc_pipeline.py -k "not TTC" --tb=line -q

# 2. 构建前端
cd frontend/react-app && npx vite build && cd ../..

# 3. 部署
bash deploy.sh

# 4. 验证
bash verify.sh
```

---

## 多工具组合工作流（Claude Code + oh-my-openagent + Kimi Code Plan）

| 工具 | 角色 | 主模型 | 什么时候用 |
|------|------|--------|-----------|
| **Claude Code** | 日常驾驶舱 + 执行器 | Kimi K2.7 (via Kimi Code Plan) | 改代码、跑测试、部署、验证、协调 |
| **OpenCode + oh-my-openagent** | 重型分析 / 多学科 review | Kimi K2.6 / GPT-5.5 | 复杂设计、审计、跨文件重构、 adversarial review |
| **Kimi Code Plan** | 模型能力层 | Kimi K2.7 / K2.6 / K2.5 | 为 Claude Code 和 oh-my-openagent 提供长上下文、强编码模型 |

### 典型任务分工

```
日常小迭代          → Claude Code 单独完成
复杂架构/设计       → Claude Code Plan Mode + OpenCode 并行深探
代码审计            → OpenCode /audit  →  Claude Code 按结果修复
批量修复            → Claude Code /fix 或手动循环
上线发布            → Claude Code /ship 或手动 6 步流程
保存/推送           → Claude Code /save 或手动 git commit + push
线上白屏监控        → OpenCode /whitescreen → Claude Code 诊断修复
```

### 常用入口速查

```bash
# Claude Code（当前会话）
/ship           # 一键测试→构建→部署→验证
/save           # 提交 + push + memory 提醒
/audit          # 调用 .agents/skills/source-command-audit
/fix            # 审计 → 修复 → 验证循环
/whitescreen    # 白屏监控

# OpenCode（另一个终端）
cd /Users/ashley/Documents/简历的工作信息
opencode --agent metis "帮我分析 Bradley-Terry 反馈学习的边界情况"
opencode --agent atlas "把这段代码重构为更清晰的结构"
opencode --agent prometheus "review 这个 PR 的安全风险"
```

### 协作防冲突原则

1. **同一文件不要双开同时改** — Claude Code 和 OpenCode 同时写一个文件会产生冲突。
2. **Claude Code 负责落地** — OpenCode 做分析/设计/Review，Claude Code 负责最终 Apply。
3. **改前 pull，改后 push** — 任何工具修改前先看 `git status`，改完后立即 commit，避免丢失。
4. **统一分支** — TalentMatch 日常开发在 `stable-v7`；大版本实验走 `v8-stable` / `v8-tracking`。
5. **不要重复开 Plan** — 复杂任务先在 Claude Code 里 `/enter-plan-mode`，确定方案后再让 OpenCode 做深探。

### 配置检查清单

- [ ] Claude Code `.claude/settings.json` 已配项目 hooks + env（TALENTMATCH_SERVER 等）
- [ ] OpenCode `~/.config/opencode/opencode.json` 已启用 `oh-my-openagent`
- [ ] oh-my-openagent `~/.config/opencode/oh-my-openagent.json` 已配置 agents + categories
- [ ] Kimi Code Plan API 可用，Claude Code 实际调用 `kimi-for-coding/kimi-k2.7`
- [ ] `lark-cli` 可访问飞书文档（bot 身份）
- [ ] SSH key `~/.ssh/id_ed25519` 可登录 `47.110.93.137`
- [ ] Python venv `talentmatch/venv` 可用，pytest 基线 **271 passed, 0 failed**
- [ ] Node 可用，`frontend/react-app` 可 `npx vite build`

---

## 停止条件（防死循环）
- 测试: 271 passed, 0 failed → 可接受
- 验证: verify.sh 输出 `6 passed, 0 failed` → 完成
- **超过3轮循环未解决 → 停止并报告用户**

---

## 冲突管理
部署前运行 `bash conflict-check.sh`。  
**服务器与本地不一致 → 以服务器为准，先 rsync 同步。**

---

## 关键注意
- `recruit-system/` 目录已废弃，**不要修改**
- IP: **只用 `47.110.93.137`**，不用 `112.124.3.17`
- SQLite 连接池默认启用；如需禁用，设置环境变量 `DISABLE_SQLITE_POOL=1`
- Bradley-Terry 权重学习每小时运行，结果写入 `matching/config/scoring_weights.json`
- 后台任务状态：`GET /health/scheduler`

---

## 历史审计与详细架构

完整审计记录、架构图和历史修复清单见：

- `工程档案_v7.md`
- `talentmatch/docs/NAMING.md`
- `子系统问题清单_2026-06-22.md`
