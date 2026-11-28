import React,{useCallback,useEffect,useMemo,useRef,useState} from 'react';
import {atlas,clamp,orbitFrame,spotImage} from './field';
import {Plate} from './Plate';
import {Icon} from './Icons';

export default function Explorer({initial,webgl,close}) {
  const dialog=useRef(null),frame=useRef(null),selected=useRef(initial);
  const fingers=useRef(new Map());
  const [id,setId]=useState(initial),[status,setStatus]=useState(webgl?'loading':'orbit');
  const [turn,setTurn]=useState(0),[zoom,setZoom]=useState(1);
  const spot=atlas.spots.find(s=>s.id===id)??atlas.spots[0];
  const baked=useMemo(()=>orbitFrame(spot,turn,zoom),[spot,turn,zoom]);
  const send=useCallback((type,values={})=>{frame.current?.contentWindow?.postMessage({originField:true,type,...values},location.origin);},[]);
  const locate=i=>{
    selected.current=i;setId(i);setTurn(0);setZoom(1);
    const view=atlas.spots.find(s=>s.id===i);if(view)send('locate',{view});
  };
  const reset=()=>{setTurn(0);setZoom(1);send('locate',{view:spot});};
  const orbit=d=>{if(status==='ready')send('turn',{n:d});else setTurn(v=>Math.round(v)+d);};
  const changeZoom=d=>{if(status==='ready')send('zoom',{n:d});else setZoom(z=>clamp(z*(d>0?1.19:.84),.78,2.7));};
  useEffect(()=>{
    const previous=document.activeElement,html=document.documentElement,overflow=html.style.overflow;
    html.style.overflow='hidden';const el=dialog.current;if(!el.open)el.showModal();
    return()=>{el.close();html.style.overflow=overflow;previous?.focus({preventScroll:true});};
  },[]);
  useEffect(()=>{
    function message(e) {
      if(e.origin!==location.origin||e.source!==frame.current?.contentWindow||!e.data?.originField)return;
      if(e.data.type==='ready'){
        setStatus('ready');send('locate',{view:atlas.spots.find(s=>s.id===selected.current),instant:true});
      }else if(e.data.type==='unavailable')setStatus('orbit');
      else if(e.data.type==='close')close();
    }
    addEventListener('message',message);return()=>removeEventListener('message',message);
  },[close,send]);
  useEffect(()=>{
    if(status!=='loading')return;
    const timer=setTimeout(()=>setStatus('orbit'),25000);
    return()=>clearTimeout(timer);
  },[status]);
  function down(e){if(status==='ready'||e.button!==0||e.target.closest('button'))return;e.currentTarget.setPointerCapture(e.pointerId);fingers.current.set(e.pointerId,[e.clientX,e.clientY]);}
  function move(e){
    const map=fingers.current,prev=map.get(e.pointerId);
    if(!prev||status==='ready')return;
    if(map.size===1)setTurn(n=>n-(e.clientX-prev[0])/17);
    else if(map.size===2){
      const other=[...map].find(([k])=>k!==e.pointerId)[1];
      const a=Math.hypot(prev[0]-other[0],prev[1]-other[1]),b=Math.hypot(e.clientX-other[0],e.clientY-other[1]);
      if(a>1&&b>1)setZoom(z=>clamp(z*b/a,.78,2.7));
    }
    map.set(e.pointerId,[e.clientX,e.clientY]);
  }
  function key(e){
    if(e.target!==e.currentTarget)return;
    const actions={ArrowLeft:()=>orbit(-1),ArrowRight:()=>orbit(1),'+':()=>changeZoom(1),'-':()=>changeZoom(-1),Home:reset};
    if(actions[e.key]){e.preventDefault();actions[e.key]();}
  }
  const manual=Math.round(turn)!==0;
  return <dialog className="explorer" ref={dialog} aria-label="Farm explorer" onCancel={e=>{e.preventDefault();close();}}>
    <div className="explorer-head"><span><Icon name="cube" size={19}/><span className="mono">Interactive field model</span></span><button autoFocus className="icon-btn" aria-label="Close farm explorer" onClick={close}><Icon name="close"/></button></div>
    <div className="explorer-layout">
      <div className="viewer-visual" role="group" aria-label="Farm camera" tabIndex="0" onKeyDown={key} onPointerDown={down} onPointerMove={move} onPointerUp={e=>fingers.current.delete(e.pointerId)} onPointerCancel={e=>fingers.current.delete(e.pointerId)}>
        <div className="viewer-grid"/>
        {status!=='ready'&&<div className="viewer-aspect"><Plate src={manual?baked.src:spotImage(id)} initial={spotImage(initial)} alt={'Model view of '+spot.name} style={{transform:manual?baked.transform:'scale('+zoom+')'}}/></div>}
        {webgl&&status!=='orbit'&&<iframe ref={frame} className={status==='ready'?'visible':''} src="/explorer.html" title="Live farm model. Drag to orbit, pinch or use the camera controls to zoom."/>}
        <span className="viewer-status mono">{status==='loading'?'Opening live model':'Drag to orbit · Pinch to zoom'}</span>
        <div className="viewer-controls"><button className="icon-btn" onClick={()=>orbit(-1)} aria-label="Orbit farm left"><Icon name="prev" size={17}/></button><button className="icon-btn" onClick={()=>orbit(1)} aria-label="Orbit farm right"><Icon name="next" size={17}/></button><i/><button className="icon-btn" onClick={()=>changeZoom(1)} aria-label="Zoom in"><Icon name="plus" size={17}/></button><button className="icon-btn" onClick={()=>changeZoom(-1)} aria-label="Zoom out"><Icon name="minus" size={17}/></button><i/><button className="icon-btn" onClick={reset} aria-label="Reset camera"><Icon name="reset" size={16}/></button></div>
      </div>
      <aside className="explorer-panel"><p className="eyebrow"><i/> Farm explorer</p><h2>Around <em>the farm.</em></h2>
        <label className="spot-label mono" htmlFor="spot-select">Choose a location</label>
        <select id="spot-select" value={id} onChange={e=>locate(e.target.value)}>{atlas.spots.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select>
        <div className="spot-list" aria-label="Farm locations">{atlas.spots.map(s=><button onClick={()=>locate(s.id)} key={s.id} aria-pressed={id===s.id}><i/>{s.name}{id===s.id&&<Icon name="aim" size={15}/>}</button>)}</div>
        <div className="spot-desc" aria-live="polite"><p className="mono">{spot.group}</p><h3>{spot.name}</h3><p>{spot.body}</p></div>
      </aside>
    </div>
  </dialog>;
}
