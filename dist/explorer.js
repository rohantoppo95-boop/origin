(() => {
  'use strict';
  const tell=type=>parent.postMessage({originField:true,type},location.origin);
  if(!window.AFRAME){tell('unavailable');return;}
  const {THREE}=AFRAME;
  const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
  AFRAME.registerComponent('field-orbit',{
    init(){
      this.view={target:[0,1.3,0],offset:[22,17.8,27],width:28.6};
      this.target=new THREE.Vector3(...this.view.target);
      this.goal=this.target.clone();
      this.radius=this.distance=34;this.theta=this.azimuth=.68;this.phi=this.polar=1.09;
      this.reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
      this.dummy=new THREE.PerspectiveCamera();
      this.pointers=new Map();
      this.message=e=>{
        if(e.source!==parent||e.origin!==location.origin||!e.data?.originField)return;
        const {type,n,view,instant}=e.data;
        if(type==='locate'&&view)this.locate(view,instant);
        if(type==='turn')this.azimuth+=n*.29;
        if(type==='zoom')this.distance=clamp(this.distance*(n>0?.84:1.19),3.7,82);
      };
      addEventListener('message',this.message);
      this.resize=()=>this.locate(this.view,true);
      addEventListener('resize',this.resize);
      if(this.el.hasLoaded&&this.el.canvas)this.start();else this.el.addEventListener('loaded',()=>this.start(),{once:true});
    },
    locate(view,instant=false){
      this.view=view;this.goal.fromArray(view.target);
      const [x,y,z]=view.offset;
      this.azimuth=Math.atan2(x,z);
      this.polar=Math.acos(y/Math.hypot(x,y,z));
      const aspect=Math.min(1.65,Math.max(.52,innerWidth/innerHeight));
      this.distance=clamp(view.width*.55/(Math.tan(34*Math.PI/360)*aspect),3.7,82);
      if(instant||this.reduced){this.theta=this.azimuth;this.phi=this.polar;this.radius=this.distance;this.target.copy(this.goal);}
    },
    start(){
      const scene=this.el,canvas=scene.canvas;
      this.rig=document.querySelector('#farm-camera').object3D;
      scene.renderer.setClearColor(0,0);scene.renderer.toneMapping=THREE.ACESFilmicToneMapping;scene.renderer.toneMappingExposure=1.06;
      const floor=document.querySelector('#floor').getObject3D('mesh');
      if(floor){floor.material.dispose();floor.material=new THREE.ShadowMaterial({opacity:.15,transparent:true,depthWrite:false});floor.receiveShadow=true;}
      this.locate(this.view,true);
      let completed=0;
      for(const [id,name] of [['earth','land'],['farm','farm-life']]){
        const el=document.getElementById(id);
        el.addEventListener('model-loaded',e=>{
          e.detail.model.traverse(mesh=>{
            if(!mesh.isMesh)return;
            const materials=Array.isArray(mesh.material)?mesh.material:[mesh.material];
            mesh.castShadow=!materials.some(mat=>mat.transparent||mat.opacity<.96);mesh.receiveShadow=true;
            for(const mat of materials)if(mat.map)mat.map.anisotropy=4;
          });
          if(++completed===2){scene.renderer.shadowMap.autoUpdate=false;scene.renderer.shadowMap.needsUpdate=true;requestAnimationFrame(()=>requestAnimationFrame(()=>tell('ready')));}
        });
        el.addEventListener('model-error',()=>tell('unavailable'));
        el.setAttribute('gltf-model','url(/models/'+name+'.glb)');
      }
      canvas.tabIndex=0;
      canvas.addEventListener('pointerdown',e=>{
        if(e.button!==0)return;canvas.setPointerCapture(e.pointerId);this.pointers.set(e.pointerId,[e.clientX,e.clientY]);
      });
      canvas.addEventListener('pointermove',e=>{
        const prev=this.pointers.get(e.pointerId);if(!prev)return;
        if(this.pointers.size===1){this.azimuth-=(e.clientX-prev[0])*.009;this.polar=clamp(this.polar-(e.clientY-prev[1])*.006,.18,1.49);}
        else if(this.pointers.size===2){
          const other=[...this.pointers].find(([id])=>id!==e.pointerId)[1];
          const a=Math.hypot(prev[0]-other[0],prev[1]-other[1]),b=Math.hypot(e.clientX-other[0],e.clientY-other[1]);
          if(a>1&&b>1)this.distance=clamp(this.distance*a/b,3.7,82);
        }
        this.pointers.set(e.pointerId,[e.clientX,e.clientY]);
      });
      ['pointerup','pointercancel','lostpointercapture'].forEach(event=>canvas.addEventListener(event,e=>this.pointers.delete(e.pointerId)));
      canvas.addEventListener('wheel',e=>{e.preventDefault();this.distance=clamp(this.distance*Math.exp(clamp(e.deltaY,-250,250)*.0015),3.7,82);},{passive:false});
      canvas.addEventListener('webglcontextlost',()=>tell('unavailable'));
      addEventListener('keydown',e=>{
        if(!['Escape','ArrowLeft','ArrowRight','+','-','Home'].includes(e.key))return;
        e.preventDefault();
        if(e.key==='Escape')tell('close');
        if(e.key==='ArrowLeft')this.azimuth-=.23;
        if(e.key==='ArrowRight')this.azimuth+=.23;
        if(e.key==='+')this.distance=clamp(this.distance*.84,3.7,82);
        if(e.key==='-')this.distance=clamp(this.distance*1.19,3.7,82);
        if(e.key==='Home')this.locate(this.view);
      });
    },
    tick(_,dt){
      if(!this.rig)return;
      const t=this.reduced?1:1-Math.exp(-Math.min(dt||16,100)*.014);
      this.target.lerp(this.goal,t);this.theta+=(this.azimuth-this.theta)*t;this.phi+=(this.polar-this.phi)*t;this.radius+=(this.distance-this.radius)*t;
      const s=Math.sin(this.phi)*this.radius;
      this.rig.position.set(this.target.x+s*Math.sin(this.theta),this.target.y+this.radius*Math.cos(this.phi),this.target.z+s*Math.cos(this.theta));
      this.dummy.position.copy(this.rig.position);this.dummy.lookAt(this.target);this.rig.quaternion.copy(this.dummy.quaternion);
    },
    remove(){removeEventListener('message',this.message);removeEventListener('resize',this.resize);}
  });
})();
