import { useEffect, useState } from 'react';
import { RadioTower, LayoutDashboard, ScrollText, Settings2, ShieldCheck, Radio, X, ExternalLink, ChevronRight } from 'lucide-react';
import { useWebSocket } from './hooks/useWebSocket';
import { api, action, startVideo } from './services/api';
import SystemStatus from './components/SystemStatus';
import OperatorControls from './components/OperatorControls';
import VideoFeed from './components/VideoFeed';
import TargetList from './components/TargetList';
import TargetPanel from './components/TargetPanel';
import TrajectoryView from './components/TrajectoryView';
import SimulationPanel from './components/SimulationPanel';
import EventLog from './components/EventLog';

const empty={targets:[],events:[],video:{frame:null,width:960,height:540},status:{running:false,mode:'demo',fps:0,inference_ms:0,active_targets:0,prediction_horizon:1.5,detector:'MOCK'},simulation:{active:false,enabled:true,position:[.5,.5]}};
export default function App(){
  const {snapshot,setSnapshot,connection}=useWebSocket();
  const data=snapshot||empty, connected=connection==='connected';
  const [mode,setMode]=useState('demo'),[focusId,setFocusId]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[clock,setClock]=useState(new Date()),[settings,setSettings]=useState(false),[paths,setPaths]=useState(true),[confidence,setConfidence]=useState(true);
  useEffect(()=>{const timer=setInterval(()=>setClock(new Date()),1000);return()=>clearInterval(timer);},[]);
  const target=data.targets.find(t=>t.id===focusId)||null;
  async function perform(fn){setBusy(true);setError('');try{const result=await fn();if(result?.targets)setSnapshot(result);return result;}catch(e){setError(e.message);}finally{setBusy(false);}}
  function onAction(id,name){return perform(()=>action(id,name));}
  function onSelect(t){if(busy||!connected)return;setFocusId(t.id);if(['TRACKING','REJECTED','RELEASED','LOCKED'].includes(t.state)&&t.visible&&!busy)onAction(t.id,'select');}
  async function onUpload(file){await perform(async()=>{const form=new FormData();form.append('file',file);const result=await api('/video/upload',{method:'POST',body:form});return startVideo('upload',result.upload_id);});}
  async function onExport(){await perform(async()=>{const events=await api('/events?limit=1000');const url=URL.createObjectURL(new Blob([JSON.stringify(events,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download='aeris-events-'+new Date().toISOString().slice(0,10)+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});}
  return <div className="app-shell">
    <aside className="rail"><a className="brand-mark" href="#" aria-label="Aeris home"><RadioTower size={25}/></a><div className="rail-nav"><button className="rail-button active" aria-label="Overview" title="Overview" onClick={()=>window.scrollTo({top:0,behavior:'smooth'})}><LayoutDashboard size={20}/></button><button className="rail-button" aria-label="Activity log" title="Activity log" onClick={()=>document.getElementById('event-log').scrollIntoView({behavior:'smooth'})}><ScrollText size={20}/></button><button className="rail-button" aria-label="Display settings" title="Display settings" onClick={()=>setSettings(true)}><Settings2 size={20}/></button></div><div className="rail-bottom"><ShieldCheck size={20}/><span className="avatar">OP</span></div></aside>
    <div className="workspace"><header className="topbar"><div className="wordmark">AERIS<span>OBSERVATION SYSTEM</span></div><div className="topbar-right"><span className={'connection-pill '+(connected?'':'offline')}><i className="tiny-dot"/>{connected?'SYSTEM CONNECTED':connection.toUpperCase()}</span><span className="top-divider"/><time className="clock">{clock.toLocaleTimeString('en-GB')}<small>LOCAL</small></time></div></header>
    <main><div className="breadcrumbs">WORKSPACE <ChevronRight size={12}/> Operations <ChevronRight size={12}/><span>Live monitoring</span></div>
      <div className="page-heading"><div><div className="heading-kicker"><i className="tiny-dot teal"/> AIRSPACE AWARENESS</div><h1>Observation dashboard<span>.</span></h1><p>Detect, understand, and track. Keep a human in the loop.</p></div><div className="station-id"><Radio size={16}/><div>LOCAL STATION<small>NODE 01 · {data.status.mode==='demo'?'SIMULATION':'VIDEO INPUT'}</small></div></div></div>
      {(error||data.status.error)&&<div className="error-banner" role="alert"><span>{error||data.status.error}</span>{error&&<button aria-label="Dismiss error" onClick={()=>setError('')}><X size={16}/></button>}</div>}
      {!connected&&<div className="connection-banner" role="status">Connecting to the vision backend. {snapshot?'Displayed data may be stale.':'Start FastAPI on port 8000 to begin.'}</div>}
      <SystemStatus status={data.status} connected={connected}/>
      <div className="section-toolbar"><div><h2>Live operations</h2><span className="separator-dot"/><span>{data.status.mode==='demo'?'Simulation environment':'Video observation'}</span></div><OperatorControls mode={mode} setMode={setMode} status={data.status} busy={busy} connected={connected} onStart={()=>perform(()=>startVideo(mode))} onStop={()=>perform(()=>api('/video/stop',{method:'POST'}))} onUpload={onUpload}/></div>
      <div className="operations-grid"><div className="observation-column"><VideoFeed snapshot={data} onSelect={onSelect} paths={paths} confidence={confidence} connected={connected} onError={setError}/><div className="analysis-grid"><TrajectoryView target={target} width={data.video.width} height={data.video.height}/><SimulationPanel simulation={data.simulation} connected={connected}/></div></div><div className="review-column"><TargetList targets={data.targets} focusId={focusId} onSelect={onSelect} disabled={!connected||busy}/><TargetPanel target={target} busy={busy} connected={connected} onAction={onAction}/><div className="human-notice"><ShieldCheck size={17}/><p><strong>Human-controlled monitoring</strong>Every tracking confirmation requires an operator. Response is simulated on screen.</p></div></div></div>
      <EventLog events={data.events} onExport={onExport}/>
      <footer><span><i className="tiny-dot teal"/>AERIS / LOCAL DEVELOPMENT MVP</span><span>Image-space monitoring<span className="footer-dot">·</span>No physical actuator connected</span></footer>
    </main></div>
    {settings&&<div className="modal-backdrop" onClick={()=>setSettings(false)}><section className="settings-dialog panel" role="dialog" aria-modal="true" aria-label="Display settings" onClick={e=>e.stopPropagation()} onKeyDown={e=>{if(e.key==='Escape')setSettings(false);}}><div className="panel-title"><div><Settings2 size={18}/><h2>Display settings</h2></div><button className="icon-button" autoFocus aria-label="Close settings" onClick={()=>setSettings(false)}><X size={18}/></button></div><div className="settings-body"><label><div><strong>Trajectory overlays</strong><span>Show observed and predicted paths.</span></div><input type="checkbox" checked={paths} onChange={e=>setPaths(e.target.checked)}/></label><label><div><strong>Confidence labels</strong><span>Show detector confidence on video.</span></div><input type="checkbox" checked={confidence} onChange={e=>setConfidence(e.target.checked)}/></label><p>Configure model weights, prediction horizon, inference size, and frame rate in <code>backend/.env</code>, then restart the backend.</p><a href="http://127.0.0.1:8000/docs" target="_blank" rel="noreferrer" className="text-button">Open API documentation <ExternalLink size={14}/></a></div></section></div>}
  </div>;
}

