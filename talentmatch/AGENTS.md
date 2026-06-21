# TalentMatch · AI 开发强制规则

> 本文件对 AI 具有强制约束力。本地 workspace 和服务器必须保持同步。
> 优先级：用户指令 > 本文件 > SKILL.md。

---

## 一、冲突管理（最高优先级）

### 1.1 每次操作前的检查
```bash
bash conflict-check.sh
```
- 如果 0 diverged → 可以安全操作
- 如果有 diverged → 必须先解决冲突

### 1.2 冲突解决
| 场景 | 处理 |
|------|------|
| 本地 workspace 改了，服务器没改 | `bash deploy.sh` 推上去 |
| 服务器被人直接改了，本地没改 | `bash conflict-check.sh` → 以服务器为准 → rsync 回本地 |
| 两边都改了 | 停下来报告用户，不要强制覆盖 |

### 1.3 同步命令
```bash
# 服务器 → 本地（以服务器为准）
rsync -avz -e "ssh -i ~/.ssh/id_ed25519" root@47.110.93.137:/opt/recruit-bot-v5/ ./  --exclude='venv' --exclude='data'

# 本地 → 服务器（以本地为准）
bash deploy.sh
```

---

## 二、服务器环境（不可改）

| 项目 | 值 |
|------|----|
| 生产服务器 | `root@47.110.93.137` |
| 部署路径 | `/opt/recruit-bot-v5/` |
| SSH 密钥 | `~/.ssh/id_ed25519` (备用: `~/.ssh/id_rsa`) |
| 服务 | `systemctl restart recruit-bot` |
| 域名 | https://yorkteam.cn |

❌ 不要用 `112.124.3.17` 或 `47.101.204.120`（旧服务器）

---

## 三、改代码后强制流程

1. **run tests**: `python -m pytest tests/ --ignore=tests/test_ttc_pipeline.py -k "not TTCPipeline" -q`
2. **conflict check**: `bash conflict-check.sh`
3. **deploy**: `bash deploy.sh`
4. **verify**: `bash verify.sh --skip-deploy`
5. **report** to user with test/deploy/verify results

---

## 四、已知问题

| # | 问题 | 状态 |
|---|------|------|
| 1 | server 和 workspace 有 duplicate (sqlite_backend.py vs db.py) | 同步时两个都改 |
| 2 | matching/unified_engine.py 有 education 字段类型 bug | 已修复 (_to_str) |
| 3 | 测试有 5 个失败（match score bounds 等边界条件） | 可接受 |
| 4 | SSH key 路径为 ~/.ssh/id_ed25519 | deploy.sh/verify.sh 自动检测 |

---

## 五、飞书文档规则

遇到 feishu.cn/wiki/* 或 docx/* 链接 → 用 `lark-cli docs +fetch --doc <TOKEN> --as bot` 读取。
