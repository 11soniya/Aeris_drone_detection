import { useEffect, useRef } from 'react';
import { Expand, Video, Radio, EyeOff } from 'lucide-react';
import DetectionOverlay from './DetectionOverlay';

export default function VideoFeed({snapshot, onSelect, paths, confidence, connected, onError}) {
  const canvas = useRef(null), container = useRef(null);
  const {video,targets,status}=snapshot;
  useEffect(()=>{
    if(!video.frame) {
      const ctx=canvas.current?.getContext('2d');
      ctx?.clearRect(0,0,video.width,video.height);
      return;
    }
    let cancelled=false;
    const image=new Image();
    image.onload=()=>{if(!cancelled) canvas.current?.getContext('2d')?.drawImage(image,0,0,video.width,video.height);};
    image.src='data:image/jpeg;base64,'+video.frame;
    return ()=>{cancelled=true;};
  },[video.frame,video.width,video.height]);
  return <section className="panel video-panel" ref={container}>
    <div className="panel-title"><div><Video size={16}/><h2>Live observation</h2><span className="tag">{status.mode==='demo'?'DEMO FEED':status.mode.toUpperCase()}</span></div><button className="icon-button" title="Fullscreen video" aria-label="Fullscreen video" onClick={()=>{const p=document.fullscreenElement?document.exitFullscreen():container.current.requestFullscreen();p?.catch(()=>onError('Fullscreen is unavailable in this browser.'));}}><Expand size={16}/></button></div>
    <div className="video-stage" style={{aspectRatio:video.width+'/'+video.height}}>
      <canvas ref={canvas} width={video.width} height={video.height} aria-label={status.mode==='demo'?'Synthetic moving drone scene':'Video source'}/>
      <div className="video-vignette"/>
      <div className="feed-caption"><span><i className={'tiny-dot '+(connected&&status.running?'teal':'amber')}/>{connected?(status.running?'LIVE':'STANDBY'):'CONNECTION LOST'}</span><span>CAM 01 / {video.width} × {video.height}</span></div>
      {video.frame && <DetectionOverlay targets={targets} width={video.width} height={video.height} onSelect={onSelect} paths={paths} confidence={confidence} disabled={!connected}/>}
      {!video.frame && <div className="empty-video"><Radio size={36}/><strong>{status.error?'Source unavailable':status.running?'Acquiring video…':'Observation on standby'}</strong><span>{status.error?'Review the error above or switch to Demo.':'Start a source to begin monitoring.'}</span></div>}
      {!connected && video.frame && <div className="stale-banner"><EyeOff size={15}/> Stale frame · operator controls disabled</div>}
      <div className="feed-bottom"><span>{status.mode==='demo'?'SYNTHETIC SCENE · NO LIVE CAMERA':'IMAGE-SPACE OBSERVATION'}</span><span>+ X → / + Y ↓</span></div>
      <div className="center-mark"/>
    </div>
    <div className="video-legend"><span><i className="legend-line"/>Observed path</span><span><i className="legend-line dashed"/>Estimated trajectory</span><span className="push-right">Click a track to inspect</span></div>
  </section>;
}

