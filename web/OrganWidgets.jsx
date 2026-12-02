import React,{useRef,useState,useEffect,Suspense,lazy} from 'react';
import {MagicCard} from '@/components/ui/magic-card';
import {SkelRows} from '@/components/ui/skeleton';
import {usePoll,Bar} from './ui.jsx';
const Hist=lazy(()=>import('./Charts.jsx'));

// Радиальный гейдж на реальном значении (0..100), плавная анимация.
function Gauge({v,label,unit}){
  const R=30,C=2*Math.PI*R,val=Math.max(0,Math.min(100,v||0)),off=C-C*val/100;
  const col=val>85?'#ff6b6b':val>60?'#f6c454':'#2dd4bf';
  return(<div className="relative shrink-0" style={{width:76,height:76}}>
    <svg width="76" height="76"><circle cx="38" cy="38" r={R} stroke="rgba(255,255,255,.1)" strokeWidth="6" fill="none"/>
      <circle cx="38" cy="38" r={R} stroke={col} strokeWidth="6" fill="none" strokeLinecap="round"
        strokeDasharray={C} strokeDashoffset={off} transform="rotate(-90 38 38)" style={{transition:'stroke-dashoffset .6s ease'}}/></svg>
    <div className="absolute inset-0 flex flex-col items-center justify-center">
      <span className="font-mono text-[1rem] leading-none">{v==null?'—':Math.round(val)}</span>
      <span className="text-[.55rem] text-white/45 mt-0.5">{label}{unit||'%'}</span></div></div>);
}
const ADV=[['GLM','стоит','#2dd4bf'],['Opus','стоит','#8b8bff'],['gpt-oss-120b','по вызову','#f6c454'],['критик','warm','#57e389']];

export default function OrganWidgets(){
  const [m,merr]=usePoll('/api/pc-metrics',5000);
  const hr=useRef([]);const [hd,setHd]=useState([]);
  useEffect(()=>{if(!m)return;const v=m.vram_total_gb?m.vram_used_gb/m.vram_total_gb*100:null;
    hr.current=[...hr.current,{cpu:m.cpu_percent,gpu:m.gpu_percent,ram:m.ram_percent,vram:v}].slice(-60);setHd(hr.current)},[m]);
  const [a]=usePoll('/api/nox/agents',8000);
  const ag=a&&a.agents?Object.entries(a.agents):[];
  const tr=ag.filter(([k])=>/train|sleep|reflect|mem-keeper/.test(k));
  const vram=m&&m.vram_total_gb?m.vram_used_gb/m.vram_total_gb*100:null;
  return(<div className="p-2 overflow-y-auto h-full space-y-3">
    <MagicCard className="rounded-xl p-2.5 glassc" gradientColor="#4a1606"><div className="h mb-2">Тело</div>
      {!m&&!merr?<SkelRows n={4}/>:<><div className="flex items-center gap-3 mb-1.5">
        <Gauge v={m&&m.gpu_percent} label="GPU"/>
        <div className="flex-1 space-y-1.5">
          <Bar label="CPU" v={m&&m.cpu_percent} sub={m&&m.cpu_temperature_c!=null?m.cpu_temperature_c+'°':''}/>
          <Bar label="RAM" v={m&&m.ram_percent} sub={m?m.ram_used_gb+'/'+m.ram_total_gb+' ГБ':''}/>
          <Bar label="VRAM" v={vram} sub={m?m.vram_used_gb+'/'+m.vram_total_gb+' ГБ':''}/></div></div>
        {m&&m.gpu_temperature_c!=null&&<div className="text-[.62rem] text-white/45">GPU {m.gpu_temperature_c}° · {m.gpu&&m.gpu.name}</div>}
        {hd.length>1&&<Suspense fallback={null}><Hist data={hd}/></Suspense>}</>}</MagicCard>

    <MagicCard className="rounded-xl p-2.5 glassc" gradientColor="#063a4a"><div className="h mb-1.5">Совет</div>
      <div className="space-y-1">{ADV.map(([n,s,c])=><div key={n} className="flex items-center gap-2 text-[.78rem]">
        <i className="w-1.5 h-1.5 rounded-full" style={{background:c,boxShadow:'0 0 6px '+c}}/>
        <span className="flex-1">{n}</span><span className="font-mono text-[.66rem] text-white/50">{s}</span></div>)}</div></MagicCard>

    <MagicCard className="rounded-xl p-2.5 glassc" gradientColor="#4a1606"><div className="h mb-1.5">Обучение</div>
      <div className="text-[.78rem] space-y-1"><div className="flex justify-between"><span className="text-white/60">Фаза</span>
        <span className="font-mono text-amber-soft">{a?a.phase:'н/д'}</span></div>
        {tr.map(([k,v])=><div key={k} className="flex justify-between"><span className="text-white/60">{k}</span>
          <span className="font-mono">{v.status}</span></div>)}{!a&&<div className="text-white/35">н/д</div>}</div></MagicCard>

    <MagicCard className="rounded-xl p-2.5 glassc" gradientColor="#4a1606"><div className="h mb-1.5">Процессы {a?'· '+ag.length:''}</div>
      <div className="text-[.74rem] space-y-0.5 max-h-56 overflow-y-auto">
        {a&&<div className="flex justify-between text-white/60"><span>чат занят</span><span>{a.chat_busy?'да':'нет'}</span></div>}
        {ag.map(([k,v])=><div key={k} className="flex items-center gap-1.5">
          <i className={'w-1.5 h-1.5 rounded-full '+(v.status==='RUNNING'?'bg-amber animate-pulse':'bg-red-500')}/>
          <span className="truncate flex-1">{k}</span><span className="text-white/35 text-[.62rem]">{v.interval_s}с</span></div>)}
        {!a&&<div className="text-white/35">н/д</div>}</div></MagicCard></div>);
}
