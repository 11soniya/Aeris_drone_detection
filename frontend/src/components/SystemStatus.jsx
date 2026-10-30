import { Activity, Cpu, ScanLine, Timer } from 'lucide-react';
export default function SystemStatus({status, connected}) {
  const values = [
    { icon:Activity, label:'PROCESSING RATE', value:connected && status.running ? status.fps.toFixed(1) : '—', unit:'FPS', hint:'Live pipeline throughput', color:'teal' },
    { icon:Cpu, label:'INFERENCE LATENCY', value:connected && status.running ? status.inference_ms.toFixed(1) : '—', unit:'ms', hint:status.detector === 'MOCK' ? 'Synthetic detector · no AI inference' : 'YOLO inference time', color:'blue' },
    { icon:ScanLine, label:'ACTIVE TRACKS', value:connected ? String(status.active_targets).padStart(2,'0') : '—', unit:'objects', hint:'Independently tracked objects', color:'amber' },
    { icon:Timer, label:'PREDICTION HORIZON', value:status.prediction_horizon.toFixed(1), unit:'sec', hint:'Image-space linear estimate', color:'purple' },
  ];
  return <section className="metrics" aria-label="System metrics">{values.map(({icon:Icon,...v})=><div className="metric" key={v.label}><div className="metric-top"><span>{v.label}</span><Icon size={16} className={v.color}/></div><div className="metric-value">{v.value}<span>{v.unit}</span></div><div className="metric-hint"><i className={'tiny-dot '+v.color}/>{v.hint}</div></div>)}</section>;
}

