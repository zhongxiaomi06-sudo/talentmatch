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
