import React,{useEffect,useRef,useState} from 'react';
import {Icon} from './Icons';
import {clamp,two,tau,wrap} from './field';
import {Plate} from './Plate';

const details=[
  {name:'Structure',title:'A memory of the plant.',body:'The channels that once carried water through a stem can survive as pores in biochar. Their size and shape reflect the biomass it came from.',angle:0},
  {name:'Carbon',title:'Carbon that can stay.',body:'Heating biomass with limited oxygen rearranges some of its carbon into more persistent forms. Net removal also accounts for emissions from making, transporting and applying the biochar.',angle:3},
  {name:'Soil',title:'A place for water.',body:'Pores and surface chemistry can help soil hold water and nutrients. Crop responses depend on the soil, the biochar and how the farmer applies it.',angle:-3}
];
export function Specimen({webgl}) {
  const section=useRef(null),canvas=useRef(null),engine=useRef(null),drag=useRef(null);
  const [near,setNear]=useState(false),[ready,setReady]=useState(false),[failed,setFailed]=useState(false),[tab,setTab]=useState(0);
  const [yaw,setYaw]=useState(0),[pitch,setPitch]=useState(0);
  useEffect(()=>{
    const obs=new IntersectionObserver(([entry])=>{if(entry.isIntersecting){setNear(true);obs.disconnect();}},{rootMargin:'250px'});
    obs.observe(section.current);return()=>obs.disconnect();
  },[]);
  useEffect(()=>{
    if(!near||!webgl||failed)return;
    let alive=true;
    import('./specimen-renderer').then(({mountSpecimen})=>{
      if(alive)engine.current=mountSpecimen(canvas.current,()=>{if(alive)setReady(true);},()=>{if(alive){setFailed(true);setReady(false);}});
    }).catch(()=>{if(alive)setFailed(true);});
    return()=>{alive=false;engine.current?.dispose();engine.current=null;};
  },[near,webgl,failed]);
  useEffect(()=>{engine.current?.pose(yaw,pitch);},[yaw,pitch,ready]);
  const step=tau/20, frame=wrap(Math.round(yaw/step),20);
  function choose(i){setTab(i);setYaw(details[i].angle*step);setPitch(0);}
  function down(e){if(e.button!==0)return;drag.current={id:e.pointerId,x:e.clientX,y:e.clientY,active:false};}
  function move(e){
    const d=drag.current;if(d?.id!==e.pointerId)return;
    const dx=e.clientX-d.x,dy=e.clientY-d.y;
    if(!d.active){if(Math.abs(dx)+Math.abs(dy)<5)return;
      if(e.pointerType==='touch'&&Math.abs(dy)>Math.abs(dx)){drag.current=null;return;}
      d.active=true;e.currentTarget.setPointerCapture(e.pointerId);
    }
    setYaw(n=>n-dx*.013);if(ready)setPitch(n=>clamp(n-dy*.007,-.72,.9));d.x=e.clientX;d.y=e.clientY;
  }
  return <section className="specimen" id="biochar" ref={section} aria-labelledby="biochar-title"><div className="spec-inner">
    <div className="spec-copy"><p className="eyebrow light"><i/>Material study</p><h2 id="biochar-title">Biochar,<br/><em>up close.</em></h2>
      <div className="spec-tabs" aria-label="Biochar properties">{details.map((d,i)=><button key={d.name} aria-pressed={tab===i} onClick={()=>choose(i)}>{d.name}</button>)}</div>
      <div className="spec-text" aria-live="polite" key={tab}><h3>{details[tab].title}</h3><p>{details[tab].body}</p></div>
    </div>
    <div className="spec-figure"><span className="spec-cross first" aria-hidden="true">+</span><span className="spec-cross last" aria-hidden="true">+</span>
      <div className="spec-viewport" role="group" aria-label="Drag to rotate a biochar fragment" onPointerDown={down} onPointerMove={move} onPointerUp={()=>drag.current=null} onPointerCancel={()=>drag.current=null}>
        {near&&<Plate src={frame?'/media/specimen/spec-'+two(frame)+'.webp':'/media/biochar.webp'} initial="/media/biochar.webp" className={'spec-img '+(ready?'hidden-layer':'')} alt="A split biochar fragment with fibrous ridges and pores in its cross section"/>}
        {webgl&&near&&!failed&&<canvas ref={canvas} className={ready?'visible':''} aria-label="Live biochar specimen"/>}
      </div>
      <div className="spec-caption"><span><i/>Biochar fragment</span><div className="mini-controls"><button onClick={()=>setYaw(n=>n-step)} aria-label="Rotate biochar left"><Icon name="prev" size={15}/></button><Icon name="orbit" size={16}/><button onClick={()=>setYaw(n=>n+step)} aria-label="Rotate biochar right"><Icon name="next" size={15}/></button></div></div>
    </div>
  </div></section>;
}
