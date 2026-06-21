# 猎头简历智能解析系统 · 系统架构 v5（最终部署版）

> **设计理念**: 猎头在飞书里「发文件 → AI 自动处理 → 入库 → 匹配」，零学习成本
> **服务器**: 47.110.93.137:8878 (systemd 守护)
> **LLM**: DashScope Qwen-plus (主) / DeepSeek-chat (备用)
> 版本: v5.0 | 2026-06-13

---

## 一、架构总览

```
飞书Bot ←→ FastAPI Webhook (:8878) → Resume Parser → SQLite (业务数据)
                                         → Job Parser    → ChromaDB (向量数据)
                                         → Match Engine  → Redis (任务队列)
                                         → Feishu Client → 卡片消息
```

## 二、部署架构

```
服务: FastAPI + Uvicorn (systemd 守护)
Python: 3.9 (venv)
数据库: SQLite (业务) + ChromaDB 嵌入式 (向量)
缓存: 内存会话会话
LLM: DashScope qwen-plus (阿里云)
```

## 三、API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| /webhook/event | POST | 飞书事件回调 |
| /webhook/card | POST | 卡片交互按钮 |
| /api/parse | POST | 简历解析 |
| /api/match | POST | JD匹配 |
| /api/candidates | GET | 候选人列表 |
| /api/jobs | GET/POST | 岗位管理 |
| /api/stats | GET | 系统统计 |
| /health | GET | 健康检查 |

## 四、飞书 Bot 功能

| 功能 | 状态 |
|------|------|
| 文件接收 (PDF/DOCX/图片) | ✅ |
| LLM 结构化提取 | ✅ |
| ATS 评分 | ✅ |
| 卡片消息回复 | ✅ |
| 多轮对话 | ✅ |
| 批量上传 | ✅ |
| JD 匹配 | ✅ |
| 向量搜索 | ✅ |
| 猎头潜规则加权 | ✅ |
| 主动推送 | 🔲 后续迭代 |
| 飞书多维表格同步 | 🔲 后续迭代 |

## 五、技术栈

| 模块 | 方案 | 说明 |
|------|------|------|
| 框架 | FastAPI | Python 异步 |
| LLM | Qwen/DeepSeek | 自动回退 |
| 向量库 | ChromaDB | 嵌入式免运维 |
| 业务库 | SQLite | 零运维 |
| 消息队列 | Redis | 本地 Docker |
| 飞书SDK | lark-oapi | 官方 |
| 格式解析 | pypdf + pdfplumber + python-docx | 双引擎备用 |
| OCR | pytesseract / PaddleOCR | 可选 |

## 六、代码模块

```
/opt/recruit-bot-v5/
├── main.py              # 主入口 + Webhook
├── resume_parser/       # 简历解析
├── job_parser/          # JD解析
├── matching/            # 匹配引擎
├── storage/             # 存储层
├── pipelines/           # 管道
├── bot/                 # 飞书客户端
├── .env                 # 配置
└── 系统部署验证报告.md   # 验证文档
```
