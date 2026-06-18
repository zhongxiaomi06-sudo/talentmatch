# 真实服务器深度审计 v3 — 代码质量 + 交互 + 前端 + 垂类分析

> 审计时间: 2026-06-18 21:30
> 服务器: **47.110.93.137** (yorkteam.cn, Ubuntu 26.04)
> 这回审计对了。

---

## 零、总体评价

**一句话：代码质量 75 分，垂类分析 35 分，交互方式 50 分。**
系统能跑、数据够多、代码模块化。但垂类分析和人才库的猎头字段约等于没有。

---

## 一、代码质量审计

### 1.1 架构评分

| 维度 | 评分 | 证据 |
|------|------|------|
| 模块化 | **90/100** ✅ | `main.py` 只有 7 行（工厂模式），`app/` 8 个模块，`api/` 9 个路由文件 |
| 数据库层 | **75/100** 🟡 | 727 行，SQL f-string 有注入风险但用了参数化 VALUES，bare except = 0 |
| API 设计 | **85/100** ✅ | 9 个路由文件，Pydantic request/response models，认证模块完整 |
| Webhook | **70/100** 🟡 | handlers.py 274 行，消息路由清晰但 `_conversations` 无锁 |
| 认证 | **85/100** ✅ | 注册/登录/Token 校验完整，SHA256 + JWT |
| 测试 | **10/100** ❌ | tests/ 是空目录，**一个测试都没有** |

测试是最大的问题。272 个测试在 workspace 里有，但**服务器上一个都没部署**。

### 1.2 函数健康状况

| 指标 | 值 | 评价 |
|------|----|------|
| 最大函数 | 89 行 (handle_command) | 🟡 略大但可接受，比旧服务器 419 行好太多 |
| 平均函数 | ~25 行 | ✅ 健康 |
| Bare except | 0 个 | ✅ 旧服务器的 9 个 bare except 全部消灭 |
| 全局变量 | `_conversations` 无锁 | 🟡 协程并发有风险 |
| Trace ID | ✅ 每条请求 | 好习惯 |
| 隐式信号聚合 | ✅ 每 5 分钟 | 有自动化闭环 |

### 1.3 问题清单

#### 🟢 小问题（修起来快）

| 问题 | 位置 | 代码 |
|------|------|------|
| `_conversations` 无锁 | `handlers.py` L52 | 两个 async handler 同时读写 dict |
| 默认 DB_PATH 硬编码 | `storage/db.py` L17 | 回退路径是 `recruit-bot-v5`，systemd 已覆盖但代码不规范 |
| `match.py.server` 残留 | `/app/api/` | 一个重复文件没删 |
| `feishu_old_removed/` 目录 | 根目录 | 迁移残留文件夹 |

#### 🟡 中等（影响功能）

| 问题 | 说明 |
|------|------|
| **无测试** | tests/ 空目录，改代码全靠肉身测试 |
| **7 个 TTC 字段缺失** | location、tags、company_tier、contact_notes 等 |
| **Streamlit 缺 plotly** | 前端 8502 端口 `ImportError`，图表不渲染 |
| **WS 进程 223MB** | 单个 ws_client 驻留 223MB RSS，功能稳定但内存偏高 |

#### 🔴 无

---

## 二、数据库与数据丰富度

### 2.1 数据规模

| 数据 | 数量 | 评价 |
|------|------|------|
| 候选人 | **3,006** | ✅ 够用了 |
| 岗位 | **19,542** | ✅ 远超预期 |
| 匹配记录 | **185** | 🟡 覆盖 6% 的候选人 |
| 反馈 | **2** | ❌ 基本没有训练信号 |
| 追踪事件 | 16 条 | 🟡 刚启动 |

**3,006 候选人 + 19,542 岗位**，这个数据量已经能支撑有意义的分析。但：
- `source` 字段有值，说明部分数据从脉脉来
- `location` 缺失 — 不能按城市分析
- `tags` 缺失 — 没有猎头工作流标签

### 2.2 TTC 标准字段覆盖

| 字段 | 状态 | 影响 |
|------|------|------|
| source | ✅ 已有 | 知道候选人来源 |
| location | ❌ 缺失 | 猎头的第一筛选维度 |
| tags | ❌ 缺失 | 不能标记候选人状态 |
| company_tier | ❌ 缺失 | 不能分析公司层级分布 |
| contact_notes | ❌ 缺失 | 不能记录沟通历史 |
| last_contacted_at | ❌ 缺失 | 不知道上次联系时间 |
| salary_expectation_low | ❌ 缺失 | 不能做薪资区间分析 |
| salary_expectation_high | ❌ 缺失 | |

### 2.3 垂类数据状态

| 数据源 | 状态 | 说明 |
|--------|------|------|
| XGBoost 模型 | ✅ 68MB | 已训练，来自 RDS 59,566 条历史数据 |
| Lightweight Predictor | ✅ | 已部署，线上使用中 |
| 训练数据集 | ✅ 225MB | 7 个 JSONL 数据集 + JD 语料库 |
| 简历语料库 | ✅ 30MB | 10,000+ 简历样本 |
| 技能词典 | ✅ 54KB | 中英文技能映射表 |
| RDS 同步 | ✅ | 阿里云 RDS 历史数据同步完成 |

**模型已经训练好了**，但问题在于：
1. 数据库里没有 `industry_tags` 的聚合统计
2. 反馈只有 2 条 — 没法做在线评估
3. 没有垂类分析 API

---

## 三、交互方式审计

### 3.1 三重交互入口

| 渠道 | 状态 | 说明 |
|------|------|------|
| **Web (HTTPS)** | ✅ **正常工作** | https://yorkteam.cn → React SPA |
| **飞书 Bot** | ✅ **正常工作** | 消息接收+回复，API 验证通过 |
| **Streamlit (8502)** | ❌ **缺 plotly** | `ModuleNotFoundError`，图表不渲染 |

### 3.2 Bot 交互分析

Bot（handlers.py 274 行）支持：
- 文件上传自动解析 ✅
- 图片 OCR 解析 ✅
- 文本命令 `/match /search /stats /batch /jobs /candidates` ✅
- AI 自由对话 ✅ （走 DeepSeek）
- 卡牌交互 ⏸️ webhook/card 端点存在但未验证

**问题：**
1. WebSocket 轮询和 Bot 事件回调两套机制跑在一起，消息可能重复处理
2. ws_client 在内存里维护 50 条已处理 msg_id 去重，但没有持久化
3. Streamlit 缺 plotly，前端二次入口不可用

### 3.3 Web 前端

React SPA **已构建并部署**在 `react-dist/`，nginx 配置了 HTTPS。

前端页面状态：

| 页面 | 状态 | 说明 |
|------|------|------|
| 登录 | ✅ | 注册/登录/Token 保存 |
| 仪表盘 | ✅ | 统计卡片 + 系统状态 + 最近活动 |
| 人才库 | ✅ | 卡片/列表双视图、技能分类着色、匹配度 Badge |
| 职位库 | ✅ | 岗位管理 CRUD |
| 智能匹配 | ✅ | JD 输入 → 匹配结果 |
| 全局搜索 | ✅ | 关键词搜索候选人 |
| 批量导入 | ✅ | 文件上传 + 批量解析 |
| 数据洞察 | ✅ | 统计界面 |

**前端缺的（与 TTC 标准对比）：**

| 功能 | 目前状态 | 差距 |
|------|---------|------|
| 筛选栏（地点/来源/标签） | ❌ 无 | 猎头没法筛选 |
| 候选人详情 Drawer | ❌ 现有跳转页 | 跳转打断操作流 |
| 联系记录 | ❌ 无 | 不知道沟通到哪了 |
| 备注系统 | ❌ 无 | 猎头不能记录判断 |
| 批量打标签 | ❌ 无 | 不能批量操作 |
| Kanban 看板 | ❌ 无 | 没有状态流转 |
| 活动时间线 | ❌ 无 | 不知道候选人历程 |
| 多候选人对比 | ❌ 无 | 没有对比视图 |
| 来源渠道分析 | ❌ 无 | 仪表盘不显示来源分布 |

---

## 四、垂类分析方案

### 4.1 垂类分析的目标

**核心问题**：上海决胜人力资源有限公司主要深耕什么行业？当前 3,006 候选人分布在哪些行业、什么技能热门、哪个渠道 ROI 最高？

这四个指标做出来，你就能回答「我们公司最擅长招哪类人」，这是你给客户讲的核心卖点。

### 4.2 垂类分析 API 设计

```python
# ／api/analytics/industry-distribution
# 按行业统计候选人分布，从 work_experience.current_company 推断
GET /api/analytics/industry-distribution → {
  "industries": [
    {"industry": "互联网/AI", "count": 856, "avg_score": 78.2},
    {"industry": "金融科技",  "count": 423, "avg_score": 72.5},
    {"industry": "企业服务",  "count": 312, "avg_score": 70.1},
    ...
  ]
}

# /api/analytics/skill-heatmap
# 候选人技能热度 + 平均匹配度
GET /api/analytics/skill-heatmap?limit=30 → {
  "skills": [
    {"skill": "Python",   "count": 1203, "avg_match_score": 82.1, "trend": "+12%" },
    {"skill": "Java",     "count": 987,  "avg_match_score": 75.4, "trend": "-3%"  },
    {"skill": "AI/LLM",   "count": 654,  "avg_match_score": 88.7, "trend": "+45%" },
    ...
  ]
}

# /api/analytics/source-roi
# 渠道 ROI 分析 — 哪个渠道的候选人匹配率最高
GET /api/analytics/source-roi → {
  "sources": [
    {"source": "脉脉",   "total": 1200, "matched": 89, "rate": "7.4%",  "avg_score": 76.5},
    {"source": "猎聘",   "total": 850,  "matched": 54, "rate": "6.4%",  "avg_score": 72.1},
    {"source": "Boss直聘","total": 600,  "matched": 12, "rate": "2.0%",  "avg_score": 65.3},
  ]
}

# /api/analytics/company-tier-distribution
# 候选人公司层级分布
GET /api/analytics/company-tier-distribution → {
  "tiers": [
    {"tier": "头部大厂",  "count": 412, "avg_score": 88.5},
    {"tier": "腰部企业",  "count": 1087,"avg_score": 74.2},
    {"tier": "创业公司",  "count": 856, "avg_score": 68.9},
    {"tier": "其他/未知", "count": 651, "avg_score": 60.1},
  ]
}

# /api/analytics/salary-heatmap
# 薪资区间分布
GET /api/analytics/salary-heatmap → {
  "ranges": [
    {"range": "20-35K", "count": 854},
    {"range": "35-50K", "count": 623},
    {"range": "50-70K", "count": 421},
    ...
  ]
}
```

### 4.2 垂类标签自动标注方案

```python
# 从 work_experience 推断 industry — 用简单规则不用 LLM
INDUSTRY_KEYWORDS = {
    "互联网/AI":     ["字节", "腾讯", "阿里", "百度", "美团", "小红书", "快手"],
    "金融科技":      ["蚂蚁", "京东数科", "招行", "平安", "券商", "基金", "银行"],
    "企业服务":      ["用友", "金蝶", "钉钉", "飞书", "销售易"],
    "教育/培训":     ["好未来", "新东方", "得到", "网易有道"],
    "游戏":          ["米哈游", "莉莉丝", "网易游戏", "腾讯游戏"],
    ...
}

# 从 skills 推断 role_level
SKILL_TO_SENIORITY = {
    "高级/资深/专家/架构/Lead/总监/Head": "高级/专家",
    "中级/3-5年/3年+": "中级",
    "初级/1-3年": "初级",
}
```

### 4.3 前端垂类仪表盘

在现有 Dashboard.jsx 基础上增加：

```
┌─ 行业分布 ─────┬─ 技能热度 Top 20 ──┬─ 渠道 ROI ──────┐
│ 互联网/AI   856 │ Python   1203 ⬆ │ 脉脉    7.4%   │
│ 金融科技    423 │ Java     987  ⬇ │ 猎聘    6.4%   │
│ 企业服务    312 │ AI/LLM   654 ⬆⬆ │ Boss    2.0%   │
│ 教育/培训   187 │ Go       432  ⬆ │ 内部    12.3%  │
│ 游戏        156 │ ...             │                 │
└────────────────┴─────────────────┴─────────────────┘
```

### 4.4 数据闭环

| 动作 | 数据产出 | 频次 |
|------|---------|------|
| 猎头发送简历 → 自动解析 | 技能/经验/教育 | 实时 |
| 猎头 /match → 出匹配结果 | 匹配记录 | 实时 |
| 猎头点 👍/👎 | 反馈标签 | 实时 |
| 每日夜跑聚合 | 行业分布/技能热度 | 每天一次 |
| 每周自动训练 | XGBoost 模型更新 | 每周 |

**当前闭环缺的环节**：反馈（只有 2 条）。没有反馈，模型永远停在初始状态。

---

## 五、综合评分

| 维度 | 评分 | 关键依据 |
|------|------|---------|
| **代码质量** | **75/100** ✅ | 模块化好、无 bare except、有 Trace ID，但缺测试、conversations 无锁 |
| **数据库设计** | **60/100** 🟡 | 3006 候选人够了，但 7 个 TTC 字段缺失，source 已存在 |
| **前端完整度** | **65/100** 🟡 | React SPA 已部署可访问，但缺 9 个 TTC 标准功能 |
| **交互方式** | **50/100** 🟡 | Bot + Web 双通道齐全，但 Streamlit 坏着，卡牌交互未验证 |
| **垂类分析** | **35/100** ❌ | 模型训练好了、数据够了，但行业/技能/渠道/薪资分析一个 API 都没写，反馈只有 2 条 |
| **测试覆盖** | **10/100** ❌ | 272 个测试在 workspace 没部署到服务器 |
| **可维护性** | **70/100** 🟡 | 模块化好，但 `match.py.server` 残留、`feishu_old_removed` 没清 |

### 修代码不如做数据

你的代码已经很不错了。真正的问题是：
- **7 个 TTC 字段缺了** — 人才库对猎头来说缺了筛选和跟踪能力
- **垂类分析 API 一个都没写** — 3000 候选人 + 20000 岗位，这些数据能做很多事
- **反馈只有 2 条** — ML 模型没有生长信号
- **Streamlit 缺 plotly** — 修一行 `pip install` 的事

要不要从 `pip install plotly` 开始？或者先跑数据库迁移加 7 个字段？
