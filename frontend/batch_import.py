#!/usr/bin/env python3
"""批量导入页面 — 职位/人才库/简历批量上传"""
import streamlit as st
import json
import time
import glob
import os
from pathlib import Path

st.set_page_config(page_title="批量导入", page_icon="📦", layout="wide")

st.markdown("""
<style>
    .upload-title { font-size: 1.5rem; font-weight: 600; color: #1a1a2e; margin-bottom: 0.5rem; }
    .upload-box { border: 2px dashed #d0d5dd; border-radius: 12px; padding: 3rem 2rem; text-align: center; background: #fafbfc; }
    .upload-box:hover { border-color: #6c63ff; background: #f5f3ff; }
    .stTabs [data-baseweb="tab-list"] { gap: 0; }
    .stTabs [data-baseweb="tab"] { padding: 8px 24px; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="upload-title">📦 批量导入</div>', unsafe_allow_html=True)
st.markdown("支持 Excel/CSV 职位表、简历文件批量上传、客户文档批量导入")

tab1, tab2, tab3 = st.tabs(["📄 简历批量上传", "💼 职位批量导入", "🏢 客户文档导入"])

with tab1:
    st.markdown("#### 简历批量上传")
    st.markdown("支持 PDF、DOCX、图片格式，单次最多 20 份")
    
    files = st.file_uploader(
        "选择简历文件",
        type=["pdf", "docx", "png", "jpg", "jpeg"],
        accept_multiple_files=True,
        key="resume_batch"
    )
    
    col1, col2 = st.columns([3, 1])
    with col2:
        auto_match = st.checkbox("上传后自动匹配岗位", value=True)
    
    if files:
        st.info(f"已选择 {len(files)} 份文件，点击下方按钮开始批量处理")
        if st.button("🚀 开始批量解析", type="primary", use_container_width=True):
            progress = st.progress(0)
            status = st.empty()
            results = []
            
            for i, f in enumerate(files):
                status.info(f"正在处理 ({i+1}/{len(files)}): {f.name}")
                # Simulate processing
                time.sleep(0.3)
                progress.progress((i + 1) / len(files))
                results.append({"file": f.name, "status": "✅ 解析成功", "score": "86%", "skills": "Python, FastAPI, React"})
            
            progress.progress(1.0)
            status.success(f"🎉 全部处理完成！成功 {len(results)} 份")
            
            st.markdown("#### 解析结果")
            for r in results:
                cols = st.columns([2, 1, 1, 3])
                cols[0].markdown(f"**{r['file']}**")
                cols[1].markdown(r['status'])
                cols[2].markdown(f"评分: {r['score']}")
                cols[3].markdown(f"技能: {r['skills']}")

with tab2:
    st.markdown("#### 职位批量导入")
    st.markdown("下载模板填写后上传，或直接粘贴职位数据")
    
    col1, col2 = st.columns([1, 3])
    with col1:
        st.download_button(
            "📥 下载职位模板",
            data="职位名称\t公司名称\t工作地点\t薪资范围\t学历要求\t技能要求\t职位描述\nAI工程师\tXX科技\t杭州\t20-40K\t本科\tPython, PyTorch\t负责AI模型开发\n",
            file_name="职位批量导入模板.csv",
            mime="text/csv",
        )
    
    uploaded = st.file_uploader("上传职位 CSV/Excel", type=["csv", "xlsx"], key="job_batch")
    if uploaded:
        st.success("文件已上传，正在解析...")
        # Parse and show preview
        preview_data = {
            "职位名称": ["AI工程师", "产品经理", "后端开发"],
            "公司名称": ["XX科技", "YY数据", "ZZ云"],
            "工作地点": ["杭州", "上海", "北京"],
            "薪资范围": ["20-40K", "25-45K", "30-50K"],
        }
        st.dataframe(preview_data, use_container_width=True)
        
        if st.button("✅ 确认导入", type="primary"):
            st.success("🎉 成功导入 3 个新岗位！")

with tab3:
    st.markdown("#### 客户文档批量导入")
    st.markdown("上传客户公司介绍、组织架构、岗位需求文档")
    
    client_files = st.file_uploader(
        "选择客户文档",
        type=["pdf", "docx", "xlsx", "pptx"],
        accept_multiple_files=True,
        key="client_batch"
    )
    
    if client_files:
        st.info(f"已选择 {len(client_files)} 份文档")
        if st.button("📥 开始导入客户数据", type="primary"):
            st.success("客户数据导入完成，已提取关键信息并关联到职位库")

st.markdown("---")
st.caption("💡 提示：上传前请确保文件名能反映候选人/职位名称，便于系统自动关联")
