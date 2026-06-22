---
name: "source-command-whitescreen"
description: "白屏监控守护 — 健康检查 + 进程存活 + 关键 API 响应监控"
---

# source-command-whitescreen

Use this skill when the user asks to run the migrated source command `whitescreen`.

## Command Template

# TalentMatch 白屏监控

## 监控维度

### 1. 进程存活检查
```bash
ssh root@47.110.93.137 "systemctl is-active talentmatch 2>/dev/null || echo 'DOWN'"
```

### 2. Health API
```bash
curl -sf -o /dev/null -w '%{http_code}' https://yorkteam.cn/health
# 期望: 200
```

### 3. 关键 API 响应
```bash
# 候选人 API — 预期返回 JSON
curl -sf https://yorkteam.cn/api/candidates/stats 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('candidates', d.get('total', 0)))"
```

### 4. 飞书 Webhook 连通性
```bash
# 检查 webhook 端点可访问
curl -sf -o /dev/null -w '%{http_code}' https://yorkteam.cn/webhook/event
# POST only — GET 应返回 405 (Method Not Allowed) 或 200
```

### 5. 前端可访问
```bash
curl -sf -o /dev/null -w '%{http_code}' https://yorkteam.cn/
# 期望: 200
```

## 白屏问题快速诊断

| 现象 | 检查 |
|------|------|
| 页面白屏 | API_BASE 配置 + nginx + CORS |
| API 500 | `systemctl status talentmatch` + `journalctl -u talentmatch --since '5 min ago'` |
| 匹配失败 | DB_PATH 是否可写 + ChromaDB 是否活跃 |
| 飞书无响应 | FEISHU_APP_ID/SECRET + webhook URL 配置 |
