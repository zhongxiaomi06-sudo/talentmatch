# 人才库设计方案 — 基于 TTC 标准 + 猎头工作流

> 本方案结合 TTC 人才数据库的字段标准、GitHub 上优秀的 ATS 前端实践、
> 以及你现有 talentmatch 系统的匹配引擎能力，输出一个可落地的升级方案。

---

## 一、TTC 人才库的数据模型还原

从 31 份 TTC 简历文件的实际内容，可以还原出 TTC 系统的数据结构：

### 文件命名协议的隐含字段

```
[职位]_[地点]_[薪资]_[姓名]_[工龄]_[来源]
(高级)资深Java开发工程师-北京-刘金杰-工作10年-【脉脉招聘】
【ai产品经理（AI Native方向）_北京 35-65K】成先生 5年     ← 薪资在括弧里
张德纯-TTC                                                    ← 内部标签
```

**TTC 隐式携带的数据维度：**

| 字段 | 来源 | 示例值 |
|------|------|--------|
| `target_role` | 文件名 | 高级资深Java开发工程师 |
| `location` | 文件名 | 北京、上海、杭州 |
| `salary_range` | 文件名/正文 | 35-65K |
| `name` | 文件名/正文 | 张德纯 |
| `years_exp` | 文件名/正文 | 10年 |
| `source` | 文件名/正文 | 脉脉招聘、猎聘、内部 |
| `phone` | 正文 | 18610240504 |
| `email` | 正文 | zhangdaren7@gmail.com |
| `summary_headline` | 正文第一段 | "从C端增长到toB商业化都深耕有结果" |
| `education` | 正文 | 华中科技大学 2014届 本科 |
| `work_history` | 正文 | 贝壳找房 2023.10-今… |
| `project_detail` | 正文 | 多段结构化项目描述 |
| `tech_stack` | 正文 | Python, LLM, AIGC, Agent |
| `achievement_data` | 正文 | "贡献商机1160个/天" |

### TTC 与现有 talentmatch 数据库的字段映射

```
TTC 字段                    talentmatch 字段          状态
─────────────────────────────────────────────────
name                     → candidate.name           ✅ 已有
phone                    → candidate.phone          ✅ 已有
email                    → candidate.email          ✅ 已有
skills/tech_stack        → candidate.skills (JSON)   ✅ 已有
education                → candidate.education      ✅ 已有
work_experience          → candidate.work_experience ✅ 已有
summary_headline         → candidate.summary        ✅ 已有
target_role              → candidate.current_role   ✅ 但常空
location                 → 无对应字段               ❌ 缺失
salary_range/expected    → candidate.salary_expected ✅ 已有
years_exp               → candidate.years_experience ✅ 已有
source/channel           → 无对应字段               ❌ 缺失
achievement_data          → candidate.highlights    ✅ 已有但来自LLM
company_tier              → 无对应字段               ❌ 缺失
career_stability          → candidate.career_stability ✅ 已有
industry_tags             → candidate.industry_tags  ✅ 已有
tags/labels              → 无对应字段               ❌ 缺失
last_contacted           → 无对应字段               ❌ 缺失
contact_history          → 无对应字段               ❌ 缺失
```

**关键问题：你缺失了 5 个在猎头日常工作中最常用的字段：**
- `location` — 猎头筛选的第一维度
- `source/channel` — 候选人从哪里来的，决定佣金结构和走什么流程
- `company_tier` — 公司层级的判断
- `tags/labels` — 猎头手动打的标签（试过/联系过/已推荐/已入职）
- `contact_history` — 沟通记录

---

## 二、GitHub 上值得参考的 ATS/人才库前端实践

### 1. TalentFlow Pro (React + TypeScript + Supabase)
⭐ 最相关的参考，纯前端开源的 ATS

**值得抄的功能：**
- **Kanban 看板** — 5 列工作流（New → Screening → Interview → Offer → Hired）
- **打分卡系统** — 5 维评分（技术能力/沟通/文化适应/经验/领导力），1-5 星，自动计算总分
- **活动时间线** — 候选人的所有操作记录（联系/面试/备注）
- **Skills tags** — 技能作为可编辑标签，支持 inline 增删
- **Notes/备注** — 每位候选人的自由文本备注

### 2. 行业内共识的最佳功能组织

从多个招聘 CRM 系统（Teamtailor、Greenhouse、Lever）前端设计中提炼的模式：

```
人才库页面 = 三级结构:

Level 1 — 列表视图 (默认)
  ┌─ 顶部筛选栏：关键词搜索 + 地点筛 + 技能筛 + 标签筛 + 来源筛
  ├─ 统计摘要行：「共 1283 人｜今日新增 7 人｜AI匹配推荐 12 人」
  ├─ 表格列表：头像｜姓名｜当前职位｜公司｜工龄｜地点｜匹配度｜标签｜上次联系时间｜操作
  └─ 底部：分页 + 批量操作

Level 2 — 候选人卡片/详情页
  ┌─ 左侧：头像 + 姓名 + 联系方式 + 来源 + 标签
  ├─ 中间主体：
  │   ├─ Tab 1: 基本资料（技能/经验/教育/项目）
  │   ├─ Tab 2: 匹配记录（与哪些岗位匹配过、评分、推荐历史）
  │   ├─ Tab 3: 联系记录（飞书对话/电话/邮件时间线）
  │   └─ Tab 4: 备注（内部备注/打分）
  └─ 右侧边栏：AI 匹配建议 + 相似候选人推荐

Level 3 — 编辑/操作
  弹出 Modal 或 Drawer，支持编辑字段、打标签、调整匹配度
```

---

## 三、综合方案

### 3.1 人才库数据结构升级

在现有 `candidates` 表基础上增加字段：

```python
# 新增字段（数据库迁移 + Pydantic model 同步）
新增字段:
  location: str = ""              # 所在地/意向城市
  source: str = ""                # 来源渠道 (脉脉/Boss/猎聘/内部推荐/自投)
  company_tier: str = ""          # 公司层级 (头部/腰部/创业/其他)
  tags: List[str] = []            # 猎头标签 (已联系/待跟进/已推荐/面试中/已入职/放弃)
  last_contacted_at: str = ""     # 上次联系时间 ISO
  contact_notes: List[dict] = []  # 联系记录 [{date, type, content, handler}]
  salary_expectation_low: int = 0  # 期望薪资下限
  salary_expectation_high: int = 0 # 期望薪资上限
  is_active: bool = True           # 候选人是否还在活跃状态
```

### 3.2 页面 UI 设计方案

以你现在已有的 Candidates.jsx（已经很强了，有列表/卡片双视图、技能着色、匹配度标签）为基础，增加以下功能：

#### A. 顶部操作栏（新增）

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  🔍 [  搜索姓名/技能/公司...      ]  📍 [北京 ▼]  🏷️ [标签 ▼]  📂 [来源 ▼]│
│  ┌─────────────────────────────────────────────────────────────────┐        │
│  │ 共 71 人 ｜ 今日新增 0 人 ｜ 待跟进 12 人 ｜ AI推荐匹配 5 人    │        │
│  │ [📥 导入] [🏷️ 批量打标签] [📤 导出] [🗑️ 批量删除]            │        │
│  └─────────────────────────────────────────────────────────────────┘        │
│  [视图切换: ☰ 列表 ■ 卡片]  [排序: 匹配度 ▼]                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### B. 列表视图（增强现有）

在现有基础上增加列：

| 列 | 内容 | 作用 |
|----|------|------|
| 头像+姓名 | NameCell 组件（已有） | 快速识别 |
| 当前职位 | `current_role` | 专业判断 |
| 工龄+地点 | `years_exp` · `📍 北京` | 筛选（新增） |
| 匹配度 | 带颜色 Badge（已有） | 一眼判断 |
| 技能 | 前 3-5 个 Tag | 技术判断 |
| 来源 | 渠道图标/标签 | 渠道分析 |
| 标签 | 状态标签（已有） | 工作流 |
| 操作 | 查看/编辑/匹配/删除 | 快捷操作 |

#### C. 候选人详情弹窗（新增）

点击候选人打开 Drawer（从右侧滑出的详细面板）：

```
┌──────────────────────────────────────────────────────────┐
│ ← 返回列表                                                 │
│                                                          │
│ 👤 张德纯                           🏷️ [已联系] [待推荐]   │
│ 产品高级总监 @ 贝壳找房                                    │
│ 📍 北京 · 10年 · 📧 x@xx.com · 📞 186xxx                  │
│ 来源: 【脉脉招聘】  公司层级: ⭐ 头部                       │
│                                                          │
│ ┌─ Tab: 基本信息 ───────────────────────────────┐         │
│ │ 技能: [Python] [LLM] [AIGC] [Agent] [产品]     │         │
│ │ 经验: 贝壳找房 2023.10-今 (AI+业务产品经理)      │         │
│ │       小帮规划 2019.10-2023.8 (用增+ToB PM)     │         │
│ │ 教育: 华中科技大学 2014届 本科                   │         │
│ │ 亮点: "从0到1搭建家装设计师AI Agent"              │         │
│ │       "贡献 GMV 增量 545万"                     │         │
│ └────────────────────────────────────────────────┘         │
│                                                          │
│ ┌─ Tab: 匹配记录 ───────────────────────────────┐         │
│ │ AI后端工程师·45-65K          92%  ⭐ 强推      │         │
│ │ AI产品经理·50-70K            85%  ✅ 推荐       │         │
│ │ 产品总监·80-100K             42%  ❌ 不推荐      │         │
│ │ [发起匹配]                                        │         │
│ └────────────────────────────────────────────────┘         │
│                                                          │
│ ┌─ Tab: 联系记录 ───────────────────────────────┐         │
│ │ 📅 2026-06-15 飞书 发送了岗位A的JD → 已读      │         │
│ │ 📅 2026-06-10 电话 沟通意向 → 考虑机会          │         │
│ │ 📅 2026-06-01 导入 来源脉脉                     │         │
│ │ [📝 添加联系记录] [📞 联系候选人]               │         │
│ └────────────────────────────────────────────────┘         │
│                                                          │
│ ┌─ Tab: 备注 ───────────────────────────────────┐         │
│ │ 📝 2026-06-15 Mia: "这个人选能力强，但薪资要   │         │
│ │   求较高，适合高管岗位"                        │         │
│ │ [➕ 添加备注]                                    │         │
│ └────────────────────────────────────────────────┘         │
│                                                          │
│ [📋 查看简历] [🎯 匹配岗位] [💬 飞书联系] [📥 导出PDF]     │
└──────────────────────────────────────────────────────────┘
```

#### D. Kanban 看板视图（新增—参考 TalentFlow Pro）

在候选人列表页增加看板模式切换：

```
┌─ 新候选人 ──┬─ 已联系 ───┬─ 面试中 ──┬─ 已推荐 ─┬─ 已入职/放弃 ┐
│             │            │           │          │              │
│ 张三        │ 李四       │ 王五      │ 赵六     │ 钱七 (已入职) │
│ AI工程师    │ Java后端   │ 产品总监  │ 前端开发  │              │
│ 92%匹配     │ 85%匹配    │ 78%匹配   │ 82%匹配   │ 周八 (放弃)   │
│ [拖动]      │ [拖动]     │ [拖动]    │ [拖动]    │              │
│             │            │           │          │              │
└─────────────┴────────────┴───────────┴──────────┴──────────────┘
```

猎头可以直接把候选人从一个阶段拖到另一个阶段，这个操作同时更新 `tags` 字段和 `contact_history`。

### 3.3 后端 API 升级

```python
# 新增端点
GET  /api/candidates/stats?group_by=source|location|stage|match_score
# 返回: [{group: "脉脉", count: 34, avg_score: 0.72}, ...]

GET  /api/candidates/batch?ids=id1,id2,id3&fields=name,role,score
# 批量获取，用于导出和多选操作

POST /api/candidates/{id}/notes     # 添加备注
POST /api/candidates/{id}/contact   # 记录联系
POST /api/candidates/{id}/tags      # 更新标签
POST /api/candidates/{id}/stage     # 更新阶段 (Kanban)

GET  /api/candidates/{id}/timeline  # 获取活动时间线
# 返回: [{type: "import", date: "...", detail: "..."}, ...]

POST /api/candidates/batch-tags     # 批量打标签
POST /api/candidates/batch-export   # 批量导出
```

### 3.4 数据库迁移

```sql
ALTER TABLE candidates ADD COLUMN location TEXT DEFAULT '';
ALTER TABLE candidates ADD COLUMN source TEXT DEFAULT '';
ALTER TABLE candidates ADD COLUMN company_tier TEXT DEFAULT '';
ALTER TABLE candidates ADD COLUMN tags TEXT DEFAULT '[]';
ALTER TABLE candidates ADD COLUMN last_contacted_at TEXT DEFAULT '';
ALTER TABLE candidates ADD COLUMN contact_notes TEXT DEFAULT '[]';
ALTER TABLE candidates ADD COLUMN salary_expectation_low INTEGER DEFAULT 0;
ALTER TABLE candidates ADD COLUMN salary_expectation_high INTEGER DEFAULT 0;
ALTER TABLE candidates ADD COLUMN is_active INTEGER DEFAULT 1;
```

### 3.5 从 TTC 数据自动补全字段

每次导入 TTC PDF 时，从文件名解析元数据：

```python
import re

TTC_FILENAME_PATTERN = re.compile(
    r"【?(?P<target_role>[^】]+)】?"
    r"(?:.*?(?P<location>北京|上海|杭州|深圳|广州|成都|武汉|南京|宁波))?"
    r"(?:.*?(?P<salary_range>\d{2,3}-\d{2,3}K))?"
    r"-?(?P<name>[^-【】]+?)"
    r"(?:-工作(?P<years_exp>\d+)年)?"
    r"(?:-【(?P<source>[^】]+)】)?"
)
```

---

## 四、实施优先级

### P0 — 必须做（直接影响猎头使用）
1. **数据库迁移：增加 location / source / tags / contact_notes 字段**
2. **候选人详情 Drawer：代替当前跳转页，减少操作跳转**
3. **筛选栏：地点 + 来源 + 标签 筛选**

### P1 — 重要
4. **联系记录：猎头在详情页记录每次沟通的时间和内容**
5. **批量打标签：在列表页勾选多个候选人，统一操作**
6. **从 TTC 文件名解析元数据：自动填充 source / location / salary**

### P2 — 锦上添花
7. **Kanban 看板视图：拖拽式工作流管理**
8. **候选人时间线：所有操作的完整记录**
9. **来源渠道分析：仪表盘增加渠道统计**

---

## 五、与现有系统的关系

```
talentmatch 现有结构               → 新增/变更
─────────────────────────────────────────────────
现有的 Candidates.jsx (卡片/列表)   → 增加筛选栏 + Drawer 详情
现有的 api/candidates API          → 新增 notes / contact / tags / timeline 端点
现有的 storage/db.py               → 数据库迁移 + model 更新
现有的 resume_parser/parser.py     → 文件名元数据解析增强
现有的 tests/test_ttc_pipeline.py  → 更新测试覆盖新字段
现有的 Layout.jsx                  → 不变（侧边栏已经够用）
现有的 Dashboard.jsx               → 增加来源渠道卡片
```

---

## 六、落地估算

| 模块 | 前端工作量 | 后端工作量 | 测试工作量 | 总工作量 |
|------|-----------|-----------|-----------|---------|
| 数据库迁移 + model | 0 | 0.5天 | 0.5天 | 1天 |
| 筛选栏 + 搜索增强 | 1天 | 0.5天 | 0.5天 | 2天 |
| 候选人详情 Drawer | 2天 | 0.5天 | 0.5天 | 3天 |
| 联系记录 + 备注 | 1天 | 1天 | 1天 | 3天 |
| 批量操作 | 1天 | 0.5天 | 0.5天 | 2天 |
| Kanban 看板 | 2天 | 0.5天 | 1天 | 3.5天 |
| TTC 元数据解析 | 0 | 0.5天 | 0.5天 | 1天 |

**总计：约 7-10 个工作日，全栈一人完成。**

其中 Drawer 详情 + 筛选栏是投入产出比最高的两个模块，做完了你现有的人才库就能直接拿来给猎头用了。
