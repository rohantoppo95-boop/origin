import React,{lazy,Suspense,useCallback,useEffect,useLayoutEffect,useRef,useState} from 'react';
import {atlas,clamp,motion,supportsWebGL,two} from './field';
import {Icon} from './Icons';
import FarmStage from './FarmStage';
import {Specimen} from './Specimen';
import {useSound} from './useSound';

const Explorer=lazy(()=>import('./Explorer'));
const sections=[['field-story','Field story'],['biochar','Biochar'],['field-guide','Field guide']];

function Brand({onClick}) {
  return <a className="brand" href="#field-story" aria-label="Origin Carbon, back to the beginning" onClick={e=>{e.preventDefault();onClick();}}><img src="/media/origin-mark.png" width="34" height="35" alt=""/><span>Origin Carbon</span></a>;
}
function Guide({open}) {
  const [id,setId]=useState('paddy');
  const crop=atlas.crops.find(c=>c.id===id);
  return <section id="field-guide" className="field-guide site-width" aria-labelledby="guide-title">
    <div className="guide-heading"><div><p className="eyebrow"><i/> Field guide</p><h2 id="guide-title">Meet <em>the crops.</em></h2></div><p>Four crops share this landscape. Each leaves something different after harvest.</p></div>
    <div className="crop-tabs" aria-label="Choose a crop">{atlas.crops.map(c=><button key={c.id} aria-pressed={c.id===id} onClick={()=>setId(c.id)}>{c.name}</button>)}</div>
    <article className="crop-article" aria-live="polite">
      <figure className="crop-image"><span><Icon name="aim" size={15}/>{crop.setting}</span><img key={id} src={'/media/spot-'+id+'.webp'} loading="lazy" alt={'Close-up of the '+crop.name.toLowerCase()+' plot in the 3D farm'}/></figure>
      <div className="crop-copy" key={crop.name}><p className="botanical">{crop.species}</p><h3>{crop.headline}</h3><p>{crop.copy}</p><div className="crop-residue"><span className="mono">Residue</span>{crop.residue}</div><button className="text-cta" onClick={()=>open(id)}><Icon name="cube" size={16}/> Locate on the farm</button></div>
    </article>
  </section>;
}
export default function App() {
  const header=useRef(null),track=useRef(null),sticky=useRef(null);
  const [p,setP]=useState(0),[active,setActive]=useState('field-story'),[menu,setMenu]=useState(false),[modal,setModal]=useState(null),[webgl,setWebgl]=useState(false);
  const [sound,toggleSound]=useSound();
  const geometry=useCallback(()=>({
    start:track.current.getBoundingClientRect().top+scrollY-header.current.offsetHeight,
    travel:Math.max(1,track.current.offsetHeight-sticky.current.offsetHeight)
  }),[]);
  useLayoutEffect(()=>{
    const media=matchMedia('(prefers-reduced-motion: reduce)');
    let frame=0;
    const update=()=>{
      frame=0;
      const {start,travel}=geometry();
      const raw=clamp(3.44*(scrollY-start)/travel,0,3);
      setP(media.matches?Math.round(raw):raw);
      const limit=header.current.offsetHeight+Math.min(200,innerHeight*.25);
      setActive(document.querySelector('#field-guide').getBoundingClientRect().top<=limit?'field-guide':document.querySelector('#biochar').getBoundingClientRect().top<=limit?'biochar':'field-story');
    };
    const schedule=()=>{if(!frame)frame=requestAnimationFrame(update);};
    update();const observer=new ResizeObserver(schedule);observer.observe(sticky.current);
    addEventListener('scroll',schedule,{passive:true});addEventListener('resize',schedule);media.addEventListener('change',schedule);
    return()=>{cancelAnimationFrame(frame);observer.disconnect();removeEventListener('scroll',schedule);removeEventListener('resize',schedule);media.removeEventListener('change',schedule);};
  },[geometry]);
  useEffect(()=>{const id=requestAnimationFrame(()=>setWebgl(supportsWebGL()));return()=>cancelAnimationFrame(id);},[]);
  useEffect(()=>{
    if(!menu)return;
    const escape=e=>{if(e.key==='Escape'){setMenu(false);document.querySelector('#menu-toggle')?.focus();}};
    addEventListener('keydown',escape);return()=>removeEventListener('keydown',escape);
  },[menu]);
  function chapter(i){
    setMenu(false);const {start,travel}=geometry();
    scrollTo({top:start+travel*i/3.44,behavior:motion()});
  }
  const open=useCallback(id=>{setMenu(false);setModal(id);},[]);
  const close=useCallback(()=>setModal(null),[]);
  function navigate(id){
    setMenu(false);
    if(id==='field-story')chapter(0);else document.getElementById(id)?.scrollIntoView({block:'start',behavior:motion()});
  }
  const index=Math.round(p),c=atlas.chapters[index];
  return <><a className="skip" href="#field-guide">Skip to field guide</a>
    <header className="topbar" ref={header}><div className="head-inner site-width"><Brand onClick={()=>chapter(0)}/>
      <nav className="desktop-nav" aria-label="Main navigation">{sections.map(([id,text])=><a key={id} href={'#'+id} aria-current={active===id?'location':undefined} onClick={e=>{e.preventDefault();navigate(id);}}>{text}</a>)}</nav>
      <div className="nav-actions"><button className="explore-btn" onClick={()=>open('overview')}><Icon name="cube" size={17}/>Explore in 3D</button><button className="menu-toggle icon-btn" id="menu-toggle" aria-expanded={menu} aria-controls="mobile-menu" aria-label={menu?'Close navigation':'Open navigation'} onClick={()=>setMenu(v=>!v)}><Icon name={menu?'close':'menu'}/></button></div>
    </div>{menu&&<nav id="mobile-menu" aria-label="Mobile navigation">{sections.map(([id,text])=><a href={'#'+id} key={id} onClick={e=>{e.preventDefault();navigate(id);}}>{text}</a>)}</nav>}</header>
    <main>
      <section className="journey" id="field-story" ref={track} aria-label="Four-chapter field story">
        <div className="story-sticky" ref={sticky}><div className="hero-texture" aria-hidden="true"/>
          <div className="story-inner site-width">
            <div className="story-copy"><p className="eyebrow hero-eyebrow"><i/>{c.label}</p><div key={c.id} className="chapter-content"><h1>{c.lead}<br/><em>{c.em}</em></h1><p className="chapter-body">{c.body}</p></div><button className="story-cta" onClick={()=>index===3?navigate('biochar'):chapter(index+1)}><Icon name={index===3?'layers':'scroll'} size={17}/>{c.cta}</button></div>
            <FarmStage p={p} index={index} webgl={webgl} open={open}/>
          </div>
          <div className="chapter-dock"><div className="dock-inner site-width"><div className="sequence-label"><span className="mono">Field story</span><span>{two(index+1)} <i>/</i> 04</span></div>
            <nav className="chapter-nav" aria-label="Story chapters">{atlas.chapters.map((s,i)=><button key={s.id} aria-current={i===index?'step':undefined} onClick={()=>chapter(i)}><i/><span className="stop-num">{two(i+1)}</span><span className="stop-name">{s.nav}</span></button>)}</nav>
            <button className="sound-toggle" aria-pressed={sound} onClick={toggleSound} aria-label={'Turn farm sound '+(sound?'off':'on')}><Icon name={sound?'sound':'mute'} size={17}/><span>Sound {sound?'on':'off'}</span></button>
          </div></div>
        </div>
      </section>
      <Specimen webgl={webgl}/><Guide open={open}/>
    </main>
    <footer><div className="site-width footer-inner"><div><Brand onClick={()=>chapter(0)}/><p>Agricultural carbon dioxide removal</p></div><details className="science-notes"><summary>Science notes</summary><div><a href="https://www.ipcc.ch/report/ar6/wg3/chapter/chapter-7/" target="_blank" rel="noreferrer">IPCC · Biochar and carbon removal</a><a href="https://doi.org/10.1111/gcbb.12885" target="_blank" rel="noreferrer">Joseph et al. · How biochar works in soils</a><a href="https://registry.isometric.com/protocol/biochar/1.2/1.2.0" target="_blank" rel="noreferrer">Isometric · Net carbon removal accounting</a></div></details><button className="back-top" onClick={()=>chapter(0)}>Back to the beginning <Icon name="reset" size={15}/></button></div></footer>
    {modal&&<Suspense fallback={null}><Explorer initial={modal} webgl={webgl} close={close}/></Suspense>}
  </>;
}
