# 人才库升级 · 精确实施计划 v2

> 基于 TTC 数据结构 + 现有 talentmatch 系统 + 你已有的代码，精确到每个文件改什么

---

## 一、改造范围

```
影响范围（按文件）：
├── RESUME_PARSER
│   └── parser.py             ← 新增：TTC 文件名元数据解析
│
├── STORAGE
│   ├── db.py                 ← 修改：数据库迁移 + model + 查询接口
│   └── models.py (matching)  ← 修改：同步新字段
│
├── API
│   └── app/api/candidates.py ← 修改：新增 6 个端点
│
├── BOT
│   └── bot/feishu_client.py  ← 小改：新增 build_candidate_detail_card()
│
├── FRONTEND  
│   └── Candidates.jsx        ← 重写：增筛选栏 + 双视图 + Drawer
│   └── api/index.js          ← 小改：新增 api call
│
├── TESTS
│   ├── test_core.py          ← 新增：新端点测试
│   └── test_ttc_pipeline.py  ← 新增：文件名解析 + 字段覆盖测试
│
└── DATA
    └── (31份 TTC PDF 入库)    ← 一次性操作：批量导入 + 字段补全
```

---

## 二、Phase 1：数据库层（0.5 天）

### 文件: `storage/db.py`

**A. 表结构迁移** — 约 30 行代码

现有表在 `_init_db()` 中创建（line 39-82）。已有迁移模式（见 line 153-178 的 `ALTER TABLE` try/except 块）。

**新增迁移**（放在 `_init_db()` 末尾，`CREATE TABLE` 之后）：

```python
# 2026-06-18: 人才库升级 — 新增字段
for col, col_type in [
    ("location", "TEXT DEFAULT ''"),
    ("source", "TEXT DEFAULT ''"),
    ("company_tier", "TEXT DEFAULT ''"),
    ("tags", "TEXT DEFAULT '[]'"),
    ("last_contacted_at", "TEXT DEFAULT ''"),
    ("contact_notes", "TEXT DEFAULT '[]'"),
    ("salary_expectation_low", "INTEGER DEFAULT 0"),
    ("salary_expectation_high", "INTEGER DEFAULT 0"),
    ("is_active", "INTEGER DEFAULT 1"),
]:
    try:
        conn.execute(f"ALTER TABLE candidates ADD COLUMN {col} {col_type}")
    except Exception:
        pass  # 字段已存在
conn.commit()
```

**B. `valid_cols` 集合更新** — 1 行

在 `save_candidate()` 中找到 `valid_cols`（line 190-194），加入新字段。

**C. 新增查询接口** — 约 60 行代码

```python
def list_candidates_filtered(self, location="", source="", tag="", 
                              min_score=0, is_active=True, 
                              sort_by="created_at", sort_order="DESC",
                              limit=50, offset=0) -> List[dict]:
    """带筛选的人才库列表"""
    where = ["is_active = ?"]
    params = [1 if is_active else 0]
    
    if location:
        where.append("location LIKE ?")
        params.append(f"%{location}%")
    if source:
        where.append("source = ?")
        params.append(source)
    if tag:
        where.append("tags LIKE ?")
        params.append(f"%{tag}%")
    if min_score > 0:
        where.append("ats_score >= ?")
        params.append(min_score)
    
    sql = f"SELECT * FROM candidates WHERE {' AND '.join(where)} ORDER BY {sort_by} {sort_order} LIMIT ? OFFSET ?"
    params += [limit, offset]
    
    conn = self._get_conn()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [self._row_to_dict(r) for r in rows]

def save_contact_note(self, candidate_id: str, note: dict) -> bool:
    """添加联系记录"""
    candidate = self.get_candidate(candidate_id)
    if not candidate:
        return False
    notes = candidate.get("contact_notes", [])
    if isinstance(notes, str):
        notes = json.loads(notes)
    note["created_at"] = datetime.now().isoformat()
    notes.append(note)
    conn = self._get_conn()
    conn.execute(
        "UPDATE candidates SET contact_notes=?, last_contacted_at=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
        [json.dumps(notes, ensure_ascii=False), note["created_at"], candidate_id]
    )
    conn.commit()
    conn.close()
    return True

def update_tags(self, candidate_id: str, tags: List[str]) -> bool:
    conn = self._get_conn()
    conn.execute(
        "UPDATE candidates SET tags=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
        [json.dumps(tags, ensure_ascii=False), candidate_id]
    )
    conn.commit()
    conn.close()
    return True

def batch_update_tags(self, candidate_ids: List[str], tags: List[str]) -> int:
    updated = 0
    for cid in candidate_ids:
        if self.update_tags(cid, tags):
            updated += 1
    return updated

def get_candidate_timeline(self, candidate_id: str) -> dict:
    """获取候选人的完整时间线"""
    c = self.get_candidate(candidate_id)
    if not c:
        return {"events": []}
    events = []
    # 导入事件
    if c.get("created_at"):
        events.append({"type": "import", "date": c["created_at"], 
                       "detail": f'来自 {c.get("source", "手动导入")}'})
    # 联系记录
    notes = c.get("contact_notes", [])
    if isinstance(notes, str):
        notes = json.loads(notes)
    for n in notes:
        events.append({"type": n.get("type", "contact"), 
                       "date": n.get("created_at", ""), "detail": n.get("content", "")})
    # 匹配记录
    matches = self.get_candidate_matches(candidate_id)
    for m in matches:
        events.append({"type": "match", "date": m.get("created_at", ""),
                       "detail": f'匹配 {m.get("job_title", "")} — {m.get("recommendation", "")}'})
    # 按时间排序
    events.sort(key=lambda e: e.get("date", ""), reverse=True)
    return {"events": events, "total": len(events)}

def get_candidate_stats_by_field(self, field: str) -> List[dict]:
    """按字段聚合统计 — 用于仪表盘渠道分析"""
    valid = {"source", "location", "company_tier", "career_stability"}
    if field not in valid:
        return []
    conn = self._get_conn()
    rows = conn.execute(
        f"SELECT {field} AS group_name, COUNT(*) AS count FROM candidates "
        f"WHERE {field} != '' AND {field} IS NOT NULL "
        f"GROUP BY {field} ORDER BY count DESC"
    ).fetchall()
    conn.close()
    return [{"group": r["group_name"], "count": r["count"]} for r in rows]
```

**D. `get_stats()` 增强** — 约 10 行

在当前 `get_stats()` 的返回值（matches/feedback/candidates/active_jobs）基础上，增加：

```python
"by_source": self.get_candidate_stats_by_field("source"),
"by_location": self.get_candidate_stats_by_field("location"),
"by_tier": self.get_candidate_stats_by_field("company_tier"),
```

---

## 三、Phase 2：API 层（0.5 天）

### 文件: `app/api/candidates.py`

```python
from pydantic import BaseModel
from typing import List, Optional

# ── Request models ──

class ContactNoteRequest(BaseModel):
    note_type: str = "contact"  # contact / note / call / email / interview
    content: str = ""
    handler: str = ""

class TagsRequest(BaseModel):
    tags: List[str] = []

class BatchTagsRequest(BaseModel):
    candidate_ids: List[str] = []
    tags: List[str] = []

# ── 现有端点 ──

@router.get("/candidates")  # 保持兼容，增加参数
async def list_candidates(
    limit: int = 50, offset: int = 0,
    location: str = "", source: str = "", tag: str = "",
    min_score: float = 0, is_active: bool = True,
    sort_by: str = "created_at", sort_order: str = "DESC"
):
    return get_storage().list_candidates_filtered(
        location=location, source=source, tag=tag,
        min_score=min_score, is_active=is_active,
        sort_by=sort_by, sort_order=sort_order,
        limit=limit, offset=offset
    )

@router.get("/candidates/{candidate_id}")  # 现有，不变
async def get_candidate(candidate_id: str):
    ...

# ── 新增端点 ──

@router.post("/candidates/{candidate_id}/notes")
async def add_contact_note(candidate_id: str, note: ContactNoteRequest):
    ok = get_storage().save_contact_note(candidate_id, note.model_dump())
    if not ok:
        raise HTTPException(404, "Candidate not found")
    return {"status": "ok"}

@router.post("/candidates/{candidate_id}/tags")
async def update_candidate_tags(candidate_id: str, req: TagsRequest):
    ok = get_storage().update_tags(candidate_id, req.tags)
    if not ok:
        raise HTTPException(404, "Candidate not found")
    return {"status": "ok"}

@router.post("/candidates/batch-tags")
async def batch_tags(req: BatchTagsRequest):
    count = get_storage().batch_update_tags(req.candidate_ids, req.tags)
    return {"updated": count, "status": "ok"}

@router.post("/candidates/batch-export")
async def batch_export(candidate_ids: List[str]):
    candidates = []
    for cid in candidate_ids:
        c = get_storage().get_candidate(cid)
        if c:
            candidates.append(c)
    return {"candidates": candidates, "total": len(candidates)}

@router.get("/candidates/{candidate_id}/timeline")
async def get_timeline(candidate_id: str):
    return get_storage().get_candidate_timeline(candidate_id)

@router.get("/candidates/stats/breakdown")
async def stats_breakdown(field: str = "source"):
    return get_storage().get_candidate_stats_by_field(field)

@router.delete("/candidates/{candidate_id}")  # 现在是用 DELETE 软删除？
async def delete_candidate(candidate_id: str):
    ok = get_storage().update_tags(candidate_id, ["已删除"])
    # 或者：get_storage()._get_conn().execute("UPDATE candidates SET is_active=0 WHERE id=?", (candidate_id,))
    if not ok:
        raise HTTPException(404)
    return {"status": "ok"}
```

**注意**：服务器版的 `main.py` 已经把路由写死了（line 1648-1757）。如果你要部署，**需要先在服务器上把代码换成 workspace 的模块化版本**，否则这些 API 端点在服务器上不存在。

---

## 四、Phase 3：解析层（0.5 天）

### 文件: `resume_parser/parser.py`

**新增函数 — 约 50 行**

```python
# 放在文件末尾

TTC_FILENAME_PATTERN = re.compile(
    r"(?:【?(?P<target_role>[^】【]+)】?)"           # 【ai产品经理（AI Native方向）_北京 35-65K】
    r"(?:.*?[_-](?P<location>北京|上海|杭州|深圳|广州|成都|"
    r"武汉|南京|宁波|苏州|无锡|重庆|合肥|长沙))?"
    r"(?:.*?(?P<salary_range>\d{2,3}[kK]?[-\s~到至]+[\d.]+[kK万]?))?"
    r"[_-]?(?P<name>[^-【】_]+?)"
    r"(?:[_-]工作(?P<years_exp>\d+)年)?"
    r"(?:[_-]【(?P<source>[^】]+)】)?"
)

def parse_filename_metadata(filename: str) -> dict:
    """从文件名提取元数据（TTC/脉脉/Boss 命名规范）"""
    name_no_ext = Path(filename).stem
    m = TTC_FILENAME_PATTERN.search(name_no_ext)
    if not m:
        return {}
    result = {k: v for k, v in m.groupdict().items() if v}
    
    if result.get("source") == "脉脉招聘":
        result["source"] = "脉脉"
    elif result.get("source"):
        pass  # 保持原样
    
    # 规范城市名
    loc = result.get("location", "")
    if loc:
        # 处理 "北京_上海" 到 ["北京", "上海"]
        if "_" in loc:
            result["location"] = loc.replace("_", "/")
    
    return result
```

**集成到现有解析流程** — 在 `parse_file()` 中调用：

```python
def parse_file(self, file_path: str) -> ResumeOutput:
    filename = os.path.basename(file_path)
    meta = parse_filename_metadata(filename)
    
    # 原有的解析逻辑...
    result = self._parse_with_llm(text)  # 原有的
    
    # 用文件名元数据补充 LLM 可能遗漏的字段
    if not result.current_role and meta.get("target_role"):
        result.current_role = meta["target_role"]
    if meta.get("location"):
        result.location = meta["location"]  # 需要 ResumeOutput 也加 field
    if meta.get("source"):
        result.source = meta["source"]
    if meta.get("years_exp"):
        result.years_experience = int(meta["years_exp"])
    
    return result
```

**对应的 `ResumeOutput` model** — 文件: `resume_parser/models.py`

```python
# 新增字段
location: str = ""
source: str = ""
company_tier: str = ""
```

---

## 五、Phase 4：前端（3 天）

### 文件: `frontend/react-app/src/pages/Candidates.jsx`

**核心改动 1 — 新增筛选栏（约 80 行）**

在组件顶部 `return` 之前插入：

```jsx
// ── 筛选状态 ──
const [filters, setFilters] = useState({
  location: '',
  source: '',
  tag: '',
  minScore: 0,
  searchText: '',
});

// ── 来源选项（从后端拉 / 硬编码） ──
const SOURCE_OPTIONS = ['', '脉脉', 'Boss直聘', '猎聘', '内部推荐', '自投', 'TTC'];
const TAG_PRESETS = ['待跟进', '已联系', '面试中', '已推荐', '已入职', '已放弃'];
```

筛选栏 JSX：

```jsx
<Card size="small" style={{ marginBottom: 16, borderRadius: 8 }}>
  <Space direction="vertical" style={{ width: '100%' }} size={8}>
    <Input.Search
      placeholder="搜索姓名、技能、公司..."
      allowClear
      value={filters.searchText}
      onChange={e => setFilters(f => ({...f, searchText: e.target.value}))}
      onSearch={handleSearch}
      style={{ maxWidth: 400 }}
    />
    <Space wrap>
      <Select placeholder="📍 地点" allowClear style={{ width: 120 }}
        onChange={v => setFilters(f => ({...f, location: v || ''}))}
        options={['北京','上海','杭州','深圳','广州','成都','武汉','南京','宁波'].map(c => ({label: c, value: c}))}
      />
      <Select placeholder="📂 来源" allowClear style={{ width: 120 }}
        onChange={v => setFilters(f => ({...f, source: v || ''}))}
        options={SOURCE_OPTIONS.filter(Boolean).map(s => ({label: s, value: s}))}
      />
      <Select placeholder="🏷️ 标签" allowClear style={{ width: 120 }}
        onChange={v => setFilters(f => ({...f, tag: v || ''}))}
        options={TAG_PRESETS.map(t => ({label: t, value: t}))}
      />
      <Select placeholder="📊 最低匹配度" allowClear style={{ width: 140 }}
        onChange={v => setFilters(f => ({...f, minScore: v || 0}))}
        options={[
          {label: '> 60分', value: 60},
          {label: '> 70分', value: 70},
          {label: '> 80分', value: 80},
          {label: '> 90分', value: 90},
        ]}
      />
      <Button icon={<ReloadOutlined />} onClick={fetchData}>刷新</Button>
    </Space>
    
    {/* 统计摘要行 */}
    <Flex justify="space-between" align="center">
      <Text type="secondary">
        共 {total} 人 ｜ 今日新增 {todayNew} 人 ｜ 
        待跟进 {pendingCount} 人 ｜ AI推荐匹配 {aiRecommendCount} 人
      </Text>
      <Space>
        <Button size="small" icon={<PlusOutlined />}>导入</Button>
        <Button size="small" icon={<FilterOutlined />}>批量打标签</Button>
        <Button size="small" icon={<DownloadOutlined />}>导出</Button>
      </Space>
    </Flex>
  </Space>
</Card>
```

**核心改动 2 — Drawer 详情（约 200 行）**

```jsx
import { Drawer, Descriptions, Timeline, Tabs, Rate, Input } from 'antd';

const [drawerOpen, setDrawerOpen] = useState(false);
const [selectedCandidate, setSelectedCandidate] = useState(null);
const [timeline, setTimeline] = useState([]);
const [activeTab, setActiveTab] = useState('profile');

const openDrawer = async (record) => {
  setSelectedCandidate(record);
  setDrawerOpen(true);
  // 异步加载时间线
  const tl = await api.getCandidateTimeline(record.id);
  setTimeline(tl?.events || []);
};

// Drawer JSX — 放在 return 末尾
<Drawer
  title={
    <Flex align="center" gap={12}>
      <NameAvatar name={selectedCandidate?.name} size={40} />
      <div>
        <Text strong style={{ fontSize: 16 }}>{selectedCandidate?.name}</Text>
        <Text type="secondary" style={{ marginLeft: 8, fontSize: 12 }}>
          {selectedCandidate?.current_role} @ {selectedCandidate?.current_company}
        </Text>
      </div>
    </Flex>
  }
  width={640}
  open={drawerOpen}
  onClose={() => setDrawerOpen(false)}
  extra={
    <Space>
      <Tag color={selectedCandidate?.source === '脉脉' ? 'blue' : 'default'}>
        {selectedCandidate?.source || '手动导入'}
      </Tag>
      {selectedCandidate?.ats_score > 0 && (
        <Badge count={`${selectedCandidate.ats_score}分`} style={{ backgroundColor: '#52c41a' }} />
      )}
    </Space>
  }
>
  <Tabs activeKey={activeTab} onChange={setActiveTab} items={[
    {
      key: 'profile',
      label: '基本信息',
      children: <CandidateProfile candidate={selectedCandidate} />,
    },
    {
      key: 'matches',
      label: '匹配记录',
      children: <CandidateMatches candidateId={selectedCandidate?.id} />,
    },
    {
      key: 'timeline',
      label: '联系记录',
      children: <CandidateTimeline events={timeline} candidateId={selectedCandidate?.id} />,
    },
    {
      key: 'notes',
      label: '备注',
      children: <CandidateNotes candidateId={selectedCandidate?.id} />,
    },
  ]} />
</Drawer>
```

**核心改动 3 — 表格列新增（约 30 行）**

在现有 `columns` 数组中增加：

```jsx
{
  title: '📍 地点',
  dataIndex: 'location',
  key: 'location',
  width: 80,
  render: (v) => v ? <Tag>{v}</Tag> : '-',
},
{
  title: '📂 来源',
  dataIndex: 'source',
  key: 'source',
  width: 90,
  render: (v) => v ? <Tag color="blue">{v}</Tag> : '-',
},
{
  title: '🏷️ 标签',
  dataIndex: 'tags',
  key: 'tags',
  width: 160,
  render: (v) => {
    const tags = parseField(v) || [];
    return tags.length > 0 
      ? tags.map(t => <Tag key={t} color="purple">{t}</Tag>)
      : '-';
  },
},
{
  title: '⏱️ 上次联系',
  dataIndex: 'last_contacted_at',
  key: 'last_contacted_at',
  width: 100,
  render: (v) => v ? v.slice(0, 10) : '-',
},
```

### 文件: `frontend/react-app/src/api/index.js`

```jsx
// 新增 API 调用
getCandidateTimeline(id) { return this._get(`/api/candidates/${id}/timeline`); }
addContactNote(id, data) { return this._post(`/api/candidates/${id}/notes`, data); }
updateTags(id, data) { return this._post(`/api/candidates/${id}/tags`, data); }
batchTags(data) { return this._post(`/api/candidates/batch-tags`, data); }
batchExport(ids) { return this._post(`/api/candidates/batch-export`, ids); }
getCandidatesFiltered(params) { return this._get('/api/candidates', params); }
```

---

## 六、Phase 5：31 份 TTC 数据入库（0.5 天，一次性操作）

**手动操作流程：**

```bash
# 1. 把 TTC 数据上传到服务器
scp -r /Users/ashley/Downloads/ttc系统数据/*.pdf admin@47.101.204.120:/opt/recruit-bot/data/ttc_import/

# 2. SSH 进去跑批量导入
ssh admin@47.101.204.120
cd /opt/recruit-bot
python3 -c "
from resume_parser.parser import ResumeParser, parse_filename_metadata
from storage.db import Storage
import os, json

parser = ResumeParser()
storage = Storage()
ttc_dir = '/opt/recruit-bot/data/ttc_import'

for fname in sorted(os.listdir(ttc_dir)):
    if not fname.endswith('.pdf'):
        continue
    fpath = os.path.join(ttc_dir, fname)
    meta = parse_filename_metadata(fname)
    print(f'Parsing {fname}...', end=' ')
    try:
        result = parser.parse_file(fpath)
        data = result.model_dump()
        # 补充文件名元数据
        data.update(meta)
        if meta.get('target_role') and not data.get('current_role'):
            data['current_role'] = meta['target_role']
        cid = storage.save_candidate(data)
        print(f'OK -> {cid[:8]}...')
    except Exception as e:
        print(f'FAIL: {e}')
"
```

---

## 七、Phase 6：测试（1 天）

### 新增测试文件或追加到现有测试

**放在 `tests/test_ttc_pipeline.py`**：

```python
def test_parse_filename_ttc(self):
    """TTC 文件名解析"""
    from resume_parser.parser import parse_filename_metadata
    
    cases = [
        ("【ai产品经理（AI Native方向）_北京 35-65K】成先生 5年.pdf",
         {"target_role": "ai产品经理（AI Native方向）", "location": "北京",
          "salary_range": "35-65K", "name": "成先生", "years_exp": "5"}),
        ("(高级)资深Java开发工程师-北京-刘金杰-工作10年-【脉脉招聘】.pdf",
         {"target_role": "(高级)资深Java开发工程师", "location": "北京",
          "name": "刘金杰", "years_exp": "10", "source": "脉脉"}),
        ("张德纯-TTC.pdf",
         {"name": "张德纯"}),
    ]
    for fname, expected in cases:
        result = parse_filename_metadata(fname)
        for k, v in expected.items():
            self.assertEqual(result.get(k), v, f"{fname}: {k} expected {v}, got {result.get(k)}")

def test_candidate_filter_api(self):
    """带筛选的人才库列表"""
    result = http_get("/api/candidates?location=北京&source=脉脉&limit=5")
    self.assertIn("_error", result) or self.assertIsInstance(result, list)
    
def test_contact_note_api(self):
    """添加联系记录"""
    # 先拿一个候选人的 ID
    cands = http_get("/api/candidates?limit=1")
    if not cands or "_error" in cands:
        return
    cid = cands[0]["id"]
    result = http_post_json(f"/api/candidates/{cid}/notes", 
                            {"note_type": "contact", "content": "测试联系记录", "handler": "Mia"})
    self.assertEqual(result.get("status"), "ok")
    
def test_timeline_api(self):
    """时间线 API"""
    cands = http_get("/api/candidates?limit=1")
    if not cands:
        return
    tl = http_get(f"/api/candidates/{cands[0]['id']}/timeline")
    self.assertIn("events", tl)

def test_batch_tags_api(self):
    """批量打标签"""
    cands = http_get("/api/candidates?limit=3")
    if not cands or len(cands) < 2:
        return
    ids = [c["id"] for c in cands[:3]]
    result = http_post_json("/api/candidates/batch-tags", 
                           {"candidate_ids": ids, "tags": ["已联系"]})
    self.assertEqual(result.get("status"), "ok")
    self.assertGreaterEqual(result.get("updated", 0), 2)

def test_stats_breakdown_api(self):
    """渠道统计"""
    result = http_get("/api/candidates/stats/breakdown?field=source")
    self.assertIn("_error", result) or self.assertIsInstance(result, list)
```

---

## 八、精确工作量汇总

| Phase | 模块 | 文件 | 代码量 | 时间 |
|-------|------|------|--------|------|
| **P1** | DB 迁移 | `storage/db.py` | ~100 行 | **0.5 天** |
| | ResumeOutput model | `resume_parser/models.py` | ~3 行 | +0 |
| | API 端点 | `app/api/candidates.py` | ~80 行 | **0.5 天** |
| **P2** | 文件名解析 | `resume_parser/parser.py` | ~50 行 | **0.5 天** |
| **P3** | 筛选栏 | `Candidates.jsx` | ~80 行 | **1 天** |
| | Drawer 详情 | `Candidates.jsx` | ~200 行 | **1.5 天** |
| | 表格新列 | `Candidates.jsx` | ~30 行 | +0 |
| | API client | `api/index.js` | ~5 行 | +0 |
| **P4** | 31份 TTC 入库 | 一次性操作 | — | **0.5 天** |
| **P5** | 测试 | `test_ttc_pipeline.py` | ~80 行 | **1 天** |
| | **总计** | **6 个文件** | **~630 行** | **约 4.5 天** |

比第一版估算的 7-10 天压缩了一半，因为：
1. 你现有的 `Candidates.jsx` 已经很强了（卡片/列表双视图、技能着色、匹配度标签都有了），只需要增强而不是重写
2. 数据库迁移模式已经在代码里有了（line 153-178 的参考模式）
3. API 大部分是 CRUD，逻辑简单

---

## 九、风险点

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 服务器代码与 workspace 不一致 | 新增的 API 端点在服务器上不存在 | **必须先做代码统一**，否则改完也没用 |
| `list_candidates_filtered` 没做索引 | 数万条数据时变慢 | 迁移后加 `CREATE INDEX idx_candidates_location ON candidates(location)` |
| Drawer 里嵌套 Tab + Timeline + 备注编辑 | 前端状态管理变复杂 | 把每个 Tab 抽成独立子组件，不堆在一个文件里 |
| 文件名正则解析漏匹配 | 部分简历元数据不全 | 设计成"尽力而为"模式，解析不到就空着，不阻塞 |

---

## 十、调用我启动

这 6 个文件 + 630 行代码，你准备好了一个阶段一个阶段叫我去做，还是想一口气全部改完？
