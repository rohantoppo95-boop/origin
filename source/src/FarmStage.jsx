import React,{lazy,Suspense,useState,useMemo,useEffect,useRef,useCallback} from 'react';
import {Icon,Compass} from './Icons';
import {atlas,clamp,tau,project,routeView,rotateView,routeImage,orbitFrame} from './field';
import {Plate} from './Plate';

const FarmCanvas=lazy(()=>import('./FarmCanvas'));
export default function FarmStage({p,index,webgl,open}) {
  const chapter=atlas.chapters[index];
  const [rotation,setRotation]=useState([0,0]);
  const [ready,setReady]=useState(false),[failed,setFailed]=useState(false);
  const drag=useRef(null);
  const base=useMemo(()=>routeView(p),[p]);
  const view=useMemo(()=>rotateView(base,...rotation),[base,rotation]);
  const moved=Math.abs(rotation[0])+Math.abs(rotation[1])>.01;
  const live=ready&&!failed;
  const showReady=useCallback(()=>setReady(true),[]);
  const fail=useCallback(()=>{setReady(false);setFailed(true);},[]);
  useEffect(()=>{setRotation([0,0]);},[index]);
  const baked=orbitFrame(base,rotation[0]*24/tau);
  const routeStep=Math.round(p*8);
  const pinCamera=live?view:moved?baked.camera:routeView(routeStep/8);
  function down(e) {
    if(e.button!==0||e.target.closest('button'))return;
    drag.current={id:e.pointerId,x:e.clientX,y:e.clientY,lastX:e.clientX,lastY:e.clientY,locked:false};
  }
  function move(e) {
    const d=drag.current;if(d?.id!==e.pointerId)return;
    if(!d.locked) {
      const dx=e.clientX-d.x,dy=e.clientY-d.y;
      if(Math.abs(dx)+Math.abs(dy)<6)return;
      if(e.pointerType==='touch'&&Math.abs(dy)>Math.abs(dx)){drag.current=null;return;}
      d.locked=true;e.currentTarget.setPointerCapture(e.pointerId);
    }
    const dx=e.clientX-d.lastX,dy=e.clientY-d.lastY;
    setRotation(([a,b])=>[a-dx*.009,live?clamp(b+dy*.004,-.35,.32):0]);
    d.lastX=e.clientX;d.lastY=e.clientY;
  }
  function key(e){
    if(e.target!==e.currentTarget||!['ArrowLeft','ArrowRight','Home'].includes(e.key))return;
    e.preventDefault();
    if(e.key==='Home')setRotation([0,0]);else setRotation(([a,b])=>[a+(e.key==='ArrowLeft'?-1:1)*tau/24,b]);
  }
  return <div className="farm-art"><span className="art-cross tl" aria-hidden="true">+</span><span className="art-cross br" aria-hidden="true">+</span><Compass/>
    <div className={'farm-plate '+(index?'detail-view':'')} tabIndex="0" role="group" aria-label="Interactive farm model. Drag or use the left and right arrow keys to orbit." onPointerDown={down} onPointerMove={move} onPointerUp={()=>drag.current=null} onPointerCancel={()=>drag.current=null} onKeyDown={key}>
      <div className={'plate-window '+(live?'hidden-layer':'')}>
        <Plate src={!live&&moved?baked.src:routeImage(routeStep)} initial="/media/chapter-field.webp" className="plate-img" priority="high" style={{transform:!live&&moved?baked.transform:undefined}} alt={'Model of a mixed-crop farm in India, '+chapter.nav}/>
      </div>
      {webgl&&!failed&&<div className={'live-farm '+(live?'visible':'')}><Suspense fallback={null}><FarmCanvas view={view} onError={fail} onReady={showReady}/></Suspense></div>}
      <div className="pins" aria-label="Farm locations">{chapter.pins.map(pin=>{
        const [x,y]=project(pin.point,pinCamera);
        if(x<2||x>98||y<3||y>96)return null;
        return <button key={pin.spot} className={'map-pin '+pin.side} style={{left:x+'%',top:y+'%'}} onClick={()=>open(pin.spot)} aria-label={'Explore '+pin.name.toLowerCase()}><span className="pin-anchor"/><span className="pin-line"/><span className="pin-label">{pin.name}</span></button>;
      })}</div>
    </div>
    <div className="farm-caption"><span><Icon name="pin" size={14}/> Mixed-crop farm, India</span><i/>{moved?<button onClick={()=>setRotation([0,0])}><Icon name="reset" size={13}/> Reset view</button>:<span><Icon name="orbit" size={15}/> Drag to orbit</span>}</div>
  </div>;
}
