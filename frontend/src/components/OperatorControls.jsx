import { useRef } from 'react';
import { Play, Square, Upload, FlaskConical, ChevronDown } from 'lucide-react';
export default function OperatorControls({mode,setMode,status,busy,connected,onStart,onStop,onUpload}) {
  const file=useRef(null), switching=mode!==status.mode;
  return <div className="source-controls"><div className="source-select"><FlaskConical size={15}/><select aria-label="Video source" value={mode} onChange={e=>setMode(e.target.value)} disabled={busy}><option value="demo">Simulation feed</option><option value="webcam">Webcam · device 0</option><option value="upload">Uploaded video</option></select><ChevronDown size={12}/></div>
    <input ref={file} type="file" accept=".mp4,.mov,.avi,.mkv,.webm" hidden onChange={e=>{const f=e.target.files?.[0];if(f)onUpload(f);e.target.value='';}}/>
    {mode==='upload'&&<button className="secondary-button" disabled={busy||!connected} onClick={()=>file.current.click()}><Upload size={15}/>Upload video</button>}
    {status.running&&!switching?<button className="secondary-button stop-button" disabled={busy||!connected} onClick={onStop}><Square size={12}/>{busy?'Please wait…':'Stop monitoring'}</button>:<button className="primary-button" disabled={busy||!connected||mode==='upload'} onClick={onStart}><Play size={14}/>{busy?'Starting…':switching?'Switch source':'Start monitoring'}</button>}
  </div>;
}

