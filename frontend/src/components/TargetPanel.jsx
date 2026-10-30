import { Crosshair, Check, X, Unlock, MousePointer2 } from 'lucide-react';
import { StateBadge } from './TargetList';
export default function TargetPanel({target, busy, connected, onAction}) {
  const pending=target?.state==='AWAITING_CONFIRMATION', locked=target?.state==='LOCKED';
  return <section className="panel selected-panel"><div className="panel-title"><div><Crosshair size={16}/><h2>Selected object</h2></div><span className="eyebrow">OPERATOR REVIEW</span></div>
    {target?<div className="selected-content">
      <div className="selected-heading"><div><span className="eyebrow">TRACK IDENTIFIER</span><h3>DRN-{String(target.id).padStart(2,'0')}</h3></div><div className="object-glyph"><ScanGlyph/></div></div>
      <StateBadge state={target.state}/>
      <div className="details-grid"><div><span>Confidence</span><strong>{(target.confidence*100).toFixed(1)}<small>%</small></strong></div><div><span>Visibility</span><strong>{target.visible?'Observed':'Temporarily lost'}</strong></div><div><span>Pixel velocity</span><strong>{target.trajectory.speed.toFixed(1)}<small>px/s</small></strong></div><div><span>Image position</span><strong>{target.center.map(Math.round).join(', ')}<small>px</small></strong></div></div>
      <div className={'review-notice '+(locked?'confirmed':'')}><i className={'tiny-dot '+(locked?'teal':'amber')}/>{locked?'Tracking confirmed by operator':pending?'Explicit operator confirmation required':target.visible?'Select this track to start a review':'Waiting for tracking reacquisition'}</div>
      {pending || locked?<div className="action-pair"><button className="primary-button" disabled={!pending||busy||!connected} onClick={()=>onAction(target.id,'confirm')}><Check size={16}/>{locked?'Confirmed':'Confirm track'}</button><button className="danger-button" disabled={busy||!connected} onClick={()=>onAction(target.id,'reject')}><X size={16}/>Reject</button></div>:
      <button className="primary-button full-width" disabled={busy||!connected||!target.visible||target.state==='TEMPORARILY_LOST'} onClick={()=>onAction(target.id,'select')}><MousePointer2 size={16}/>Select for review</button>}
      {target.selected && <button className="text-button full-width" disabled={busy||!connected} onClick={()=>onAction(target.id,'release')}><Unlock size={13}/>Release selection</button>}
    </div>:<div className="empty-state selection-empty"><MousePointer2 size={28}/><span>No object selected</span><small>Select an object in the feed or track list to review its movement.</small></div>}
  </section>;
}
function ScanGlyph(){return <svg viewBox="0 0 64 64" width="64" height="64" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M18 20L46 44M18 44L46 20M27 27h10v10H27z"/>{[[15,17],[49,17],[15,47],[49,47]].map(([x,y])=><ellipse key={x+','+y} cx={x} cy={y} rx="10" ry="5"/>)}<path d="M4 12V4h8M52 4h8v8M4 52v8h8M52 60h8v-8" opacity=".35"/></svg>;}

