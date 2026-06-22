// === 简历采集助手 v2.0 ===
// 自动识别TTC Sourcing/招聘网站API数据 → 导入TalentMatch

(function() {
    'use strict';
    
    const TALENTMATCH_API = 'https://yorkteam.cn/api/candidates';
    
    // ====== 平台识别 ======
    const PLATFORMS = [
        {match: 'zhipin.com', name: 'BOSS直聘'},
        {match: 'maimai.cn', name: '脉脉'},
        {match: 'liepin.com', name: '猎聘'},
        {match: 'linkedin.com', name: '领英'},
        {match: 'ttcadvisory.com/app/sourcing', name: 'TTC Sourcing'},
    ];
    
    function getPlatform() {
        const url = window.location.href;
        for (const p of PLATFORMS) {
            if (url.includes(p.match)) return p.name;
        }
        return null;
    }
    
    // ====== TTC Sourcing 候选人解析 ======
    function parseTTCandidates() {
        const text = document.body.innerText;
        const lines = text.split('\n');
        const candidates = [];
        
        let i = 0;
        while (i < lines.length) {
            const line = lines[i].trim();
            
            if (line === 'LinkedIn' || line === 'Bonjour' || line === 'Paper') {
                const source = line;
                i++;
                
                // 跳过编号行（01, 02等）
                if (i < lines.length && /^\d+$/.test(lines[i].trim())) i++;
                
                if (i < lines.length) {
                    const name = lines[i].trim();
                    // 验证是候选人名字
                    if (name && name.length < 25 && !name.includes('·') && !name.startsWith('TTC') 
                        && !name.startsWith('Mia') && !name.startsWith('公共') && !name.startsWith('我的')
                        && !name.startsWith('收藏') && !name.startsWith('新建') && !name.startsWith('对话')
                        && !name.startsWith('描述') && !name.startsWith('按') && !name.startsWith('搜索')
                        && !name.startsWith('来源') && !name.startsWith('库内') && !name.startsWith('为你')
                        && !name.startsWith('导出') && !name.startsWith('温馨提示') && !name.startsWith('网络')
                        && name !== 'Java' && name !== 'jave' && name !== 'AI') {
                        
                        const c = {source, name, company: '', title: '', experience: '', education: '', location: ''};
                        i++;
                        
                        // 读取公司·职位等信息
                        while (i < lines.length) {
                            const l = lines[i].trim();
                            if (l === 'LinkedIn' || l === 'Bonjour' || l === 'Paper') break;
                            
                            if (l.includes('·') && !c.company) {
                                const parts = l.split('·');
                                c.company = parts[0].trim();
                                c.title = parts.slice(1).join('·').trim();
                            } else if (/^\d+年/.test(l) && !c.experience) {
                                c.experience = l;
                            } else if ((l.includes('硕士') || l.includes('本科') || l.includes('博士')) && !c.education) {
                                c.education = l;
                            } else if (!c.location && (l.includes('北京') || l.includes('上海') || l.includes('杭州') 
                                || l.includes('深圳') || l.includes('Hangzhou') || l.includes('China'))) {
                                c.location = l;
                            }
                            i++;
                        }
                        
                        candidates.push(c);
                        continue;
                    }
                }
            }
            i++;
        }
        
        return candidates;
    }
    
    // ====== 导入到TalentMatch ======
    async function importToTalentMatch(candidates) {
        let success = 0, fail = 0;
        
        for (const c of candidates) {
            if (!c.name) continue;
            
            const years = c.experience ? (parseInt(c.experience.match(/\d+/)?.[0]) || 0) : 0;
            
            const payload = {
                name: c.name,
                current_role: (c.title || '').substring(0, 200),
                current_company: (c.company || '').substring(0, 200),
                years_experience: years,
                skills: JSON.stringify([]),
                education: JSON.stringify(c.education ? [c.education] : []),
                source: 'tt_sourcing'
            };
            
            try {
                const r = await fetch(TALENTMATCH_API, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload)
                });
                if (r.ok) success++;
                else fail++;
            } catch(e) {
                fail++;
            }
        }
        
        return {total: candidates.length, success, fail};
    }
    
    // ====== 监听页面变化（自动识别候选人数据变化） ======
    let lastText = '';
    let importTimer = null;
    
    function checkForNewCandidates() {
        const platform = getPlatform();
        if (platform !== 'TTC Sourcing') return;
        
        const currentText = document.body.innerText;
        if (currentText === lastText) return; // 没有变化
        
        // 检查是否有新的候选人数据
        if (currentText.includes('LinkedIn') && currentText.includes('为你找到')) {
            const candidates = parseTTCandidates();
            if (candidates.length > 0) {
                console.log(`[采集助手] TTC系统: 发现${candidates.length}个候选人`);
                
                // 保存到localStorage
                const key = `__tt_${Date.now()}`;
                localStorage.setItem(key, JSON.stringify({
                    candidates: candidates,
                    time: new Date().toISOString(),
                    url: window.location.href
                }));
                
                // 延迟导入，避免频繁请求
                clearTimeout(importTimer);
                importTimer = setTimeout(async () => {
                    const result = await importToTalentMatch(candidates);
                    console.log(`[采集助手] ✅ 导入TalentMatch: ${result.success}/${result.total}`);
                    
                    // 显示通知
                    const toast = document.createElement('div');
                    toast.style.cssText = 'position:fixed;bottom:20px;right:20px;background:#52c41a;color:#fff;padding:12px 20px;border-radius:8px;z-index:99999;font-size:14px;box-shadow:0 4px 12px rgba(0,0,0,0.15)';
                    toast.textContent = `✅ 已导入${result.success}个候选人到人才库`;
                    document.body.appendChild(toast);
                    setTimeout(() => toast.remove(), 4000);
                }, 2000);
            }
        }
        
        lastText = currentText;
    }
    
    // ====== 招聘网站数据拦截（原有功能） ======
    const GEEK_API_KEYWORDS = [
        'geek', 'resume', 'search', 'list', 'profile',
        'contact', 'candidate', 'job', 'position',
        'get-resume-detail', 'getGeekInfo', 'geekCard',
        'searchJob', 'jobList', 'recommend',
        'hotJob', 'jobDetail', 'wanted', '招聘',
        'gj/flower', 'gj/geek', 'gj/recommend',
    ];
    
    function shouldCapture(url) {
        // Avoid recursively capturing our own backend requests.
        if (url.includes('yorkteam.cn/api/')) return null;
        const platform = getPlatform();
        if (platform === 'TTC Sourcing') return false; // TTC走页面解析
        if (!platform) return null;
        return GEEK_API_KEYWORDS.some(kw => url.includes(kw)) ? platform : null;
    }
    
    async function sendToBackend(platform, url, data) {
        try {
            const key = `__resume__${Date.now()}_${Math.random().toString(36).slice(2,6)}`;
            localStorage.setItem(key, JSON.stringify({
                platform, url, data, time: new Date().toISOString()
            }));
            await fetch('https://yorkteam.cn/api/collect/resume', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({platform, url, data, timestamp: new Date().toISOString()})
            });
        } catch(e) {}
    }
    
    // 拦截fetch
    const origFetch = window.fetch;
    window.fetch = async function(...args) {
        const response = await origFetch.apply(this, args);
        const url = typeof args[0] === 'string' ? args[0] : (args[0]?.url || '');
        const platform = shouldCapture(url);
        if (platform) {
            try {
                const clone = response.clone();
                const data = await clone.json();
                console.log(`[采集] ${platform}:`, url.substring(0,80));
                sendToBackend(platform, url, data);
            } catch(e) {}
        }
        return response;
    };
    
    // 拦截XHR
    const OrigXHR = window.XMLHttpRequest;
    const ProxyXHR = function() {
        const xhr = new OrigXHR();
        xhr.addEventListener('readystatechange', function() {
            if (this.readyState === 4 && this.status === 200) {
                const platform = shouldCapture(this.responseURL);
                if (platform) {
                    try {
                        const ct = this.getResponseHeader('content-type') || '';
                        if (!ct.includes('application/json')) return;
                        const data = JSON.parse(this.responseText);
                        console.log(`[采集] ${platform}:`, this.responseURL.substring(0,80));
                        sendToBackend(platform, this.responseURL, data);
                    } catch(e) {}
                }
            }
        });
        return xhr;
    };
    ProxyXHR.prototype = OrigXHR.prototype;
    window.XMLHttpRequest = ProxyXHR;
    
    // ====== 启动 ======
    // 监听页面变化，自动检测TTC候选人
    setInterval(checkForNewCandidates, 3000);

    // 页面变化时也检查（document.body 在 document_start 可能尚未创建）
    const observer = new MutationObserver(() => {
        checkForNewCandidates();
    });
    function startObserver() {
        if (document.body) {
            observer.observe(document.body, {childList: true, subtree: true, characterData: true});
        } else {
            setTimeout(startObserver, 100);
        }
    }
    startObserver();

    console.log('[✅ 采集助手 v2.0] 已启动（自动识别TTC候选人 + 招聘网站拦截）');
})();
