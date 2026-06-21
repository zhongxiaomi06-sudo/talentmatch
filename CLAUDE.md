# CLAUDE.md — TalentMatch 猎头人岗智能匹配系统

## 项目概览
- **产品**: TalentMatch — AI 驱动的猎头简历解析与岗位匹配系统
- **域名**: yorkteam.cn | **服务器**: 47.110.93.137
- **部署路径**: /opt/talentmatch | **服务名**: talentmatch (port 8878)
- **用户**: 上海决胜人力资源有限公司

## 核心规则（每次必须遵守）

### 1. Skill 优先原则
**在执行任何任务前，先搜索社区是否有现成的 Claude Code skill、MCP server 或工具可以加速。**
- 检查系统提示中可用的 skill 列表
- 匹配/评分/简历解析相关：优先用开源库而非自写
- 如果存在合适的 skill，调用 Skill 工具而非手动实现

### 2. 代码库结构
两个目录是同一系统的双副本，修改必须同步：
- `recruit-system/` — 生产部署版本
- `talentmatch/` — 开发版本
- 对其中一个的修改必须同步到另一个

### 3. 改完代码 ≠ 完成
```
改代码 → 跑测试 → 构建前端 → 部署 → 验证
```
缺一不可。验证通过才算完成。

### 4. 指令约定
- "检查" = 仅报告问题，不要修复
- "全部删除" = 包括子目录和 node_modules
- "是否有问题" = P0/P1/P2 分级报告
- "彻底的检查" = 0 残留才是完成
- 用户说"继续"或空输入 = 继续当前未完成的工作

### 5. 质量红线
- **零**裸 except:
- **零**硬编码凭据/密码/API Key
- **零**硬编码 IP 地址（112.124.3.17 是旧服务器，必须用 47.110.93.137）
- **零**硬编码绝对路径（/Users/ashley/、/opt/recruit-bot/）
- **零**`shell=True` 注入
- **零**废弃代码引用

### 6. 命名统一
- 产品: **TalentMatch**
- 服务: **talentmatch** (不是 recruit-bot)
- 服务器: **yorkteam.cn** / **47.110.93.137**
- SSH 密钥: `~/.ssh/id_ed25519` → `~/.ssh/id_rsa`(fallback)

## 项目 Skill

| 命令 | 功能 |
|------|------|
| `/audit` | 全面代码审计（硬编码、裸except、废弃IP、注入）— 仅报告 |
| `/fix` | 审计 → 分类修复 → 验证循环，直到 0 残留 |
| `/ship` | 一键部署: pytest → npm build → deploy.sh → verify.sh |
| `/save` | Git 提交 + 推送 + Memory 同步 |

使用 `/` 调用这些 skill 时，按 `.claude/skills/<name>.md` 中的流程执行。

## 部署流水线
```bash
# 1. 测试
cd talentmatch && pytest tests/ -q
# 2. 构建前端
cd frontend/react-app && npm run build
# 3. 部署
bash deploy.sh
# 4. 验证
bash verify.sh
```

## 关键文件索引
- 匹配引擎: `matching/unified_engine.py` (v7 统一引擎，8维度可配置权重)
- 旧引擎封存: `matching/archived_v6/` (engine_v6.py, matcher_v6.py, hybrid_engine_v6.py)
- 权重配置: `matching/config/scoring_weights.json` (非工程师可编辑)
- 存储层: `storage/db.py` (含向量搜索), `storage/sqlite_backend.py`
- 配置: `app/config.py`, `.env` (gitignored)
- 测试: `tests/`
- 审计报告: `docs/audit-2026-06-19.md`

## 已知技术债
- 反馈数据未回流到评分权重（Bradley-Terry 框架已搭建，待接入真实录用数据）
- 无连接池、无缓存
