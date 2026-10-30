import { ScanLine, ChevronRight, Radio } from 'lucide-react';
import { trackColor } from './DetectionOverlay';
export function StateBadge({state}) {return <span className={'state-badge state-'+state.toLowerCase()}>{state==='AWAITING_CONFIRMATION'?'PENDING REVIEW':state.replaceAll('_',' ')}</span>;}
export default function TargetList({targets, focusId, onSelect, disabled}) {
  return <section className="panel targets-panel"><div className="panel-title"><div><ScanLine size={16}/><h2>Detected objects</h2></div><span className="count">{targets.length}</span></div>
    <div className="target-rows">{targets.length?targets.map(t=><button key={t.id} disabled={disabled} onClick={()=>onSelect(t)} className={'target-row '+(focusId===t.id?'focused':'')}>
      <span className="target-symbol" style={{color:trackColor(t.id)}}><ScanLine size={22}/></span>
      <span className="target-row-info"><strong>Drone #{String(t.id).padStart(2,'0')}</strong><StateBadge state={t.state}/></span>
      <span className="target-confidence">{Math.round(t.confidence*100)}<small>%</small></span><ChevronRight size={14}/>
    </button>):<div className="empty-state"><Radio size={24}/><span>Scanning for objects</span><small>Tracks appear here when detected.</small></div>}</div>
    <div className="panel-note"><i className="tiny-dot teal"/>Persistent IDs · motion association</div>
  </section>;
}

