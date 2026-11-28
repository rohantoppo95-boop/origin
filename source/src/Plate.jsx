import React,{useEffect,useState} from 'react';

const frames = new Map();
function acquire(src) {
  if (!frames.has(src)) {
    const img = new Image();
    img.src=src;
    const promise=img.decode().then(()=>img).catch(error=>{frames.delete(src);throw error;});
    frames.set(src,promise);
    if(frames.size>36) frames.delete(frames.keys().next().value);
  }
  return frames.get(src);
}
export function Plate({src,initial=src,alt,style,className='',priority='auto',near=true}) {
  const [loaded,setLoaded]=useState(initial);
  useEffect(()=>{
    if(!near||loaded===src)return;
    let current=true;
    acquire(src).then(()=>{if(current)setLoaded(src);}).catch(()=>{});
    return()=>{current=false;};
  },[src,loaded,near]);
  return <img className={className} draggable="false" src={loaded} alt={alt} style={style} fetchPriority={priority}/>;
}
