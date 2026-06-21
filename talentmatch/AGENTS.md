# TalentMatch · AI 开发强制规则

> **本地 workspace 唯一路径**: `/Users/ashley/Documents/简历的工作信息/talentmatch/`
> **服务器**: `root@47.110.93.137` (yorkteam.cn)，路径 `/opt/recruit-bot-v5/`
> **SSH key**: `~/.ssh/id_ed25519`

---

## 一、飞书文档优先

**任何 `feishu.cn/wiki/*` 或 `feishu.cn/docx/*` 链接，必须优先用 bot 身份读取：**
```bash
lark-cli docs +fetch --api-version v2 --doc "<完整URL>" --doc-format markdown --as bot
```
若 bot 返回权限错误，再 fallback 到 `--as user`。

---

## 二、改代码后必做（按顺序，不可跳过）

```bash
# 1. 测试
cd /Users/ashley/Documents/简历的工作信息/talentmatch
source venv/bin/activate
python -m pytest tests/ --ignore=tests/test_ttc_pipeline.py -k "not TTC" --tb=line -q

# 2. 构建前端（如果改了前端文件）
cd frontend/react-app && npx vite build && cd ../..

# 3. 部署到服务器
bash deploy.sh

# 4. 验证（测试+健康+前端列检查）
bash verify.sh
```

**测试不过就先修测试。验证不过就先修部署。不可跳过任何步骤。**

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

## 四、冲突管理（铁律）

部署前必须运行冲突检测：
```bash
bash conflict-check.sh
```

**如果服务器和本地不一致 → 以服务器为准**（有人在服务器上直接改了）：
```bash
rsync -avz -e "ssh -i ~/.ssh/id_ed25519" \
  root@47.110.93.137:/opt/recruit-bot-v5/ ./ \
  --exclude='venv' --exclude='data' --exclude='frontend/react-dist' \
  --exclude='AGENTS.md' --exclude='verify.sh' --exclude='deploy.sh' --exclude='conflict-check.sh'
```

---

## 五、关键注意事项

- **永远不要** 用 IP `112.124.3.17` 或 `47.101.204.120`
- **storage/ 有两个后端文件**：`sqlite_backend.py`（实际运行）和 `db.py`，改 storage 逻辑时两个都改
- **deploy.sh 的 LOCAL_SRC 是 talentmatch/ 不是 recruit-system/**
- **当前测试** 有 5 个边界条件失败（match scorer bounds, import/env），不影响功能，不用修
- **前端 Candidates.jsx 列规范（York要求）**：
  - 8列：姓名/年龄/工作经验/公司/岗位/学校/地点/上传人
  - 无技能列、无操作列
  - 详情为单页（非Tab），含人才标签区域
  - 岗位列下方显示工种识别结果（role_type）
- **打标系统**：tags 字段在 candidates 表已就绪，前端有"人才标签" Card
- **工种自动识别**：API `/api/candidates/batch-classify` 可批量运行 classifier

---

## 六、完整工作流

```
AI改代码 → AI跑测试 → 测试通过 → AI构建前端 → AI部署 → AI验证(v erify.sh全绿) → AI报告结果 → 等待确认
```

**verify.sh 必须 ALL PASS（当前阈值：passed≥140 且 failed≤5，Health=200，Candidates>0，Service=active，前端列≥10 title）**
