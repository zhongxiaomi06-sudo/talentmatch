"""Page modules for the Streamlit app"""
import streamlit as st
import pandas as pd
import time
from datetime import datetime
from .api import (
    health, list_candidates, search_candidates, get_candidate,
    get_candidate_insight, list_jobs, create_job, get_job_matches,
    get_stats, track_dwell, get_tracking_stats,
    get_feedback, submit_feedback, simulate_message
)
from .components import (
    score_badge, candidate_card, job_card, match_result_card, stat_card
)
from .config import MATCH_COLORS
import json


async def dashboard_page():
    """Main dashboard page."""
    st.title("📊 系统仪表盘")
    
    try:
        stats = await get_stats()
        s = stats.get("stats", stats)
        if isinstance(s, dict):
            cols = st.columns(5)
            with cols[0]:
                stat_card("候选人", s.get("total_candidates", s.get("candidates", 0)))
            with cols[1]:
                stat_card("活跃岗位", s.get("active_jobs", s.get("jobs", 0)))
            with cols[2]:
                stat_card("匹配记录", s.get("total_matches", s.get("matches", 0)))
            with cols[3]:
                stat_card("反馈数", s.get("total_feedback", 0))
            with cols[4]:
                stat_card("面试", s.get("total_interviews", 0))
        
        # Recent activity section
        st.subheader("📋 最近活动")
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**最新候选人**")
            candidates = await list_candidates(limit=5)
            if candidates:
                for c in candidates:
                    st.markdown(f"- **{c.get('name', '?')}** — {c.get('current_role', '')} @ {c.get('current_company', '')}  (ATS: {c.get('ats_score', 0):.0f})")
            else:
                st.info("暂无候选人数据")
        
        with col2:
            st.markdown("**最新岗位**")
            jobs = await list_jobs(limit=5)
            if jobs:
                for j in jobs:
                    st.markdown(f"- **{j.get('title', '?')}** — {j.get('company', '')} ({j.get('status', '')})")
            else:
                st.info("暂无岗位数据")
        
        # Tracking insights
        st.subheader("👁️ 阅读行为分析")
        tracking = await get_tracking_stats()
        if tracking:
            tc = tracking.get("tracking", tracking)
            if isinstance(tc, dict):
                cols = st.columns(3)
                with cols[0]:
                    stat_card("总浏览人次", tc.get("total_views", 0))
                with cols[1]:
                    avg_dwell = tc.get("avg_dwell_ms", 0)
                    dwell_sec = f"{avg_dwell/1000:.1f}s" if isinstance(avg_dwell, (int, float)) else "N/A"
                    stat_card("平均停留", dwell_sec)
                with cols[2]:
                    stat_card("热门候选人", tc.get("top_candidates", 0) if isinstance(tc.get("top_candidates"), int) else "—")
        else:
            st.info("暂无浏览数据（猎头开始使用后自动收集）")
            
    except Exception as e:
        st.error(f"⚠️ 无法连接后端服务: {e}")
        st.info("请确认后端服务正在运行（`python3 main.py`）")


async def talent_pool_page():
    """Talent pool management page."""
    st.title("👥 人才库")
    
    # Search bar
    search_query = st.text_input("🔍 搜索候选人（姓名、技能、职位）", placeholder="例如：推荐系统 Python 大模型")
    
    # Tabs for different views
    tab1, tab2, tab3 = st.tabs(["📋 候选人列表", "📊 批量分析", "📜 操作历史"])
    
    with tab1:
        if search_query:
            candidates = await search_candidates(search_query)
            st.caption(f"搜索 \"{search_query}\" 找到 {len(candidates)} 个结果")
        else:
            candidates = await list_candidates(limit=200)
            st.caption(f"共 {len(candidates)} 个候选人")
        
        if not candidates:
            st.info("📭 暂无候选人数据，请通过飞书 Bot 上传简历")
            return
        
        # Data table
        df = pd.DataFrame(candidates)
        display_cols = ["name", "current_role", "current_company", "years_experience", "ats_score"]
        display_names = {"name": "姓名", "current_role": "当前职位", "current_company": "公司", "years_experience": "年限", "ats_score": "ATS评分"}
        
        if all(c in df.columns for c in display_cols):
            df_display = df[display_cols].rename(columns=display_names)
            df_display.index = df_display.index + 1
            
            # Color-coded ATS scores
            def color_ats(val):
                if isinstance(val, (int, float)):
                    if val >= 80: return f'<span style="color:#0f8b5e">{"🟢"} {val:.0f}</span>'
                    elif val >= 60: return f'<span style="color:#f59e0b">{"🟡"} {val:.0f}</span>'
                    else: return f'<span style="color:#dc2626">{"🔴"} {val:.0f}</span>'
                return str(val)
            
            # Use st.dataframe with styling
            st.dataframe(
                df_display,
                use_container_width=True,
                height=400,
                column_config={
                    "ATS评分": st.column_config.ProgressColumn(
                        "ATS评分",
                        help="简历质量评分（0-100）",
                        format="%.0f",
                        min_value=0,
                        max_value=100,
                    )
                }
            )
            
            # Detail view for selected candidate
            st.subheader("🔎 候选人详情")
            selected_name = st.selectbox("选择查看详情", 
                options=[f"{r.get('name','?')} — {r.get('current_role','')}" for r in candidates],
                index=None, placeholder="点击查看完整信息..."
            )
            
            if selected_name:
                idx = [f"{r.get('name','?')} — {r.get('current_role','')}" for r in candidates].index(selected_name)
                candidate = candidates[idx]
                cid = candidate.get("id", "")
                
                # Track this view
                await track_dwell(cid, 0, "view")
                
                # Show full details
                cols = st.columns([2, 1])
                with cols[0]:
                    st.markdown(f"### {candidate.get('name', '')}")
                    st.markdown(f"**{candidate.get('current_role', '')}** @ {candidate.get('current_company', '')}")
                    st.markdown(f"📧 {candidate.get('email', '—')}  |  📞 {candidate.get('phone', '—')}")
                    
                    if candidate.get("summary"):
                        st.markdown("**摘要:**")
                        st.markdown(candidate["summary"])
                    
                    if candidate.get("skills"):
                        st.markdown("**技能:**")
                        skills = candidate["skills"].split(",")
                        for s in skills:
                            s = s.strip()
                            if s:
                                st.markdown(f"- `{s}`")
                
                with cols[1]:
                    ats = candidate.get("ats_score", 0) or 0
                    st.markdown(f"### ATS: {ats:.0f}/100")
                    st.progress(ats / 100)
                    st.caption("简历质量评分")
                    
                    exp = candidate.get("years_experience", 0)
                    st.metric("经验年限", f"{exp}年")
                    
                    tags = candidate.get("industry_tags", "")
                    if tags:
                        st.markdown("**行业标签:**")
                        for t in tags.split(","):
                            st.markdown(f"`{t.strip()}`")
                    
                    # Skills classification
                    sc = candidate.get("skills_classified")
                    if sc:
                        try:
                            sc_data = json.loads(sc) if isinstance(sc, str) else sc
                            if isinstance(sc_data, dict):
                                st.markdown("**技能分类:**")
                                for cat, skills in sc_data.items():
                                    st.markdown(f"*{cat}:* {', '.join(skills[:5])}")
                        except (json.JSONDecodeError, TypeError):
                            pass
                    
                    # Feedback section
                    st.markdown("---")
                    st.markdown("**反馈**")
                    fb = await get_feedback("candidate", cid)
                    if fb:
                        for f in fb[:3]:
                            st.caption(f"{f.get('feedback_type','')}: {f.get('feedback_text','')[:50]}")
                    
                    fb_type = st.selectbox("标记", ["", "like", "dislike", "star", "contacted"], key=f"fb_{cid}")
                    if fb_type and st.button("提交反馈", key=f"fb_btn_{cid}"):
                        await submit_feedback("candidate", cid, fb_type, "Web 标记")
                        st.success("已记录")
        else:
            st.json(df.head(5).to_dict(orient="records"))
    
    with tab2:
        st.info("📊 批量分析功能即将上线")
        if candidates:
            scores = [c.get("ats_score", 0) or 0 for c in candidates if c.get("ats_score")]
            if scores:
                import plotly.express as px
                fig = px.histogram(
                    x=scores, nbins=20,
                    title="ATS 分数分布",
                    labels={"x": "ATS 评分", "y": "人数"}
                )
                st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        st.info("📜 操作历史 — 候选人查看、标记、匹配记录")
        tracking = await get_tracking_stats()
        if tracking:
            st.json(tracking)
        else:
            st.caption("暂无历史记录")


async def job_pool_page():
    """Job pool management page."""
    st.title("💼 职位库")
    
    tab1, tab2 = st.tabs(["📋 岗位列表", "➕ 新建岗位"])
    
    with tab1:
        jobs = await list_jobs(limit=200)
        st.caption(f"共 {len(jobs)} 个岗位")
        
        if not jobs:
            st.info("📭 暂无岗位数据")
            return
        
        # Search filter
        search = st.text_input("🔍 筛选岗位", placeholder="输入岗位名称、公司...")
        if search:
            jobs = [j for j in jobs if search.lower() in str(j.get("title", "")).lower() or search.lower() in str(j.get("company", "")).lower()]
        
        # Data table
        df = pd.DataFrame(jobs)
        cols = ["title", "company", "department", "status", "urgency", "created_at"]
        names = {"title": "岗位", "company": "公司", "department": "部门", "status": "状态", "urgency": "紧急度", "created_at": "创建时间"}
        
        if all(c in df.columns for c in cols):
            df_display = df[cols].rename(columns=names)
            df_display.index = df_display.index + 1
            st.dataframe(df_display, use_container_width=True, height=400)
            
            # Detail + matching
            st.subheader("🔎 岗位详情与匹配")
            selected = st.selectbox("选择岗位",
                options=[f"{j.get('title','?')} @ {j.get('company','')}" for j in jobs],
                index=None, placeholder="点击查看匹配..."
            )
            
            if selected:
                idx = [f"{j.get('title','?')} @ {j.get('company','')}" for j in jobs].index(selected)
                job = jobs[idx]
                jid = job.get("id", "")
                
                col1, col2 = st.columns([3, 2])
                with col1:
                    st.markdown(f"### {job.get('title', '')}")
                    st.markdown(f"**{job.get('company', '')}** · {job.get('department', '')} · {job.get('location', '')}")
                    st.markdown(f"类型: {job.get('employment_type', '')} | 经验: {job.get('min_years_experience', 0)}-{job.get('max_years_experience', 0)}年 | 学历: {job.get('education', '')}")
                    
                    if job.get("description"):
                        with st.expander("岗位描述"):
                            st.markdown(job["description"])
                    
                    if job.get("required_skills"):
                        st.markdown("**必备技能:**")
                        for s in job["required_skills"].split(","):
                            st.markdown(f"- `{s.strip()}`")
                    
                    if job.get("hidden_requirements"):
                        with st.expander("隐藏需求（仅猎头可见）"):
                            st.markdown(job["hidden_requirements"])
                
                with col2:
                    st.markdown("#### 匹配候选人")
                    matches = await get_job_matches(jid)
                    if matches:
                        for m in matches[:10]:
                            score = m.get("overall_score", 0) or 0
                            name = m.get("candidate_name", "?")
                            st.markdown(f"**{score:.0f}** — {name}")
                            st.progress(score / 100)
                            if m.get("matched_skills"):
                                matched = m["matched_skills"].split(",")[:3]
                                st.caption("✅ " + ", ".join(matched))
                    else:
                        st.info("暂无匹配结果，请先上传简历")
        
        else:
            st.json(df.head(5).to_dict(orient="records") if not df.empty else {})
    
    with tab2:
        st.subheader("新建岗位")
        with st.form("new_job_form"):
            col1, col2 = st.columns(2)
            with col1:
                title = st.text_input("岗位名称 *", placeholder="NLP算法工程师")
                company = st.text_input("公司 *", placeholder="字节跳动")
                department = st.text_input("部门", placeholder="AI Lab")
                location = st.text_input("地点", placeholder="上海/北京")
                
            with col2:
                employment = st.selectbox("类型", ["全职", "兼职", "实习", "合同"])
                min_exp = st.number_input("最低经验(年)", 0, 20, 3)
                max_exp = st.number_input("最高经验(年)", 0, 20, 8)
                education = st.selectbox("学历要求", ["本科", "硕士", "博士", "不限"])
            
            description = st.text_area("岗位描述", height=100, placeholder="职位描述...")
            required_skills = st.text_input("必备技能（逗号分隔）", placeholder="Python, PyTorch, NLP, Transformer")
            hidden_req = st.text_area("隐藏需求（仅猎头）", height=60, placeholder="例如：偏好985/211，35岁以下，有大厂经验")
            
            submitted = st.form_submit_button("💾 保存岗位", use_container_width=True)
            if submitted and title and company:
                job_data = {
                    "title": title, "company": company, "department": department,
                    "location": location, "employment_type": employment,
                    "min_years_experience": min_exp, "max_years_experience": max_exp,
                    "education": education, "description": description,
                    "required_skills": required_skills, "preferred_skills": "",
                    "hidden_requirements": hidden_req, "status": "active",
                    "source": "web", "industry": "",
                }
                result = await create_job(job_data)
                if result.get("status") == "ok":
                    st.success(f"✅ 岗位创建成功！ID: {result.get('id', '')}")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error(f"创建失败: {result}")
            elif submitted:
                st.warning("请填写岗位名称和公司")


async def matching_page():
    """Intelligent matching page."""
    st.title("🎯 智能匹配中心")
    
    tab1, tab2, tab3 = st.tabs(["🤖 一键匹配", "📊 匹配历史", "🔄 双向匹配"])
    
    with tab1:
        st.markdown("**自动匹配活跃岗位与人才库**")
        
        if st.button("🔄 执行全量匹配", use_container_width=True, type="primary"):
            with st.spinner("正在执行匹配..."):
                try:
                    result = await simulate_message("/match all")
                    st.success("匹配完成！")
                    if isinstance(result, dict):
                        st.json(result)
                except Exception as e:
                    st.error(f"匹配失败: {e}")
        
        # Quick match: JD -> candidates
        st.markdown("---")
        st.markdown("**快速匹配：输入岗位描述 → 推荐候选人**")
        jd_text = st.text_area("粘贴岗位描述", height=120, placeholder="例如：我们需要一位有3年以上推荐系统经验的高级工程师...")
        if st.button("🎯 匹配候选人", use_container_width=True) and jd_text:
            with st.spinner("正在分析匹配..."):
                try:
                    result = await simulate_message(f"/match {jd_text[:500]}")
                    if isinstance(result, dict) and "matches" in result:
                        st.success(f"找到 {len(result['matches'])} 个匹配")
                        for m in result["matches"][:10]:
                            match_result_card(m)
                except Exception as e:
                    st.error(f"匹配失败: {e}")
    
    with tab2:
        st.markdown("**历史匹配记录**")
        try:
            stats = await get_stats()
            s = stats.get("stats", stats)
            total = s.get("total_matches", s.get("matches", 0)) if isinstance(s, dict) else 0
            st.caption(f"共 {total} 条匹配记录")
            if total > 0:
                # Show recent matches from all jobs
                jobs = await list_jobs(limit=20)
                for j in jobs:
                    matches = await get_job_matches(j.get("id", ""), limit=5)
                    if matches:
                        with st.expander(f"{j.get('title', '')} @ {j.get('company', '')}"):
                            for m in matches:
                                match_result_card(m)
        except Exception as e:
            st.info("暂无匹配历史")
    
    with tab3:
        st.markdown("**双向匹配**")
        st.info("💡 即将支持：输入候选人 → 推荐最匹配岗位")
        
        candidates = await list_candidates(limit=50)
        if candidates:
            selected = st.selectbox("选择候选人", 
                options=[f"{c.get('name','?')} — {c.get('current_role','')}" for c in candidates],
                index=None, placeholder="查看该候选人适合哪些岗位..."
            )
            if selected:
                st.info("双向匹配功能即将上线 — 将根据候选人画像自动匹配所有活跃岗位")


async def search_page():
    """Advanced search page with filters."""
    st.title("🔍 高级搜索")
    
    search_type = st.radio("搜索类型", ["候选人", "岗位", "全部"], horizontal=True)
    query = st.text_input("搜索关键词", placeholder="输入姓名、技能、公司、职位...")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        min_score = st.slider("最低ATS评分", 0, 100, 0)
    with col2:
        min_exp = st.slider("最低经验年限", 0, 20, 0)
    with col3:
        sort_by = st.selectbox("排序方式", ["匹配度", "ATS评分", "经验年限", "最近更新"])
    
    if st.button("🔍 搜索", type="primary", use_container_width=True):
        with st.spinner("搜索中..."):
            results = []
            if search_type in ["候选人", "全部"]:
                if query:
                    results = await search_candidates(query)
                else:
                    results = await list_candidates()
            
            # Apply filters
            if results and isinstance(results, list):
                filtered = []
                for r in results:
                    score = r.get("ats_score", 0) or 0
                    exp = r.get("years_experience", 0) or 0
                    if score >= min_score and exp >= min_exp:
                        filtered.append(r)
                
                st.success(f"找到 {len(filtered)} 个结果")
                
                if filtered:
                    df = pd.DataFrame(filtered)
                    display_cols = ["name", "current_role", "current_company", "years_experience", "ats_score", "skills"]
                    existing_cols = [c for c in display_cols if c in df.columns]
                    if existing_cols:
                        st.dataframe(df[existing_cols], use_container_width=True, height=500)


async def insights_page():
    """Tracking insights & data collection page."""
    st.title("📈 数据洞察")
    
    st.info("""
    **隐式数据收集已启用** — 系统自动追踪以下行为:
    - 👁️ 猎头查看候选人的停留时间
    - 👍👎 卡片反馈（准确/偏差/已推荐/已沟通）
    - 📌 标记为重点候选人
    - 💬 关键词自动识别（"不错""发给他看看"等）
    """)
    
    # Tracking stats
    st.subheader("阅读行为分析")
    tracking = await get_tracking_stats()
    if tracking:
        tc = tracking.get("tracking", tracking)
        if isinstance(tc, dict):
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                stat_card("总浏览", tc.get("total_views", 0))
            with col2:
                avg = tc.get("avg_dwell_ms", 0)
                dwell = f"{avg/1000:.1f}s" if isinstance(avg, (int, float)) else "N/A"
                stat_card("平均停留", dwell)
            with col3:
                stat_card("唯一候选人", tc.get("unique_candidates", 0))
            with col4:
                stat_card("高关注(>10s)", tc.get("high_attention", 0))
            
            if "daily_views" in tc:
                st.subheader("每日浏览趋势")
                dv = tc["daily_views"]
                if isinstance(dv, dict):
                    import plotly.express as px
                    dates = list(dv.keys())
                    counts = list(dv.values())
                    fig = px.line(x=dates, y=counts, title="浏览趋势")
                    st.plotly_chart(fig, use_container_width=True)
    
    # Feedback history
    st.subheader("反馈汇总")
    fb = await get_feedback("candidate", "")
    if fb and isinstance(fb, list):
        types = {}
        for f in fb:
            t = f.get("feedback_type", "unknown")
            types[t] = types.get(t, 0) + 1
        if types:
            cols = st.columns(len(types))
            for i, (k, v) in enumerate(types.items()):
                with cols[i]:
                    stat_card(k, v)


async def bot_simulator_page():
    """Bot simulator for testing."""
    st.title("🤖 飞书 Bot 模拟器")
    
    st.info("直接在浏览器中模拟与飞书 Bot 的对话，测试简历解析、匹配等功能")
    
    chat = st.container(height=400)
    with chat:
        st.caption("💬 模拟对话")
        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []
        
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                st.markdown(f"**🧑 你:** {msg['content']}")
            else:
                st.markdown(f"**🤖 Bot:** {msg['content']}")
    
    with st.container():
        text = st.text_input("发送消息", placeholder="例如：帮我看看候选人张三", key="bot_input")
        col1, col2 = st.columns([3, 1])
        with col1:
            if st.button("发送", use_container_width=True, type="primary"):
                if text:
                    st.session_state.chat_history.append({"role": "user", "content": text})
                    with st.spinner("Bot 思考中..."):
                        try:
                            result = await simulate_message(text)
                            reply = result.get("reply", json.dumps(result, ensure_ascii=False)[:500])
                            st.session_state.chat_history.append({"role": "bot", "content": reply})
                        except Exception as e:
                            st.session_state.chat_history.append({"role": "bot", "content": f"❌ 错误: {e}"})
                    st.rerun()
        with col2:
            if st.button("清空", use_container_width=True):
                st.session_state.chat_history = []
                st.rerun()
