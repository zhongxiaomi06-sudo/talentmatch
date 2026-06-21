# TalentMatch · AI 开发强制规则

> **本地 workspace 唯一路径**: `/Users/ashley/Documents/简历的工作信息/talentmatch/`
> **服务器**: `root@47.110.93.137` (yorkteam.cn)，路径 `/opt/recruit-bot-v5/`
> **SSH key**: `~/.ssh/id_ed25519`

---

## 一、改代码后必做（按顺序）

```bash
# 1. 测试（跳过需外部数据的 TTC 管道）
cd /Users/ashley/Documents/简历的工作信息/talentmatch
source venv/bin/activate
python -m pytest tests/ --ignore=tests/test_ttc_pipeline.py -k "not TTC" --tb=line -q

# 2. 构建前端（如果改了前端文件）
cd frontend/react-app && npx vite build && cd ../..

# 3. 部署到服务器
bash deploy.sh

# 4. 验证
bash verify.sh
```

**不要跳过任何步骤。测试不过就先修测试。验证不过就先修部署。**

---

## 二、服务器信息

| 项目 | 值 |
|------|----|
| 服务器 | `root@47.110.93.137` |
| 路径 | `/opt/recruit-bot-v5/` |
| SSH | `ssh -i ~/.ssh/id_ed25519 root@47.110.93.137` |
| 重启 | `systemctl restart recruit-bot` |
| 日志 | `journalctl -u recruit-bot -n 50 --no-pager` |

---

## 三、冲突管理

部署前检查：
```bash
bash conflict-check.sh
```

如果服务器和本地不一致 → **以服务器为准**（有人在服务器上直接改了）：
```bash
rsync -avz -e "ssh -i ~/.ssh/id_ed25519" \
  root@47.110.93.137:/opt/recruit-bot-v5/ ./ \
  --exclude='venv' --exclude='data' --exclude='frontend/react-dist'
```

---

## 四、关键注意事项

- **永远不要** 用 IP `112.124.3.17` 或 `47.101.204.120`
- **storage/ 有两个后端文件**：`sqlite_backend.py`（实际运行）和 `db.py`，改 storage 逻辑时两个都改
- **deploy.sh 的 LOCAL_SRC 是 talentmatch/ 不是 recruit-system/**
- **飞书文档** 用 `lark-cli docs +fetch --doc <TOKEN> --as bot` 读取
- **当前测试** 有 5 个边界条件失败（match scorer bounds），不影响功能，不用修
