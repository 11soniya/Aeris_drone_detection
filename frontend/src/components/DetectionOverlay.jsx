const colors = ['#59e1cd','#e5b66d','#8cabff'];
export const trackColor = id => colors[(id-1)%colors.length];
export default function DetectionOverlay({targets, width, height, onSelect, paths, confidence, disabled}) {
  return <svg className="detection-overlay" viewBox={'0 0 '+width+' '+height} aria-label="Detected objects and image-space paths">
    {targets.map(t=>{
      const [x1,y1,x2,y2]=t.bbox, color=trackColor(t.id), selected=t.selected;
      return <g key={t.id} opacity={t.visible?1:.45}>
        {paths && <><polyline points={t.trajectory.history.map(p=>p.join(',')).join(' ')} fill="none" stroke={color} strokeWidth="1.5" opacity=".6"/>
        <polyline points={t.trajectory.predicted.map(p=>p.join(',')).join(' ')} fill="none" stroke={color} strokeWidth="1.5" strokeDasharray="7 5"/></>}
        <g role="button" tabIndex={disabled?-1:0} aria-label={'Select drone '+t.id} onClick={()=>!disabled&&onSelect(t)}
          onKeyDown={e=>{if(!disabled && ['Enter',' '].includes(e.key)){e.preventDefault();onSelect(t);}}} style={{cursor:disabled?'default':'pointer'}}>
          <rect x={x1-9} y={y1-8} width={x2-x1+18} height={y2-y1+16} fill={color} fillOpacity={selected?.12:.035} stroke={color} strokeWidth={selected?2:1}/>
          <path d={'M '+(x1-9)+' '+(y1+2)+' v -10 h 12 M '+(x2-3)+' '+(y1-8)+' h 12 v 10 M '+(x1-9)+' '+(y2-2)+' v 10 h 12 M '+(x2-3)+' '+(y2+8)+' h 12 v -10'} fill="none" stroke={color} strokeWidth="3"/>
          <rect x={x1-9} y={Math.max(0,y1-30)} width={confidence?118:74} height="20" fill={color}/>
          <text x={x1-3} y={Math.max(14,y1-16)} fill="#10201f" fontSize="11" fontFamily="monospace" fontWeight="700">DRN-{String(t.id).padStart(2,'0')}{confidence?'  '+Math.round(t.confidence*100)+'%':''}</text>
        </g>
        <circle cx={t.center[0]} cy={t.center[1]} r="2.5" fill={color}/>
        {selected && <text x={x1-9} y={y2+24} fill={color} fontFamily="monospace" fontSize="10">{t.state.replaceAll('_',' ')}</text>}
      </g>;
    })}
  </svg>;
}

