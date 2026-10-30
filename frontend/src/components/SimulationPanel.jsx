import { Camera } from 'lucide-react';
export default function SimulationPanel({simulation,connected}) {
  const active=connected&&simulation.active;
  return <section className="panel simulation-panel"><div className="panel-title"><div><Camera size={16}/><h2>Camera simulator</h2></div><span className="tag">VIRTUAL</span></div><div className="simulation-content"><div className={'camera-stage '+(active?'active':'')}><div className="camera-grid"/><div className="camera-reticle" style={{left:(active?simulation.position[0]*70+15:50)+'%',top:(active?simulation.position[1]*70+15:50)+'%'}}><Camera size={23}/></div></div><div className="simulation-caption"><i className={'tiny-dot '+(active?'teal':'gray')}/>{active?'Camera tracking DRN-'+String(simulation.target_id).padStart(2,'0'):simulation.enabled?'Awaiting confirmed track':'Simulation disabled'}</div></div><div className="panel-note">On-screen simulation only · no hardware connected</div></section>;
}

