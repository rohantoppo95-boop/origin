import React,{Component,Suspense,useLayoutEffect,useRef} from 'react';
import {Canvas,useFrame,useLoader,useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';

export class Boundary extends Component {
  state={failed:false};
  static getDerivedStateFromError(){return {failed:true};}
  componentDidCatch(){this.props.onError();}
  render(){return this.state.failed?null:this.props.children;}
}
function Farm({view,onReady}) {
  const models=useLoader(GLTFLoader,['/models/land.glb','/models/farm-life.glb']);
  const {camera,gl,size,invalidate}=useThree();
  const sent=useRef(false);
  useLayoutEffect(()=>{
    for(const file of models)file.scene.traverse(mesh=>{
      if(!mesh.isMesh)return;
      const materials=Array.isArray(mesh.material)?mesh.material:[mesh.material];
      mesh.castShadow=!materials.some(mat=>mat.transparent||mat.opacity<.96);
      mesh.receiveShadow=true;
      for(const mat of materials) if(mat.map)mat.map.anisotropy=Math.min(4,gl.capabilities.getMaxAnisotropy());
    });
    gl.shadowMap.needsUpdate=true;invalidate();
  },[models,gl,invalidate]);
  useLayoutEffect(()=>{
    const h=view.width*size.height/Math.max(1,size.width);
    camera.left=-view.width/2;camera.right=view.width/2;camera.top=h/2;camera.bottom=-h/2;
    camera.position.set(...view.target.map((n,i)=>n+view.offset[i]));
    camera.lookAt(...view.target);camera.updateProjectionMatrix();camera.updateMatrixWorld();
    invalidate();
  },[view,camera,size,invalidate]);
  useFrame(()=>{if(!sent.current){sent.current=true;requestAnimationFrame(onReady);}});
  return <>{models.map((file,i)=><primitive key={i} object={file.scene} dispose={null}/>)}</>;
}
export default function FarmCanvas({view,onReady,onError}) {
  return <Boundary onError={onError}><Canvas orthographic frameloop="demand" dpr={[1,1.6]} camera={{near:.1,far:170}} shadows={{type:THREE.PCFSoftShadowMap}} gl={{alpha:true,antialias:true,powerPreference:'high-performance'}}
    onCreated={({gl})=>{gl.setClearColor(0,0);gl.toneMapping=THREE.ACESFilmicToneMapping;gl.toneMappingExposure=1.06;gl.shadowMap.autoUpdate=false;gl.domElement.addEventListener('webglcontextlost',onError,{once:true});}}>
    <hemisphereLight args={['#fff9e7','#a69b7e',1.85]}/>
    <directionalLight color="#fff1d5" intensity={3.2} position={[-11,21,13]} castShadow shadow-mapSize-width={2048} shadow-mapSize-height={2048} shadow-camera-left={-16} shadow-camera-right={16} shadow-camera-top={15} shadow-camera-bottom={-15} shadow-camera-far={65} shadow-bias={-.0003} shadow-normalBias={.024}/>
    <directionalLight color="#fcf1d8" intensity={1.15} position={[7,8,-12]}/>
    <directionalLight color="#dfe9f1" intensity={.45} position={[6,3,12]}/>
    <mesh receiveShadow position={[0,-2.46,0]} rotation={[-Math.PI/2,0,0]}><planeGeometry args={[150,150]}/><shadowMaterial transparent opacity={.15} depthWrite={false}/></mesh>
    <Suspense fallback={null}><Farm view={view} onReady={onReady}/></Suspense>
  </Canvas></Boundary>;
}
