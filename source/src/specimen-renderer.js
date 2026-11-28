import {Engine} from '@babylonjs/core/Engines/engine';
import {Scene} from '@babylonjs/core/scene';
import {ArcRotateCamera} from '@babylonjs/core/Cameras/arcRotateCamera';
import {Vector3} from '@babylonjs/core/Maths/math.vector';
import {Color3,Color4} from '@babylonjs/core/Maths/math.color';
import {HemisphericLight} from '@babylonjs/core/Lights/hemisphericLight';
import {DirectionalLight} from '@babylonjs/core/Lights/directionalLight';
import {SceneLoader} from '@babylonjs/core/Loading/sceneLoader';
import '@babylonjs/loaders/glTF/2.0/glTFLoader';
import '@babylonjs/loaders/glTF/glTFFileLoader';

export function mountSpecimen(canvas, onReady, onError) {
  const engine=new Engine(canvas,true,{alpha:true,stencil:true,preserveDrawingBuffer:false,powerPreference:'low-power'});
  const scene=new Scene(engine);
  scene.useRightHandedSystem=true;
  scene.clearColor=new Color4(0,0,0,0);
  scene.ambientColor=new Color3(.22,.23,.22);
  scene.imageProcessingConfiguration.contrast=1.06;
  scene.imageProcessingConfiguration.exposure=1.12;
  const camera=new ArcRotateCamera('Specimen',2.21,1.28,4.96,Vector3.Zero(),scene);
  camera.fov=.55;camera.minZ=.03;
  const fill=new HemisphericLight('Sky fill',new Vector3(0,1,0),scene);
  fill.diffuse=new Color3(.94,.96,1);fill.groundColor=new Color3(.26,.27,.23);fill.intensity=1.5;
  function softbox(name,position,color,intensity) {
    const light=new DirectionalLight(name,new Vector3(...position).negate().normalize(),scene);
    light.diffuse=new Color3(...color);light.specular=light.diffuse;light.intensity=intensity;
  }
  softbox('Raking daylight',[1,3,4],[1,.97,.92],3.1);
  softbox('Cool rim',[-3,2,-1],[.83,.89,1],3.2);
  softbox('Warm bounce',[3,0,-3],[1,.79,.61],1.4);
  let ready=false,disposed=false,frame=0;
  function draw() {
    if(!ready||disposed||frame)return;
    frame=requestAnimationFrame(()=>{frame=0;if(!disposed)scene.render();});
  }
  function resize(){engine.setHardwareScalingLevel(1/Math.min(devicePixelRatio||1,1.6));engine.resize();draw();}
  const resizeObserver=new ResizeObserver(resize);resizeObserver.observe(canvas);
  const lost=e=>{e.preventDefault();if(!disposed)onError();};
  canvas.addEventListener('webglcontextlost',lost);
  resize();
  SceneLoader.ImportMeshAsync(null,'/models/','biochar.glb',scene).then(()=>{
    if(disposed)return;
    scene.executeWhenReady(()=>{if(disposed)return;ready=true;resize();scene.render();onReady();});
  }).catch(()=>{if(!disposed)onError();});
  return {
    pose(yaw,pitch){camera.alpha=2.21+yaw;camera.beta=1.28+pitch;draw();},
    dispose(){disposed=true;cancelAnimationFrame(frame);resizeObserver.disconnect();canvas.removeEventListener('webglcontextlost',lost);scene.dispose();engine.dispose();}
  };
}
