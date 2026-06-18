# 猎头简历智能解析系统 v6 · API 文档

> 版本: 6.0.0 | 最后更新: 2026-06-13

---

## 快速开始

### 1. 连接飞书 Bot

在飞书找到应用 `猎头简历助手`，直接发送消息：

```
📄 发送文件 → 自动解析入库
💬 /help → 查看所有命令
```

### 2. API 基础地址

```
http://112.124.3.17:8878
```

---

## 一、Agent 管道 API (`/api/agents/`)

### 1.1 系统状态
```
GET /api/agents/status
```
返回 Agent 管道状态、可用 Agent 列表、存储统计。

### 1.2 解析 JD
```
POST /api/agents/parse-jd
```
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| jd_text | string | 是 | 岗位描述文本 |
| source | string | 否 | 来源标识 (默认: api) |

**返回**: 结构化 JD，包含标题、公司、技能、潜规则等。

### 1.3 解析简历（文件上传）
```
POST /api/agents/screen-resume
```
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| file | file | 是 | 简历文件 (PDF/DOCX/TXT/图片) |

**返回**: 结构化候选人画像（技能、教育、工作经历、亮点等）。

### 1.4 简历文本解析
```
POST /api/agents/screen-resume-text
```
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| text | string | 是 | 简历文本内容 |
| filename | string | 否 | 文件名 |

### 1.5 候选人-岗位匹配
```
POST /api/agents/match
```
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| jd_text | string | 是 | 岗位描述 |
| resume_text | string | 是 | 简历文本 |
| use_llm | bool | 否 | 是否LLM深度分析 |

**返回**: 匹配评分（0-100）、技能匹配/缺失、推荐评级。

### 1.6 运行完整管道
```
POST /api/agents/pipeline
```
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| jd_text | string | 是 | 岗位描述 |
| batch_files | string | 否 | 简历文件路径(逗号分隔) |
| min_score | float | 否 | 最低匹配分 (默认70) |
| top_k | int | 否 | 返回数量 (默认10) |
| outreach_tone | string | 否 | 外联语气: professional/casual/direct |
| save_to_db | bool | 否 | 自动入库 (默认true) |
| background | bool | 否 | 后台运行 |

**管道8阶段执行**:
1. ✅ 解析 JD → 提取结构化需求
2. ✅ 筛选简历 → 提取候选人画像
3. ✅ 匹配评分 → 规则+LLM混合评分
4. ✅ 偏见审计 → DEI合规检查
5. ✅ 外联起草 → 个性化消息
6. ✅ 面试计划 → 定制面试题
7. ✅ 结果入库 → 保存到人才/职位库
8. ✅ 飞书通知 → 发送结果卡片

### 1.7 管道+文件上传+飞书通知（推荐）
```
POST /api/agents/pipeline-with-files-and-notify
```
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| jd_text | string | 是 | 岗位描述 |
| files | file[] | 是 | 简历文件（支持多文件） |
| chat_id | string | 否 | 飞书会话ID |
| min_score | float | 否 | 默认70 |
| top_k | int | 否 | 默认10 |

**猎头最佳使用方式**: 上传JD文本 + 多份简历文件 → 自动匹配 → 自动通知到飞书。

### 1.8 外联起草
```
POST /api/agents/outreach
```
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| candidate_name | string | 是 | 候选人姓名 |
| job_title | string | 是 | 岗位名称 |
| strengths | string | 否 | 候选人优势 |
| tone | string | 否 | professional/casual/direct |

**返回**: 个性化外联消息（标题+正文+渠道+时间建议）。

### 1.9 生成面试计划
```
POST /api/agents/interview-plan
```
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| candidate_json | string | 是 | 候选人信息的JSON |
| job_json | string | 是 | 岗位信息的JSON |

**返回**: 面试问题列表（含分类、难度、期望答案信号）。

### 1.10 偏见审计
```
POST /api/agents/bias-audit
```
审计匹配评估中是否存在学历/公司/年龄/性别等偏见。

---

## 二、人才库管理 (`/api/agents/`)

### 2.1 查看人才库
```
GET /api/agents/candidates?limit=50&offset=0&owner=hunter_id
```

### 2.2 查看职位库
```
GET /api/agents/jobs?status=active&limit=50&owner=hunter_id
```

### 2.3 全局搜索
```
GET /api/agents/search?query=Python+推荐系统&limit=10
```
跨候选人、岗位、匹配记录的统一搜索。

### 2.4 更新候选人
```
PATCH /api/agents/candidates/{candidate_id}
Body: {"current_role": "高级工程师", "skills": ["Python", "ML"]}
```

### 2.5 删除候选人/岗位
```
DELETE /api/agents/candidates/{candidate_id}
DELETE /api/agents/jobs/{job_id}
```

### 2.6 面试计划管理
```
GET /api/agents/interviews?candidate_id=xxx
```

### 2.7 重复检测
```
GET /api/agents/candidates/duplicates?email=xxx
GET /api/agents/candidates/duplicates?name=张三
```

### 2.8 仪表盘
```
GET /api/agents/dashboard
```
返回系统统计数据和近期匹配记录。

---

## 三、飞书 Bot 命令

| 命令 | 说明 |
|------|------|
| `/help` | 显示帮助菜单 |
| `/match` | 进入JD匹配模式 |
| `/batch` | 进入批量解析模式 |
| `/done` | 开始批量解析 |
| `/stats` | 系统统计 |
| `/jobs` | 查看活跃岗位 |
| `/candidates` | 最近入库人才 |
| `/search <关键词>` | 搜索人才库 |
| `/feedback` | 提交反馈 |
| 发送文件 | 自动解析简历 |
| 发送图片 | OCR识别简历 |

---

## 四、部署检查清单

### 飞书后台配置
- [ ] 打开 https://open.feishu.cn/app
- [ ] 找到应用 → **事件与回调**
- [ ] 添加事件 `im.message.receive_v1`
- [ ] 请求地址: `http://112.124.3.17:8878/webhook/event`
- [ ] 添加事件 `card.action.trigger` (用于按钮交互)
- [ ] 获取 App ID / App Secret → 填入环境变量

### 服务器环境变量
| 变量 | 说明 | 示例 |
|------|------|------|
| DASHSCOPE_API_KEY | 阿里云通义千问 | sk-xxx |
| DEEPSEEK_API_KEY | DeepSeek API | sk-xxx |
| SILICONFLOW_API_KEY | SiliconFlow API | sk-xxx |
| FEISHU_APP_ID | 飞书应用ID | cli_xxx |
| FEISHU_APP_SECRET | 飞书应用Secret | xxx |
| DB_PATH | 数据库路径 | /opt/recruit-bot/data/sqlite/recruit.db |

### 服务管理
```bash
# 启动
systemctl start recruit-bot
# 查看日志
journalctl -u recruit-bot -f
# 重启
systemctl restart recruit-bot
```

---

## 五、架构概览

```
猎头 (飞书)         REST API 用户
    │                    │
    ▼                    ▼
┌──────────────────────────────┐
│   FastAPI Server (:8878)     │
├──────────────────────────────┤
│  v5 端点              v6 端点│
│  /api/parse           /api/agents/*  │
│  /api/match           24个新端点     │
│  /api/candidates                     │
│  /api/jobs              Agent管道    │
│  /webhook/event      JDParserAgent  │
│  /webhook/card       ResumeAgent    │
│                      MatchAgent     │
│                      OutreachAgent  │
│                      InterviewAgent │
│                      BiasAgent      │
│                      Pipeline编排   │
├──────────────────────────────┤
│  Storage                     │
│  SQLite / ChromaDB / Redis   │
│  候选人 | 岗位 | 匹配 | 面试  │
│  反馈 | 向量搜索             │
└──────────────────────────────┘
```

---

## 六、测试

```bash
# 运行所有测试 (186个)
cd /opt/recruit-bot
python3 -m unittest tests.test_agents -v
python3 tests/test_core.py

# 检查 API 健康状态
curl http://112.124.3.17:8878/health
curl http://112.124.3.17:8878/api/agents/status
```
