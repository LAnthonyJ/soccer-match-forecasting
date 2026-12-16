import {useState} from 'react'
import {fmtTime,nameOf,pct,type FanBoard,type Fixture,type GameSlot} from './data'
import './Archive.css'

const stored='epl.favourites.v1'
function saved():string[]{
  try { const x=JSON.parse(localStorage.getItem(stored)||'[]'); return Array.isArray(x)?x.filter(s=>typeof s==='string'):[] } catch { return [] }
}
function save(url:string,name:string){
  const a=document.createElement('a')
  a.download=name; a.href=url; a.click()
}
function calendar([id,h,a,k,r]:GameSlot){
  if(!k)return
  const utc=(d:Date)=>d.toISOString().replace(/[-:]/g,'').split('.')[0]+'Z'
  const fields=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Anthony//EPL//EN','BEGIN:VEVENT',
    'UID:'+id+'@lanthonyj.github.io','SEQUENCE:'+r,'DTSTAMP:'+utc(new Date()),'DTSTART:'+utc(new Date(k)),
    'DURATION:PT2H','SUMMARY:'+(h+' v '+a).replace(/[\r\n,;]/g,' '),'END:VEVENT','END:VCALENDAR','']
  save('data:text/calendar;charset=utf-8,'+encodeURIComponent(fields.join('\r\n')),id+'.ics')
}
export function Watch({data,now,teams}:{data:FanBoard;now:number;teams:boolean}){
  const [clubs,setClubs]=useState(saved),[warning,warn]=useState(false)
  const age=(now-Date.parse(data.updated_at))/3600000
  const slots=data.schedule||[]
  const names=Array.from(new Set(slots.flatMap(m=>[m[1],m[2]]))).sort()
  function toggle(team:string){
    const next=clubs.includes(team)?clubs.filter(c=>c!==team):[...clubs,team]
    setClubs(next)
    try{localStorage.setItem(stored,JSON.stringify(next))}catch{warn(true)}
  }
  return <aside className="watch">
    <div className={age>6?'delay':''}><b>{age>24?'历史快照 · 暂停实时预览':age>6?'更新延迟':'数据快照'}</b>　{fmtTime(data.updated_at)}<br/>最新确认比分 {data.latest_confirmed_score_date||'暂无'} {data.sync_status==='partial'&&' · 部分来源未更新'} {data.settled_through&&data.settled_through!==data.latest_confirmed_score_date&&' · 全部结算至 '+data.settled_through}</div>
    {teams&&names.length>0&&<details><summary>我的球队 · {clubs.length?clubs.join(' / '):'收藏球队与导出日历'}</summary>
    <p>本机保存 · 仅显示开球时间已核实的赛程。改期后请重新导出。{warning&&'浏览器暂不允许持久保存。'}</p>
    {names.map(t=><button key={t} aria-pressed={clubs.includes(t)} onClick={()=>toggle(t)}>{t}</button>)}
    {clubs.map(t=>{
      const games=slots.filter(m=>(m[1]===t||m[2]===t)&&m[3]).sort((a,b)=>Date.parse(a[3]!)-Date.parse(b[3]!))
      const last=games.filter(m=>m[5]!=null).slice(-2),next=games.filter(m=>m[5]==null&&Date.parse(m[3]!)>now).slice(0,1)
      return <section key={t}><strong>{t}</strong>
        {[...last,...next].map(m=><div key={m[0]}><a href={'#/match/'+m[0]}>{fmtTime(m[3])} · {m[1]} {m[5]!=null?m[5]+'–'+m[6]:'vs'} {m[2]}</a>
        {m[5]==null&&<button onClick={()=>calendar(m)}>保存日历</button>}</div>)}
        {!next.length&&<p>暂无已核实的下一场赛程</p>}</section>
    })}</details>}
  </aside>
}

export function Replay({f,scheduled}:{f:Fixture;scheduled:boolean}){
  const [message,set]=useState('')
  const q=new URLSearchParams(location.hash.split('?')[1]).get('receipt')
  const r=q?[f.frozen_record,...f.superseded||[]].find(x=>x?.hash===q):f.frozen_record
  const url=location.href.split('#')[0]+'#/match/'+encodeURIComponent(f.id)+(r?'?receipt='+r.hash:'')
  const title=nameOf(f,'home')+' vs '+nameOf(f,'away')
  const status=r?({verified:'公开见证已核验',late:'见证晚到 · 不计分',superseded:'已改期 · 原记录失效',recorded:'见证待复核',pending:'未获公开见证 · 不计分'}[r.witness_status||'pending']||'待核验'):''
  const p=r||(scheduled&&!q?f.prediction:null)
  const line=p?'主胜 '+pct(p.a[0])+'　平 '+pct(p.a[1])+'　客胜 '+pct(p.a[2]):''
  function image(){
    const c=document.createElement('canvas'); c.width=1180;c.height=530
    const g=c.getContext('2d');if(!g)return
    g.fillStyle='#102e35';g.fillRect(0,0,c.width,c.height)
    ;['EPL   /   '+(r?'T−24h 冻结 · '+status:'动态预览 · 可能更新'),title,fmtTime(r?.kickoff||f.kickoff_utc),line,
      '数据截止 '+fmtTime(p?.cutoff)+' · '+p?.model_version, r?'SHA-256  '+r.hash:'Anthony · EPL Matchdesk'].forEach((s,i)=>{
      g.font=i===1?'bold 54px sans-serif':i===3?'bold 41px sans-serif':i===5?'20px monospace':'29px sans-serif'
      g.fillStyle=i===0||i===3?'#8ee5c0':'#fff';g.fillText(s,56,66+i*79,1068)
    });save(c.toDataURL(),f.id+'.png')
  }
  return <section className="replay">
    <strong>{r?'赛前冻结 · T−24h':q?'此批次没有对应的冻结记录':scheduled?'赛前资料':'本场没有可回看的冻结预测'}</strong>
    {r&&<><div className="frozen-odds">{r.a.map((v,i)=><span key={i}>{['主胜','平局','客胜'][i]}<b>{pct(v)}</b></span>)}</div>
    <p>{status} · 修订 {r.revision}</p>
    <p>开球 {fmtTime(r.kickoff)} · 截止 {fmtTime(r.cutoff)} · 冻结 {fmtTime(r.frozen)}</p>
    <details><summary>核验原始记录</summary><code>{r.model_version}</code><br/><code>{r.hash}</code><br/>{r.evidence&&<a href={r.evidence} target="_blank" rel="noopener">GitHub 见证 · {fmtTime(r.witnessed)} ↗</a>}</details>
    {r.score&&!f.source_conflict?<p>{r.score.correct?'最高概率选项命中':'最高概率选项未命中'} · 单场对数损失 {r.score.log_loss.toFixed(4)} · Brier {r.score.brier.toFixed(4)}。分数越低越好。</p>:<p>尚无有效评分。{f.source_conflict?'比分冲突，暂停结算。':''}</p>}</>}
    {f.superseded?.map(x=><p key={x.hash}><a href={'#/match/'+f.id+'?receipt='+x.hash}>改期前修订 {x.revision} · 已失效</a></p>)}
    {f.result_history?.map(([at,v])=><p key={at}>{fmtTime(at)} · 比分记录 {v.join('–')}</p>)}
    {p&&<p>来源 · 足球模型 A。最高概率仅代表相对排序。</p>}
    {!q&&f.observations&&f.observations.length>1&&f.observations.filter(o=>!r||o.model_version===r.model_version).map(o=><div key={o.hours}>T−{o.hours}h · {fmtTime(o.observed)} · {o.model_version} · 主 / 平 / 客 {o.a.map(pct).join(' / ')}</div>)}
    {p&&f.observations&&f.observations.length>1&&<p>仅展示实采时点。缺少的时点不补算，只有 T−24h 可计分。</p>}
    <button onClick={async()=>{try{await navigator.clipboard.writeText(url);set('已复制比赛链接')}catch{set(url)}}}>复制比赛链接</button>
    {p&&<button onClick={image}>保存分享卡</button>}<span role="status">{message}</span>
  </section>
}
