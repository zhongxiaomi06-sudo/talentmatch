/**
 * useTracking — 嵌入式隐式反馈追踪 Hook v2
 * 
 * 学术权重依据：
 *   0-1s 快速跳过 → -0.2~0     (Lagun et al. 2014, WSDM)
 *   1-3s 中性浏览 → 0           (基线行为)
 *   3-10s 中度兴趣 → +0.1~+0.3  (Yi et al. 2008)
 *   10s+ 高兴趣 → +0.4~+0.6     (Joachims et al. 2005, SIGIR)
 *   查看原文 → +0.5~+0.7         (Buscher et al. 2009, CIKM)
 *   匹配点击 → +0.7              (行为信号)
 *   标记/联系 → +1.0             (显式正反馈)
 */

import { useCallback, useRef, useEffect } from 'react';

const QUEUE_KEY = 'tq';
const FLUSH_MS = 5000;
const MAX_Q = 50;

function uid() {
  try { const u = JSON.parse(localStorage.getItem('talentmatch_auth_user')||'{}'); return u?.username||u?.open_id||''; } catch { return ''; }
}

function enq(e) {
  try {
    const q = JSON.parse(sessionStorage.getItem(QUEUE_KEY)||'[]');
    q.push({...e,ts:Date.now()});
    while(q.length>MAX_Q) q.shift();
    sessionStorage.setItem(QUEUE_KEY,JSON.stringify(q));
  } catch {}
}

function flush() {
  try {
    const q = JSON.parse(sessionStorage.getItem(QUEUE_KEY)||'[]');
    if(!q.length) return;
    sessionStorage.setItem(QUEUE_KEY,'[]');
    const u = uid();
    fetch('/api/tracking/batch',{
      method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(q.map(e=>({...e,user_id:e.user_id||u}))),
    }).catch(()=>{});
  }catch{}
}

function flushBeacon() {
  try {
    const q = JSON.parse(sessionStorage.getItem(QUEUE_KEY)||'[]');
    if(!q.length) return;
    const u = uid();
    navigator.sendBeacon('/api/tracking/batch',new Blob([JSON.stringify(q.map(e=>({...e,user_id:e.user_id||u})))],{type:'application/json'}));
    sessionStorage.setItem(QUEUE_KEY,'[]');
  }catch{}
}

export function initTracking() {
  const iv = setInterval(flush,FLUSH_MS);
  window.addEventListener('beforeunload',flushBeacon);
  return ()=>{clearInterval(iv);window.removeEventListener('beforeunload',flushBeacon);flushBeacon();};
}

/** 记录任意事件 */
export function trackEvent(ty,id,ev,dur=0,detail={}) {
  enq({entity_type:ty,entity_id:String(id||''),event_type:ev,duration:dur,detail:{...detail}});
}

/** 行级悬停追踪: 返回 {onMouseEnter,onMouseLeave} 加到行元素上 */
export function useDwell(ty,id) {
  const t=useRef(null),r=useRef(false);
  const enter=useCallback(()=>{t.current=Date.now();r.current=false;},[ty,id]);
  const leave=useCallback(()=>{
    if(t.current){const s=(Date.now()-t.current)/1000;if(s>=1&&!r.current){r.current=true;trackEvent(ty,id,'dwell',Math.round(s));}}
    t.current=null;
  },[ty,id]);
  return {onMouseEnter:enter,onMouseLeave:leave};
}

/** 弹窗/详情停留追踪: visible=true开始,false上报 */
export function useView(ty,id,visible) {
  const t=useRef(null);
  useEffect(()=>{
    if(visible){t.current=Date.now();}
    else if(t.current){const s=(Date.now()-t.current)/1000;if(s>=1)trackEvent(ty,id,'view',Math.round(s));t.current=null;}
  },[visible,ty,id]);
}

/** 点击追踪 */
export function useClickCb(ty,id,ev) {
  return useCallback(()=>trackEvent(ty,id,ev),[ty,id,ev]);
}

/** 隐式反馈权重复读 */
export function implicitWeight(s) {
  if(s>=10) return {weight:'+0.4~+0.6',label:'高兴趣',color:'#52c41a',ref:'Joachims 2005'};
  if(s>=5)  return {weight:'+0.1~+0.3',label:'中度兴趣',color:'#1677ff',ref:'Yi et al. 2008'};
  if(s>=2)  return {weight:'0',label:'中性浏览',color:'#8c8c8c',ref:'基线'};
  return {weight:'-0.2~0',label:'跳过',color:'#ff4d4f',ref:'Lagun 2014'};
}
