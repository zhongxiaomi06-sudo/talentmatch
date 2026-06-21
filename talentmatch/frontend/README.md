# 猎头简历智能解析系统 · 前端界面

## 启动方式

```bash
cd /Users/ashley/Documents/简历的工作信息/recruit-system
source .venv/bin/activate
streamlit run frontend/app.py --server.port 8502
```

然后打开浏览器访问 http://localhost:8502

## 功能模块

### 📊 仪表盘
- 系统概览：候选人、岗位、匹配数据统计
- 最新候选人/岗位动态
- 阅读行为分析（隐式数据）

### 👥 人才库
- 候选人搜索（姓名/技能/公司）
- 底层数据表格（含 ATS 评分进度条）
- 候选人详情查看 + 隐式浏览跟踪
- ATS 评分分布分析

### 💼 职位库
- 岗位列表 + 搜索筛选
- 岗位详情 + 匹配候选人显示
- 新建岗位表单

### 🎯 智能匹配
- JD→候选人正向匹配
- 候选人→岗位反向匹配

### 🔍 高级搜索
- 跨类型搜索 + 评分/经验筛选

### 📈 数据洞察
- 阅读行为统计（停留时间、浏览次数）
- 每日浏览趋势
- 候选人隐式数据洞察
- 反馈汇总

### 🤖 Bot 模拟器
- 浏览器中直接测试飞书 Bot 对话

## 技术栈

- **前端**: Streamlit 1.58.0
- **后端 API**: FastAPI (47.110.93.137:8878)
- **数据**: SQLite + ChromaDB
- **图表**: Plotly Express

## 架构

```
用户浏览器 → Streamlit(:8502) → 同步 HTTP 请求 → FastAPI(:8878) → SQLite/ChromaDB
                                    ↑
                               猎头飞书 Bot → WebSocket → FastAPI
```
