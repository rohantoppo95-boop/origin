import {useEffect,useRef,useState} from 'react';

function ambience(ctx) {
  const output=ctx.createGain();output.gain.value=.26;output.connect(ctx.destination);
  const buffer=ctx.createBuffer(1,ctx.sampleRate*4,ctx.sampleRate);
  const samples=buffer.getChannelData(0);
  let previous=0;
  for(let i=0;i<samples.length;i++){previous=(previous+(Math.random()*2-1)*.019)/1.019;samples[i]=previous*.78;}
  const wind=ctx.createBufferSource(),filter=ctx.createBiquadFilter();wind.buffer=buffer;wind.loop=true;filter.frequency.value=580;
  wind.connect(filter).connect(output);wind.start();
  let timer;
  function bird(){
    const now=ctx.currentTime,frequency=1800+Math.random()*800;
    for(let i=0;i<2;i++) {
      const o=ctx.createOscillator(),g=ctx.createGain(),t=now+i*.18;
      o.frequency.setValueAtTime(frequency,t);o.frequency.exponentialRampToValueAtTime(frequency*1.32,t+.055);o.frequency.exponentialRampToValueAtTime(frequency*.89,t+.13);
      g.gain.setValueAtTime(.001,t);g.gain.exponentialRampToValueAtTime(.065,t+.03);g.gain.exponentialRampToValueAtTime(.001,t+.15);
      o.connect(g).connect(output);o.start(t);o.stop(t+.17);o.onended=()=>{o.disconnect();g.disconnect();};
    }
    timer=setTimeout(bird,3400+Math.random()*5100);
  }
  timer=setTimeout(bird,400);
  return ()=>{clearTimeout(timer);wind.stop();wind.disconnect();output.disconnect();};
}
export function useSound(){
  const current=useRef(null);const [on,setOn]=useState(false);
  function stop(){const session=current.current;current.current=null;if(session){session.stop();session.ctx.close().catch(()=>{});}setOn(false);}
  async function toggle(){
    if(current.current){stop();return;}
    const Audio=window.AudioContext||window.webkitAudioContext;if(!Audio)return;
    const ctx=new Audio(),session={ctx,stop:()=>{}};
    current.current=session;
    try{await ctx.resume();if(current.current===session){session.stop=ambience(ctx);setOn(true);}}catch{stop();}
  }
  useEffect(()=>{const hidden=()=>{if(document.hidden)stop();};document.addEventListener('visibilitychange',hidden);return()=>{document.removeEventListener('visibilitychange',hidden);if(current.current){current.current.stop();current.current.ctx.close().catch(()=>{});}};},[]);
  return [on,toggle];
}
