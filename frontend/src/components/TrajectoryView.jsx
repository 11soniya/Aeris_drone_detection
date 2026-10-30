import { Route, MoveUpRight } from 'lucide-react';
import { trackColor } from './DetectionOverlay';
export default function TrajectoryView({target,width,height}) {
  return <section className="panel trajectory-panel"><div className="panel-title"><div><Route size={16}/><h2>Trajectory analysis</h2></div><span className="tag">IMAGE SPACE</span></div>
    <div className="trajectory-content"><div className="trajectory-chart"><svg viewBox={'0 0 '+width+' '+height} preserveAspectRatio="none" role="img" aria-label="Image-space trajectory estimate">
      <defs><pattern id="grid" width={width/12} height={height/6} patternUnits="userSpaceOnUse"><path d={'M '+width/12+' 0 H 0 V '+height/6} fill="none" stroke="#26313c" strokeWidth="1"/></pattern></defs><rect width={width} height={height} fill="url(#grid)"/>
      {target&&<><polyline points={target.trajectory.history.map(p=>p.join(',')).join(' ')} stroke={trackColor(target.id)} strokeWidth="3" fill="none"/><polyline points={target.trajectory.predicted.map(p=>p.join(',')).join(' ')} stroke={trackColor(target.id)} strokeWidth="3" fill="none" strokeDasharray="12 8"/><circle cx={target.center[0]} cy={target.center[1]} r="8" fill={trackColor(target.id)}/></>}
    </svg><span className="chart-axis">0,0</span><span className="chart-label">{target?'DRN-'+String(target.id).padStart(2,'0'):'SELECT AN OBJECT'}</span></div><div className="trajectory-stats"><div><span>Direction <MoveUpRight size={12}/></span><strong>{target?target.trajectory.direction.toFixed(0)+'°':'—'}</strong></div><div><span>Prediction</span><strong>{target?target.trajectory.horizon.toFixed(1)+' s':'—'}</strong></div><small>0° right · 90° down</small></div></div>
    <div className="panel-note">Image-space trajectory estimate · pixels, not physical distance</div>
  </section>;
}

