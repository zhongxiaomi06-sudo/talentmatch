#!/usr/bin/env python3
"""
猎头简历智能解析系统 · Streamlit Frontend v1
独立搜索/匹配界面 + 底层数据表格 + 实时搜索 + 隐式反馈追踪
"""
import streamlit as st
import os
import httpx
import pandas as pd
import json
import time
from datetime import datetime
from pathlib import Path

st.set_page_config(
    page_title="TalentMatch · 猎头智能匹配系统",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .stApp { background-color: #f8f9fa; }
    div[data-testid="stMetricValue"] { font-size: 1.8rem; }
    .stButton button[kind="primary"] {
        background: linear-gradient(135deg, #1a73e8, #0d47a1);
        border: none;
    }
    div.stTabs [data-baseweb="tab"] { 
        padding: 8px 20px;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)

# API_BASE — 可在下方修改为你的后端地址
API_BASE = os.environ.get("API_BASE", "https://yorkteam.cn")
TIMEOUT = httpx.Timeout(15.0)

def api_get(path, params=None):
    """Sync HTTP GET to backend."""
    url = f"{API_BASE}{path}"
    try:
        with httpx.Client(timeout=TIMEOUT) as c:
            r = c.get(url, params=params)
            if r.status_code == 200:
                return r.json()
            return {"error": r.text}
    except Exception as e:
        return {"error": str(e)}

def api_post(path, data=None, files=None):
    """Sync HTTP POST to backend."""
    url = f"{API_BASE}{path}"
    try:
        with httpx.Client(timeout=TIMEOUT) as c:
            if files:
                r = c.post(url, files=files)
            else:
                r = c.post(url, json=data)
            if r.status_code == 200:
                return r.json()
            return {"error": r.text}
    except Exception as e:
        return {"error": str(e)}


# ── Sidebar ──
with st.sidebar:
    st.markdown("# 🎯 猎头系统")
    st.caption("v6.0 · 简历智能解析")
    
    h = api_get("/health")
    if isinstance(h, dict) and h.get("status") == "ok":
        st.success("🟢 服务运行中")
        stats = h.get("stats", {})
        if isinstance(stats, dict):
            st.caption(f"候选人: {stats.get('candidates',0)} | 岗位: {stats.get('active_jobs', stats.get('jobs',0))} | 匹配: {stats.get('matches',0)}")
    else:
        st.error("🔴 无法连接后端")
    
    st.divider()
    
    pages = {
        "📊 仪表盘": "dashboard",
        "👥 人才库": "talent",
        "💼 职位库": "jobs",
        "🎯 智能匹配": "matching",
        "🔍 高级搜索": "search",
        "📈 数据洞察": "insights",
        "🤖 Bot 模拟器": "bot",
    }
    selected = st.radio("导航", list(pages.keys()), label_visibility="collapsed")
    page = pages[selected]
    
    st.divider()
    st.caption("**快速操作**")
    if st.button("📤 上传简历", use_container_width=True):
        st.info("请通过飞书 Bot 上传简历文件")
    
    st.divider()
    st.caption("Mia · 上海决胜人力资源")
    st.caption(f"[{API_BASE}]({API_BASE}/health)")


# ── Pages ──

if page == "dashboard":
    st.title("📊 系统仪表盘")
    
    stats = api_get("/api/stats")
    if isinstance(stats, dict):
        cols = st.columns(5)
        labels = [
            ("候选人总数", stats.get("total_candidates", stats.get("candidates", 0))),
            ("活跃岗位", stats.get("active_jobs", stats.get("jobs", 0))),
            ("匹配记录", stats.get("total_matches", stats.get("matches", 0))),
            ("反馈数", stats.get("total_feedback", 0)),
            ("面试数", stats.get("total_interviews", 0)),
        ]
        for i, (label, val) in enumerate(labels):
            with cols[i]:
                with st.container(border=True):
                    st.metric(label, val)
    
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("最新候选人")
        candidates = api_get("/api/candidates", {"limit": 5})
        if isinstance(candidates, list) and candidates:
            for c in candidates:
                name = c.get("name", "未命名") or "未命名"
                role = c.get("current_role", "") or ""
                company = c.get("current_company", "") or ""
                ats = c.get("ats_score", 0) or 0
                st.markdown(f"- **{name}** — {role} @ {company} (ATS: {ats:.0f})")
        else:
            st.info("暂无候选人")
    
    with col2:
        st.subheader("最新岗位")
        jobs = api_get("/api/jobs", {"limit": 5})
        if isinstance(jobs, list) and jobs:
            for j in jobs:
                st.markdown(f"- **{j.get('title','')}** @ {j.get('company','')} ({j.get('status','')})")
        else:
            st.info("暂无岗位")
    
    # Tracking insights
    st.subheader("👁️ 阅读行为分析")
    tracking = api_get("/api/tracking/stats")
    if isinstance(tracking, dict) and tracking:
        tc = tracking.get("tracking", tracking)
        if isinstance(tc, dict):
            cols = st.columns(3)
            with cols[0]:
                with st.container(border=True):
                    st.metric("总浏览", tc.get("total_views", 0))
            with cols[1]:
                avg = tc.get("avg_dwell_ms", 0)
                dwell = f"{avg/1000:.1f}s" if isinstance(avg, (int, float)) else "N/A"
                with st.container(border=True):
                    st.metric("平均停留", dwell)
            with cols[2]:
                with st.container(border=True):
                    st.metric("高关注(>10s)", tc.get("high_attention", 0))
    else:
        st.info("暂无浏览数据（猎头开始使用后自动收集）")


elif page == "talent":
    st.title("👥 人才库")
    
    search_q = st.text_input("🔍 搜索候选人（姓名、技能、职位、公司）", placeholder="例如：推荐系统 Python 大模型")
    
    tab1, tab2 = st.tabs(["📋 列表", "📊 分析"])
    
    with tab1:
        if search_q:
            candidates = api_get(f"/api/candidates/search/{search_q}")
            if isinstance(candidates, dict) and "error" in candidates:
                candidates = []
        else:
            candidates = api_get("/api/candidates", {"limit": 200}) or []
        
        if not isinstance(candidates, list) or len(candidates) == 0:
            st.info("📭 暂无候选人数据，请通过飞书 Bot 上传简历")
        else:
            st.caption(f"共 {len(candidates)} 个候选人")
            df = pd.DataFrame(candidates)
            
            cols_to_show = ["name", "current_role", "current_company", "years_experience", "ats_score", "skills"]
            cols_exist = [c for c in cols_to_show if c in df.columns]
            
            if cols_exist:
                display_names = {
                    "name": "姓名", "current_role": "职位", "current_company": "公司",
                    "years_experience": "年限", "ats_score": "评分", "skills": "技能"
                }
                df_display = df[cols_exist].rename(columns=display_names)
                df_display.index = df_display.index + 1
                
                st.dataframe(
                    df_display,
                    use_container_width=True,
                    height=400,
                    column_config={
                        "评分": st.column_config.ProgressColumn("评分", min_value=0, max_value=100, format="%.0f"),
                    }
                )
                
                # Detail view
                st.subheader("🔎 候选人详情")
                options = [f"{c.get('name','?') or '?'} — {c.get('current_role','') or ''}" for c in candidates]
                selected = st.selectbox("选择查看", options, index=None, placeholder="点击查看完整信息...")
                if selected:
                    idx = options.index(selected)
                    c = candidates[idx]
                    cid = c.get("id", "")
                    
                    col1, col2 = st.columns([3, 2])
                    with col1:
                        st.markdown(f"### {c.get('name','') or '未命名'}")
                        role = c.get('current_role','') or ''
                        company = c.get('current_company','') or ''
                        st.markdown(f"**{role}** @ {company}" if role and company else role or company or "")
                        st.markdown(f"📧 {c.get('email','—')}  |  📞 {c.get('phone','—')}")
                        
                        if c.get("summary"):
                            st.markdown("**摘要:**")
                            st.info(c["summary"][:500])
                        
                        if c.get("skills"):
                            st.markdown("**技能:**")
                            skills = c["skills"].split(",") if isinstance(c["skills"], str) else c["skills"]
                            for s in skills[:15]:
                                s = s.strip()
                                if s:
                                    st.markdown(f"- `{s}`")
                    
                    with col2:
                        ats = c.get("ats_score", 0) or 0
                        with st.container(border=True):
                            st.metric("ATS 评分", f"{ats:.0f}/100")
                            st.progress(ats/100)
                        
                        exp = c.get("years_experience", 0) or 0
                        with st.container(border=True):
                            st.metric("经验年限", f"{exp}年")
                        
                        if c.get("industry_tags"):
                            st.markdown("**行业标签:**")
                            for t in (c["industry_tags"].split(",") if isinstance(c["industry_tags"], str) else c["industry_tags"]):
                                st.markdown(f"`{t.strip()}`")
                        
                        if c.get("skills_classified"):
                            sc = c["skills_classified"]
                            if isinstance(sc, str):
                                try:
                                    sc = json.loads(sc)
                                except (json.JSONDecodeError, TypeError):
                                    sc = {}
                            if isinstance(sc, dict):
                                st.markdown("**技能分类:**")
                                for cat, skills in sc.items():
                                    if skills:
                                        st.caption(f"*{cat}:* {', '.join(s[:3])}")
    with tab2:
        st.info("📊 ATS 评分分布")
        if isinstance(candidates, list) and candidates:
            scores = [cc.get("ats_score", 0) or 0 for cc in candidates if cc.get("ats_score")]
            if scores:
                import plotly.express as px
                fig = px.histogram(x=scores, nbins=15, title="ATS 分数分布", labels={"x": "评分", "y": "人数"})
                st.plotly_chart(fig, use_container_width=True)


elif page == "jobs":
    st.title("💼 职位库")
    tab1, tab2 = st.tabs(["📋 岗位列表", "➕ 新建岗位"])
    
    with tab1:
        jobs = api_get("/api/jobs", {"limit": 200}) or []
        if not isinstance(jobs, list) or len(jobs) == 0:
            st.info("📭 暂无岗位数据")
        else:
            search = st.text_input("🔍 筛选", placeholder="岗位名、公司...")
            if search:
                jobs = [j for j in jobs if search.lower() in str(j.get("title","")).lower() or search.lower() in str(j.get("company","")).lower()]
            
            st.caption(f"共 {len(jobs)} 个岗位")
            df = pd.DataFrame(jobs)
            cols = ["title", "company", "department", "status", "created_at"]
            if all(c in df.columns for c in cols):
                df_display = df[cols].rename(columns={
                    "title": "岗位", "company": "公司", "department": "部门",
                    "status": "状态", "created_at": "创建时间"
                })
                st.dataframe(df_display, use_container_width=True, height=400)
                
                st.subheader("🔎 岗位详情与匹配")
                options = [f"{j.get('title','?')} @ {j.get('company','')}" for j in jobs]
                selected = st.selectbox("选择岗位", options, index=None, placeholder="点击查看匹配...")
                if selected:
                    idx = options.index(selected)
                    j = jobs[idx]
                    jid = j.get("id", "")
                    
                    col1, col2 = st.columns([3, 2])
                    with col1:
                        st.markdown(f"### {j.get('title','')}")
                        st.markdown(f"**{j.get('company','')}** · {j.get('department','')} · {j.get('location','')}")
                        st.caption(f"类型: {j.get('employment_type','') or '—'} | 经验: {j.get('min_years_experience',0)}-{j.get('max_years_experience',0)}年")
                        
                        if j.get("description"):
                            with st.expander("岗位描述"):
                                st.markdown(j["description"])
                        
                        if j.get("required_skills"):
                            st.markdown("**必备技能:**")
                            for s in (j["required_skills"].split(",") if isinstance(j["required_skills"], str) else j["required_skills"]):
                                st.markdown(f"- `{s.strip()}`")
                        
                        if j.get("hidden_requirements"):
                            with st.expander("隐藏需求（仅猎头可见）"):
                                st.markdown(j["hidden_requirements"])
                    
                    with col2:
                        st.markdown("#### 匹配候选人")
                        matches = api_get(f"/api/jobs/{jid}/matches") or []
                        if isinstance(matches, list) and matches:
                            for m in matches[:10]:
                                score = m.get("overall_score", 0) or 0
                                name = m.get("candidate_name", "?")
                                st.markdown(f"**{score:.0f}** — {name}")
                                st.progress(score/100)
                        else:
                            st.info("暂无匹配结果")
    
    with tab2:
        st.subheader("新建岗位")
        with st.form("new_job_form"):
            col1, col2 = st.columns(2)
            with col1:
                title = st.text_input("岗位名称 *", placeholder="NLP算法工程师")
                company = st.text_input("公司 *", placeholder="字节跳动")
                department = st.text_input("部门", placeholder="AI Lab")
            with col2:
                location = st.text_input("地点", placeholder="上海/北京")
                employment = st.selectbox("类型", ["全职", "兼职", "实习", "合同"])
                education = st.selectbox("学历要求", ["本科", "硕士", "博士", "不限"])
            
            col1, col2 = st.columns(2)
            with col1:
                min_exp = st.number_input("最低经验(年)", 0, 20, 3)
            with col2:
                max_exp = st.number_input("最高经验(年)", 0, 20, 8)
            
            description = st.text_area("岗位描述", height=80)
            required_skills = st.text_input("必备技能（逗号分隔）", placeholder="Python, PyTorch, NLP")
            hidden_req = st.text_area("隐藏需求（仅猎头）", height=60, placeholder="例如：偏好985/211，35岁以下")
            
            submitted = st.form_submit_button("💾 保存岗位", use_container_width=True)
            if submitted and title and company:
                result = api_post("/api/jobs", {
                    "title": title, "company": company, "department": department,
                    "location": location, "employment_type": employment,
                    "min_years_experience": min_exp, "max_years_experience": max_exp,
                    "education": education, "description": description,
                    "required_skills": required_skills, "hidden_requirements": hidden_req,
                    "status": "active", "source": "web",
                })
                if isinstance(result, dict) and result.get("status") == "ok":
                    st.success(f"✅ 创建成功！")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error(f"失败: {result}")
            elif submitted:
                st.warning("请填写岗位名称和公司")


elif page == "matching":
    st.title("🎯 智能匹配中心")
    
    tab1, tab2 = st.tabs(["🤖 一键匹配", "🔄 反向匹配（候选人→岗位）"])
    
    with tab1:
        st.markdown("**JD描述 → 推荐候选人**")
        jd = st.text_area("粘贴岗位描述或关键词", height=100, placeholder="例如：需要3年以上推荐系统经验的高级算法工程师...")
        if st.button("🎯 匹配", use_container_width=True, type="primary") and jd:
            with st.spinner("匹配中..."):
                result = api_post("/api/match", {"query": jd[:500]})
                if isinstance(result, dict):
                    matches = result.get("matches", result.get("results", [result]))
                    if isinstance(matches, list) and matches:
                        st.success(f"找到 {len(matches)} 个匹配")
                        for m in matches[:10]:
                            score = m.get("overall_score", m.get("score", 0)) or 0
                            name = m.get("candidate_name", m.get("name", "?"))
                            skills = m.get("matched_skills", m.get("skills", ""))
                            with st.container(border=True):
                                cols = st.columns([1, 4])
                                with cols[0]:
                                    st.markdown(f"### {score:.0f}")
                                    st.caption("匹配度")
                                with cols[1]:
                                    st.markdown(f"**{name}**")
                                    if skills:
                                        if isinstance(skills, str):
                                            skills = skills.split(",")
                                        st.markdown("✅ " + " ".join([f"`{s.strip()}`" for s in skills[:5]]))
                    else:
                        st.info("未找到匹配候选人")
                else:
                    st.error(f"匹配失败: {result}")
    
    with tab2:
        st.markdown("**候选人 → 推荐最适合的岗位**")
        candidates = api_get("/api/candidates", {"limit": 100}) or []
        if isinstance(candidates, list) and candidates:
            options = [f"{c.get('name','?')} — {c.get('current_role','')}" for c in candidates]
            selected = st.selectbox("选择候选人", options, index=None, placeholder="查看该候选人适合哪些岗位...")
            if selected:
                idx = options.index(selected)
                c = candidates[idx]
                cid = c.get("id", "")
                jobs = api_get("/api/jobs", {"limit": 100}) or []
                if isinstance(jobs, list):
                    st.caption(f"在 {len(jobs)} 个活跃岗位中搜索匹配...")
                    # Get matches from each job
                    all_matches = []
                    for j in jobs[:20]:
                        matches = api_get(f"/api/jobs/{j.get('id','')}/matches") or []
                        if isinstance(matches, list):
                            for m in matches:
                                if m.get("candidate_id") == cid or m.get("candidate_name", "").lower() in c.get("name", "").lower():
                                    all_matches.append(m)
                    
                    if all_matches:
                        all_matches.sort(key=lambda x: x.get("overall_score", 0) or 0, reverse=True)
                        st.success(f"找到 {len(all_matches)} 个匹配岗位")
                        for m in all_matches[:10]:
                            with st.container(border=True):
                                score = m.get("overall_score", 0) or 0
                                st.markdown(f"**{score:.0f}** — {m.get('job_title','?')} @ {m.get('company','')}")
                                st.progress(score/100)
                    else:
                        st.info("暂无匹配结果")


elif page == "search":
    st.title("🔍 高级搜索")
    
    search_type = st.radio("搜索范围", ["候选人", "岗位"], horizontal=True)
    query = st.text_input("搜索关键词", placeholder="姓名、技能、公司、职位...")
    
    col1, col2 = st.columns(2)
    with col1:
        min_score = st.slider("最低ATS/评分", 0, 100, 0)
    with col2:
        sort_by = st.selectbox("排序", ["默认", "评分降序", "最近更新"])
    
    if st.button("🔍 搜索", type="primary", use_container_width=True) and query:
        with st.spinner("搜索中..."):
            if search_type == "候选人":
                results = api_get(f"/api/candidates/search/{query}")
                if isinstance(results, list) and results:
                    # Filter
                    results = [r for r in results if (r.get("ats_score",0) or 0) >= min_score]
                    st.success(f"找到 {len(results)} 个候选人")
                    for r in results[:30]:
                        with st.container(border=True):
                            cols = st.columns([3, 1, 1])
                            with cols[0]:
                                st.markdown(f"**{r.get('name','?')}** — {r.get('current_role','')} @ {r.get('current_company','')}")
                            with cols[1]:
                                st.caption(f"ATS: {r.get('ats_score',0):.0f}")
                            with cols[2]:
                                exp = r.get("years_experience", 0) or 0
                                st.caption(f"{exp}年")
                            if r.get("skills"):
                                skills = r["skills"].split(",") if isinstance(r["skills"], str) else r["skills"]
                                st.markdown(" ".join([f"`{s.strip()}`" for s in skills[:8]]))
                else:
                    st.info("未找到匹配结果")
            else:
                jobs = api_get("/api/jobs", {"limit": 200}) or []
                if isinstance(jobs, list):
                    results = [j for j in jobs if query.lower() in str(j.get("title","")).lower() or query.lower() in str(j.get("company","")).lower()]
                    st.success(f"找到 {len(results)} 个岗位")
                    for j in results[:20]:
                        with st.container(border=True):
                            st.markdown(f"**{j.get('title','')}** @ {j.get('company','')}")
                            st.caption(f"{j.get('department','')} | {j.get('location','')}")
    else:
        st.info("💡 输入关键词后点击搜索")


elif page == "insights":
    st.title("📈 数据洞察")
    
    st.info("""
    **隐式数据收集已启用:**
    - 👁️ 猎头查看候选人的停留时间
    - 👍👎 卡片反馈（准确/偏差）
    - 📌 标记为重点候选人
    - 💬 关键词自动识别
    """)
    
    st.subheader("阅读行为分析")
    tracking = api_get("/api/tracking/stats")
    if isinstance(tracking, dict):
        tc = tracking.get("tracking", tracking)
        if isinstance(tc, dict):
            cols = st.columns(4)
            with cols[0]:
                with st.container(border=True):
                    st.metric("总浏览", tc.get("total_views", 0))
            with cols[1]:
                avg = tc.get("avg_dwell_ms", 0)
                dwell = f"{avg/1000:.1f}s" if isinstance(avg, (int, float)) else "N/A"
                with st.container(border=True):
                    st.metric("平均停留", dwell)
            with cols[2]:
                with st.container(border=True):
                    st.metric("唯一候选人", tc.get("unique_candidates", 0))
            with cols[3]:
                with st.container(border=True):
                    st.metric("高关注", tc.get("high_attention", 0))
            
            if "daily_views" in tc and isinstance(tc["daily_views"], dict):
                st.subheader("浏览趋势")
                dv = tc["daily_views"]
                import plotly.express as px
                fig = px.line(x=list(dv.keys()), y=list(dv.values()), title="每日浏览")
                st.plotly_chart(fig, use_container_width=True)
    
    # Candidate insights
    st.subheader("高关注候选人")
    candidates = api_get("/api/candidates", {"limit": 200}) or []
    if isinstance(candidates, list) and candidates:
        for c in candidates[:10]:
            cid = c.get("id", "")
            insight = api_get(f"/api/candidates/{cid}/insight")
            if isinstance(insight, dict) and insight:
                with st.container(border=True):
                    st.markdown(f"**{c.get('name','?')}** — {c.get('current_role','')}")
                    st.caption(f"查看次数: {insight.get('view_count',0)} | 总停留: {insight.get('total_dwell_ms',0)/1000:.0f}s")
    
    st.subheader("反馈汇总")
    fb = api_get("/api/feedback", {"entity_type": "candidate", "entity_id": ""})
    if isinstance(fb, dict) and "feedback" in fb:
        fb_list = fb["feedback"]
        if isinstance(fb_list, list):
            types = {}
            for f in fb_list:
                t = f.get("feedback_type", "unknown")
                types[t] = types.get(t, 0) + 1
            if types:
                cols = st.columns(len(types))
                for i, (k, v) in enumerate(types.items()):
                    with cols[i]:
                        with st.container(border=True):
                            st.metric(k, v)


elif page == "bot":
    st.title("🤖 飞书 Bot 模拟器")
    st.info("直接在浏览器中模拟与飞书 Bot 的对话，测试简历解析、匹配等功能")
    
    # Chat display
    chat = st.container(height=400)
    with chat:
        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []
        
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                st.markdown(f"**🧑 你:** {msg['content']}")
            else:
                st.markdown(f"**🤖 Bot:** {msg['content']}")
    
    # Input
    col1, col2 = st.columns([3, 1])
    with col1:
        text = st.text_input("发送消息", placeholder="例如：帮我看看候选人 /search Python", key="bot_input", label_visibility="collapsed")
    with col2:
        send = st.button("发送", use_container_width=True, type="primary")
    
    if send and text:
        st.session_state.chat_history.append({"role": "user", "content": text})
        with st.spinner("Bot 思考中..."):
            result = api_post("/api/simulate/message", {"text": text})
            if isinstance(result, dict):
                reply = result.get("reply", json.dumps(result, ensure_ascii=False, indent=2)[:500])
            else:
                reply = f"❌ 错误: {result}"
            st.session_state.chat_history.append({"role": "bot", "content": reply})
        st.rerun()
    
    if st.button("清空对话", use_container_width=True):
        st.session_state.chat_history = []
        st.rerun()


elif page == "dataset":
    st.title("🗄️ 底层数据表格")
    st.info("完整数据视图 — 候选人、岗位、匹配记录、反馈")
    
    tab1, tab2, tab3, tab4 = st.tabs(["候选人", "岗位", "匹配记录", "反馈"])
    
    with tab1:
        candidates = api_get("/api/candidates", {"limit": 500}) or []
        if isinstance(candidates, list) and candidates:
            df = pd.DataFrame(candidates)
            st.dataframe(df, use_container_width=True, height=500)
            st.caption(f"共 {len(candidates)} 条 | 点击列头排序")
    
    with tab2:
        jobs = api_get("/api/jobs", {"limit": 500}) or []
        if isinstance(jobs, list) and jobs:
            df = pd.DataFrame(jobs)
            st.dataframe(df, use_container_width=True, height=500)
    
    with tab3:
        st.info("匹配记录 — 在职位库页面查看每个岗位的匹配详情")
    
    with tab4:
        fb = api_get("/api/feedback", {"entity_type": "candidate", "entity_id": "", "limit": 200})
        if isinstance(fb, dict) and "feedback" in fb:
            fb_list = fb["feedback"]
            if isinstance(fb_list, list) and fb_list:
                df = pd.DataFrame(fb_list)
                st.dataframe(df, use_container_width=True, height=400)
