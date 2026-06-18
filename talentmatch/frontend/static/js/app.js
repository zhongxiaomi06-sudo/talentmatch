// TalentMatch v6 · 重构版 — 更好的体验
const API = '';
const T = {
    dashboard:  ['仪表盘','系统概览与快速入口'],
    candidates: ['人才库','候选人管理 · 检索与评分'],
    jobs:       ['职位库','职位管理 · 发布与匹配'],
    match:      ['智能匹配','AI 人岗匹配'],
    search:     ['全局搜索','自然语言搜索'],
    batch:      ['批量导入','简历/职位/客户数据'],
    stats:      ['数据洞察','阅读行为与反馈统计'],
};

// ── 工具函数 ──
const $ = s => document.querySelector(s);
const $$ = s => document.querySelectorAll(s);
const esc = s => String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const jp = v => { try{return JSON.parse(v)}catch{return Array.isArray(v)?v:String(v).split(',').map(s=>s.trim()).filter(Boolean)} };

function toast(msg, type='info'){
    const t = document.createElement('div'); t.className='toast '+type;
    t.innerHTML = `<span style="font-size:16px;">${{info:'ℹ️',success:'✅',error:'❌'}[type]||''}</span> ${esc(msg)}`;
    document.body.appendChild(t); setTimeout(()=>t.remove(),3000);
}
function loading(html='<span class="spinner"></span> 加载中...'){
    return `<div class="loading">${html}</div>`;
}
function empty(icon, text, hint=''){
    return `<div class="empty"><div class="icon">${icon}</div><div class="text">${esc(text)}</div>${hint?`<div class="hint">${esc(hint)}</div>`:''}</div>`;
}
function tag(s, cls='t-blue'){
    return `<span class="tag ${cls}">${esc(s)}</span>`;
}
function tags(arr, cls='t-blue'){
    const a = jp(arr); return a.length ? `<span class="tg">${a.map(s=>tag(s,cls)).join('')}</span>` : tag('-','t-gray');
}
const iconMap = {info:'i',success:'c',error:'x'};
function scoreBar(score, max=100){
    const p = Math.round((score/max)*100);
    const c = p>=80?'#34c759':p>=60?'#ff9500':'#ff3b30';
    return `<span class="sm"><span class="tr"><span class="fl" style="width:${p}%;background:${c}"></span></span><span class="sv" style="color:${c}">${p}%</span></span>`;
}
function modal(title, bodyHtml, footerHtml=''){
    const o = document.createElement('div'); o.className='mo';
    o.onclick = e => { if(e.target===o) o.remove(); };
    o.innerHTML = `<div class="md"><div class="mh"><h3>${esc(title)}</h3><button class="mc" onclick="this.closest('.mo').remove()">&#xd7;</button></div><div class="mb">${bodyHtml}</div>${footerHtml?`<div class="mf">${footerHtml}</div>`:''}</div>`;
    document.body.appendChild(o);
    return o.querySelector('.mb');
}
async function apiGet(path){
    const r = await fetch(API+path); if(!r.ok) throw new Error(r.status+'');
    return r.json();
}
async function apiPost(path, body){
    const r = await fetch(API+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    if(!r.ok) throw new Error(r.status+''); return r.json();
}
async function apiUpload(path, fd){
    const r = await fetch(API+path,{method:'POST',body:fd});
    if(!r.ok) throw new Error(r.status+''); return r.json();
}

// ── 状态 ──
let S = {page:'dashboard',params:{}};

// ── 路由 ──
function nav(page, params={}){
    $$('.ni').forEach(el=>el.classList.remove('a'));
    const n = $(`[data-p="${page}"]`); if(n) n.classList.add('a');
    const t = T[page]||[page,''];
    $('#pt').textContent = t[0];
    const sub = $('#ps');
    if(t[1]){ sub.textContent = t[1]; sub.style.display=''; }else{ sub.style.display='none'; }
    $('#sb').classList.remove('o'); $('#sbo').classList.remove('o');
    S.page = page; S.params = params;
    const ct = $('#ct'); ct.innerHTML = loading();
    if(P[page]) P[page](ct,params);
    else ct.innerHTML = empty('🚧','页面开发中');
}
const P = {};

// 📊 Dashboard
P.dashboard = async function(ct){
    try{
        const h = await apiGet('/health');
        const s = h.stats||{};
        ct.innerHTML = `
        <div class="sg">
            <div class="sc"><div class="sc-i">👥</div><div class="sc-v">${s.candidates||0}</div><div class="sc-l">候选人</div></div>
            <div class="sc"><div class="sc-i">💼</div><div class="sc-v">${s.active_jobs||0}</div><div class="sc-l">活跃职位</div></div>
            <div class="sc"><div class="sc-i">🎯</div><div class="sc-v">${s.matches||0}</div><div class="sc-l">匹配记录</div></div>
            <div class="sc"><div class="sc-i">💬</div><div class="sc-v">${s.feedback||0}</div><div class="sc-l">反馈标注</div></div>
        </div>
        <div class="cx"><div class="cx-h">快速操作</div><div class="cx-b">
            <div class="qa" onclick="nav('candidates')"><div class="qa-i">👥</div><div class="qa-t">人才库</div><div class="qa-d">浏览和管理候选人</div><span class="qa-ar">→</span></div>
            <div class="qa" onclick="nav('jobs')"><div class="qa-i">💼</div><div class="qa-t">职位库</div><div class="qa-d">管理和发布职位</div><span class="qa-ar">→</span></div>
            <div class="qa" onclick="nav('match')"><div class="qa-i">🎯</div><div class="qa-t">智能匹配</div><div class="qa-d">粘贴JD快速匹配</div><span class="qa-ar">→</span></div>
            <div class="qa" onclick="nav('batch')"><div class="qa-i">📦</div><div class="qa-t">批量导入</div><div class="qa-d">批量解析简历</div><span class="qa-ar">→</span></div>
        </div></div>`;
    }catch(e){ ct.innerHTML = empty('📊','加载失败',e.message); }
};

// 👥 人才库
P.candidates = async function(ct){
    ct.innerHTML = `
    <div style="display:flex;gap:8px;margin-bottom:14px;">
        <input type="text" id="cs" placeholder="搜索姓名、公司、技能…" style="flex:1;padding:8px 12px;border:1px solid var(--b3);border-radius:6px;font-size:13px;outline:none;" onkeydown="if(event.key==='Enter') renderCands()">
        <button class="btn btn-p" onclick="renderCands()">搜索</button>
    </div>
    <div id="cl"></div>`;
    renderCands();
};
async function renderCands(){
    const q = ($('#cs')||{}).value;
    const ct = $('#cl'); ct.innerHTML = loading();
    try{
        const data = q ? await apiGet('/api/candidates/search/'+encodeURIComponent(q)) : await apiGet('/api/candidates');
        if(!data||!data.length){ ct.innerHTML = empty('👥','暂无候选人数据'); return; }
        ct.innerHTML = `<div class="tl"><table><thead><tr><th>姓名</th><th>当前职位</th><th>公司</th><th>经验</th><th>技能</th><th>评分</th></tr></thead><tbody>
            ${data.map(c=>{
                const sk = jp(c.skills||[]);
                return `<tr onclick="candDetail('${c.id}')" style="cursor:pointer;">
                    <td><span class="cn">${esc(c.name||'')}</span></td>
                    <td>${esc(c.current_role||'-')}</td>
                    <td>${esc(c.current_company||'-')}</td>
                    <td>${c.years_experience||0}年</td>
                    <td>${sk.length?tags(sk.slice(0,4),'t-green'):'-'}</td>
                    <td>${scoreBar(c.ats_score||0)}</td>
                </tr>`;
            }).join('')}
        </tbody></table></div>`;
    }catch(e){ ct.innerHTML = empty('❌','加载失败',e.message); }
}
async function candDetail(id){
    const mb = modal('候选人详情',loading());
    try{
        const c = await apiGet('/api/candidates/'+id);
        const edu = jp(c.education||[]);
        const sk = jp(c.skills||[]);
        const skc = jp(c.skills_classified||{});
        const exp = jp(c.work_experience||[]);
        const hl = jp(c.highlights||[]);
        let skHtml = '';
        if(skc && typeof skc==='object'){
            skHtml = Object.entries(skc).map(([cat,skills])=>{
                if(!Array.isArray(skills)) return '';
                return `<div style="margin-bottom:8px;"><div style="font-size:11px;color:var(--g4);margin-bottom:3px;">${esc(cat)}</div><span class="tg">${skills.map(s=>tag(s,'t-blue')).join('')}</span></div>`;
            }).join('');
        }else{
            skHtml = tags(sk,'t-blue');
        }
        mb.innerHTML = `
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;">
            <div><div style="font-size:15px;font-weight:600;">${esc(c.name||'')}</div>
            <div style="font-size:13px;color:var(--g5);margin-top:2px;">${esc(c.current_role||'')} @ ${esc(c.current_company||'')}</div>
            <div style="margin-top:10px;">${skHtml}</div>
            ${hl.length?`<div style="margin-top:10px;"><div style="font-size:11px;color:var(--g4);margin-bottom:4px;">亮点</div>${hl.map(h=>'<span class="tag t-yellow">'+esc(h)+'</span>').join(' ')}</div>`:''}
            </div>
            <div><div class="sg" style="grid-template-columns:1fr 1fr;">
                <div class="sc" style="padding:6px 10px;"><div class="sc-v" style="font-size:18px;">${c.years_experience||0}年</div><div class="sc-l">经验</div></div>
                <div class="sc" style="padding:6px 10px;"><div class="sc-v" style="font-size:18px;">${scoreBar(c.ats_score||0)}</div><div class="sc-l">ATS评分</div></div>
            </div></div>
        </div>
        ${exp.length?`<div style="margin-top:14px;"><div style="font-size:12px;font-weight:600;color:var(--g6);margin-bottom:6px;">工作经历</div>${exp.map(e=>`<div style="padding:6px 0;border-bottom:1px solid var(--b2);font-size:12.5px;"><strong>${esc(e.role||'')}</strong> @ ${esc(e.company||'')}<span style="color:var(--g4);margin-left:8px;">${esc(e.start||'')} - ${esc(e.end||'')}</span><div style="color:var(--g5);margin-top:2px;">${esc(e.desc||'')}</div></div>`).join('')}</div>`:''}
        ${edu.length?`<div style="margin-top:10px;"><div style="font-size:12px;font-weight:600;color:var(--g6);margin-bottom:4px;">教育背景</div>${edu.map(e=>`<div style="font-size:12.5px;">${esc(e.school||'')} · ${esc(e.major||'')} (${esc(e.degree||'')}) ${e.year||''}</div>`).join('')}</div>`:''}
        ${c.summary?`<div style="margin-top:10px;padding:8px;background:var(--b1);border-radius:4px;font-size:12.5px;color:var(--g6);">${esc(c.summary)}</div>`:''}`;
    }catch(e){ mb.innerHTML = empty('❌','加载失败',e.message); }
}

// 💼 职位库
P.jobs = async function(ct){
    ct.innerHTML = `
    <div style="display:flex;gap:8px;margin-bottom:14px;align-items:center;">
        <span style="font-size:13px;color:var(--g5);">筛选:</span>
        <select id="js" style="padding:6px 8px;border:1px solid var(--b3);border-radius:4px;font-size:12px;" onchange="renderJobs()">
            <option value="active">活跃中</option><option value="all">全部</option>
        </select>
        <button class="btn btn-p" onclick="showNewJob()">+ 新建</button>
    </div>
    <div id="jl"></div>`;
    renderJobs();
};
async function renderJobs(){
    const s = ($('#js')||{}).value||'active';
    const ct = $('#jl'); ct.innerHTML = loading();
    try{
        const data = await apiGet('/api/jobs');
        const list = s==='all'?data:(data||[]).filter(j=>j.status==='active'||j.status===s);
        if(!list||!list.length){ ct.innerHTML = empty('💼','暂无职位数据'); return; }
        ct.innerHTML = `<div class="tl"><table><thead><tr><th>职位名称</th><th>公司</th><th>地点</th><th>薪资</th><th>状态</th><th>操作</th></tr></thead><tbody>
            ${list.map(j=>`
            <tr><td><span class="cn">${esc(j.title||'')}</span></td>
                <td>${esc(j.company||'-')}</td>
                <td>${esc(j.location||'-')}</td>
                <td>${esc(j.salary_range||'-')}</td>
                <td><span class="tag ${j.status==='active'?'t-green':'t-gray'}">${j.status||'-'}</span></td>
                <td><button class="btn btn-sm btn-p" onclick="nav('match',{jobId:'${j.id}'})">匹配</button></td>
            </tr>`).join('')}
        </tbody></table></div>`;
    }catch(e){ ct.innerHTML = empty('❌','加载失败',e.message); }
}
async function showNewJob(){
    modal('新建职位',`
    <div style="display:grid;gap:10px;">
        <input id="nj_title" placeholder="职位名称" style="padding:8px;border:1px solid var(--b3);border-radius:4px;font-size:13px;">
        <input id="nj_company" placeholder="公司名称" style="padding:8px;border:1px solid var(--b3);border-radius:4px;font-size:13px;">
        <input id="nj_location" placeholder="工作地点" style="padding:8px;border:1px solid var(--b3);border-radius:4px;font-size:13px;">
        <textarea id="nj_desc" placeholder="职位描述" style="min-height:80px;padding:8px;border:1px solid var(--b3);border-radius:4px;font-size:13px;"></textarea>
    </div>`, '<button class="btn btn-p" onclick="createJob()">保存</button>');
}
async function createJob(){
    const d = {title:$('#nj_title').value,company:$('#nj_company').value,location:$('#nj_location').value,description:$('#nj_desc').value};
    try{ await apiPost('/api/jobs', d); toast('职位创建成功','success'); document.querySelector('.mo').remove(); renderJobs(); }
    catch(e){ toast('创建失败: '+e.message,'error'); }
}

// 🎯 匹配
P.match = async function(ct, p){
    let jd = '';
    if(p && p.jobId){
        try{ const j=await apiGet('/api/jobs/'+p.jobId); jd=j.description||''; }catch(e){}
    }
    ct.innerHTML = `
    <div class="cx"><div class="cx-h">🎯 智能匹配</div><div class="cx-b">
        <div class="fg"><label>粘贴岗位需求</label>
        <textarea id="mj" placeholder="粘贴职位描述或需求文本…" style="min-height:120px;padding:10px;border:1px solid var(--b3);border-radius:6px;font-size:13px;width:100%;box-sizing:border-box;">${esc(jd)}</textarea></div>
        <div style="display:flex;gap:8px;margin-top:10px;">
            <button class="btn btn-p" onclick="doMatch()">🔍 开始匹配</button>
            <button class="btn btn-g" onclick="$('#mj').value='';$('#mr').innerHTML=''">清除</button>
        </div>
    </div></div>
    <div id="mr"></div>`;
    if(jd) doMatch();
};
async function doMatch(){
    const jd = ($('#mj')||{}).value;
    if(!jd||!jd.trim()){ toast('请输入职位描述','error'); return; }
    const r = $('#mr'); r.innerHTML = loading();
    try{
        const res = await apiPost('/api/fast-match', {jd_text: jd, limit: 20});
        const matches = Array.isArray(res)?res:(res.matches||res.candidates||[]);
        if(!matches.length){ r.innerHTML = empty('🔍','未找到匹配的候选人','上传更多简历试试'); return; }
        r.innerHTML = `<div style="font-size:13px;color:var(--g5);margin-bottom:10px;">找到 ${matches.length} 位匹配候选人</div>
        <div class="tl"><table><thead><tr><th>候选人</th><th>匹配度</th><th>技能匹配</th><th>当前职位</th><th>公司</th></tr></thead><tbody>
            ${matches.map((m,i)=>{
                const nm = m.candidate_name||m.name||'候选人'+(i+1);
                const sc = m.overall_score||m.score||0;
                const ms = jp(m.matched_skills||[]);
                return `<tr><td style="font-weight:500;">${esc(nm)}</td>
                    <td>${scoreBar(sc)}</td>
                    <td>${ms.length?tags(ms,'t-green'):tag('-','t-gray')}</td>
                    <td>${esc(m.current_role||'-')}</td>
                    <td>${esc(m.current_company||'-')}</td></tr>`;
            }).join('')}
        </tbody></table></div>`;
    }catch(e){ r.innerHTML = empty('❌','匹配失败',e.message); }
}

// 🔍 搜索
let gsType = 'candidate';
P.search = function(ct){
    ct.innerHTML = `
    <div class="tbs" id="st">
        <button class="tb a" onclick="setST(this,'candidate')">👤 候选人</button>
        <button class="tb" onclick="setST(this,'job')">💼 岗位</button>
    </div>
    <div style="display:flex;gap:8px;margin:12px 0;">
        <input type="text" id="sq" placeholder="自然语言搜索…" style="flex:1;padding:8px 12px;border:1px solid var(--b3);border-radius:6px;font-size:13px;outline:none;" onkeydown="if(event.key==='Enter') doSearch()">
        <button class="btn btn-p" onclick="doSearch()">搜索</button>
    </div>
    <div id="sr"></div>`;
};
function setST(el, t){ gsType=t; $$('#st .tb').forEach(e=>e.classList.remove('a')); el.classList.add('a'); }
async function doSearch(){
    const q = ($('#sq')||{}).value;
    if(!q||!q.trim()){ toast('请输入搜索词','error'); return; }
    const r = $('#sr'); r.innerHTML = loading();
    try{
        const data = gsType==='candidate' ? await apiGet('/api/candidates/search/'+encodeURIComponent(q)) : await apiGet('/api/jobs');
        const list = Array.isArray(data)?data:[];
        if(!list.length){ r.innerHTML = empty('🔍','未找到结果'); return; }
        r.innerHTML = `<div style="font-size:13px;color:var(--g5);margin-bottom:10px;">找到 ${list.length} 条结果</div>
        <div class="tl"><table><thead><tr><th>${gsType==='candidate'?'姓名':'职位'}</th><th>${gsType==='candidate'?'当前公司':'公司'}</th><th>${gsType==='candidate'?'职位':'薪资'}</th></tr></thead><tbody>
            ${list.map(d=>`<tr><td>${esc(d.name||d.title||'')}</td><td>${esc(d.current_company||d.company||'-')}</td><td>${esc(d.current_role||d.salary_range||'-')}</td></tr>`).join('')}
        </tbody></table></div>`;
    }catch(e){ r.innerHTML = empty('❌','搜索失败',e.message); }
}

// 📦 批量导入
let _bt = 'resume';
P.batch = function(ct){
    const tabs = {'resume':'📄 简历','job':'💼 职位表'};
    ct.innerHTML = `
    <div class="tbs" id="bt">
        ${Object.entries(tabs).map(([k,v])=>`<button class="tb${k===_bt?' a':''}" onclick="setBT(this,'${k}')">${v}</button>`).join('')}
    </div>
    <div id="bz">${_bt==='resume'?batchZone('resume','上传或拖拽简历到这里','PDF / DOCX / 图片',['.pdf','.docx','.png','.jpg','.zip']):batchZone('job','上传或拖拽职位表','CSV / Excel',['.csv','.xlsx'])}</div>
    <div id="bp" style="margin-top:12px;"></div>`;
};
function setBT(el, t){ _bt=t; $$('#bt .tb').forEach(e=>e.classList.remove('a')); el.classList.add('a'); 
    const z = $('#bz');
    z.innerHTML = t==='resume'?batchZone('resume','上传或拖拽简历到这里','PDF / DOCX / 图片',['.pdf','.docx','.png','.jpg','.zip']):batchZone('job','上传或拖拽职位表','CSV / Excel',['.csv','.xlsx']);
}
function batchZone(t, mt, hint, exts){
    const icon = t==='resume'?'📄':'📊';
    return `<div class="uz" onclick="document.getElementById('fi').click()" ondragover="this.classList.add('dv')" ondragleave="this.classList.remove('dv')" ondrop="hd(event)">
        <div class="uz-i">${icon}</div><div class="uz-t">${mt}</div><div class="uz-h">支持 ${hint}</div>
        <input type="file" id="fi" multiple accept="${exts.join(',')}" style="display:none" onchange="hf(this.files)">
    </div>`;
}
function dlTemplate(){
    const csv = '\ufeff职位名称,公司名称,工作地点,薪资范围,技能要求\nAI工程师,XX科技,杭州,20-40K,"Python, PyTorch"\n产品经理,YY数据,上海,25-45K,"用户研究, 数据分析"';
    const b = new Blob([csv],{type:'text/csv;charset=utf-8'});
    const a = document.createElement('a'); a.href=URL.createObjectURL(b); a.download='职位导入模板.csv'; a.click();
    toast('模板已下载','info');
}
function hd(e){ e.preventDefault(); const z=$('#bz'); if(z)z.querySelector('.uz').classList.remove('dv'); hf(e.dataTransfer.files); }
async function hf(files){
    if(!files||!files.length) return;
    const p = $('#bp'); p.innerHTML = '';
    for(let i=0;i<files.length;i++){
        const f = files[i]; const item = document.createElement('div');
        item.style.cssText='padding:8px 12px;margin-bottom:4px;background:#f5f6f7;border-radius:4px;font-size:12.5px;display:flex;align-items:center;gap:8px;';
        item.innerHTML = '<span class="spinner"></span> '+esc(f.name); p.appendChild(item);
        const fd = new FormData(); fd.append('file', f);
        try{
            const r = await apiUpload('/api/parse', fd);
            item.innerHTML = '<span style="color:#34c759;">✅</span> '+esc(f.name)+' 解析成功'; item.style.background='#e8f5e9';
        }catch(e){
            item.innerHTML = '<span style="color:#ff3b30;">❌</span> '+esc(f.name)+' 失败: '+esc(e.message); item.style.background='#fce4ec';
        }
    }
    toast('处理完成 '+files.length+' 份文件','success');
}

// 📈 数据洞察
P.stats = async function(ct){
    ct.innerHTML = loading();
    try{
        const tr = await apiGet('/api/tracking/stats');
        ct.innerHTML = `
        <div class="sg">
            <div class="sc"><div class="sc-i">👁️</div><div class="sc-v">${tr.views||0}</div><div class="sc-l">总阅读量</div></div>
            <div class="sc"><div class="sc-i">⏱️</div><div class="sc-v">${((tr.dwell_min||0)).toFixed(1)}</div><div class="sc-l">平均停留(分钟)</div></div>
            <div class="sc"><div class="sc-i">👍</div><div class="sc-v">${tr.likes||0}</div><div class="sc-l">认可</div></div>
            <div class="sc"><div class="sc-i">👎</div><div class="sc-v">${tr.dislikes||0}</div><div class="sc-l">不认可</div></div>
        </div>
        <div class="cx"><div class="cx-h">数据处理管线</div><div class="cx-b">
            <div class="pl">
                <div class="pl-s a"><span class="pl-n">1</span> 简历解析</div><span class="pl-ar">→</span>
                <div class="pl-s a"><span class="pl-n">2</span> 结构化提取</div><span class="pl-ar">→</span>
                <div class="pl-s"><span class="pl-n">3</span> 向量嵌入</div><span class="pl-ar">→</span>
                <div class="pl-s"><span class="pl-n">4</span> 智能匹配</div>
            </div>
        </div></div>`;
    }catch(e){ ct.innerHTML = empty('📊','暂无统计数据'); }
};

// ── 初始化 ──
document.addEventListener('DOMContentLoaded', ()=>{
    $('#sbt').addEventListener('click', ()=>{ $('#sb').classList.toggle('o'); $('#sbo').classList.toggle('o'); });
    $('#sbo').addEventListener('click', ()=>{ $('#sb').classList.remove('o'); $('#sbo').classList.remove('o'); });
    $$('.ni').forEach(el=>{ el.addEventListener('click', ()=>nav(el.dataset.p)); });
    const ip = new URLSearchParams(location.search).get('page')||'dashboard';
    nav(ip);


// ── 键盘快捷键 ──
document.addEventListener('keydown', e => {
    if(e.key === 'Escape'){
        const mo = document.querySelector('.mo');
        if(mo) mo.remove();
    }
});

// ── 全局错误处理 ──
window.addEventListener('unhandledrejection', e => {
    console.warn('Unhandled:', e.reason);
    // 不阻止默认行为，让 toast 来处理
});
});
