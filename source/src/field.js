import atlas from '../public/atlas.json';

export { atlas };
export const aspect = 1.52;
export const tau = Math.PI * 2;
export const clamp = (n, lo, hi) => Math.min(hi, Math.max(lo,n));
export const wrap = (n, total) => ((n % total) + total) % total;
export const two = n => String(n).padStart(2,'0');
export const motion = () => matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth';
export function supportsWebGL() {
  try {
    const gl = document.createElement('canvas').getContext('webgl2');
    if (!gl) return false;
    gl.getExtension('WEBGL_lose_context')?.loseContext();
    return true;
  } catch { return false; }
}
export function routeView(p) {
  const progress = clamp(p,0,3);
  const from = atlas.chapters[Math.floor(progress)];
  const to = atlas.chapters[Math.ceil(progress)];
  const f = progress % 1, t = f*f*(3-2*f);
  const mix = (a,b) => a+(b-a)*t;
  return {
    target: from.target.map((v,i) => mix(v,to.target[i])),
    offset: from.offset.map((v,i) => mix(v,to.offset[i])),
    width: mix(from.width,to.width)
  };
}
export function rotateView(view, yaw, pitch = 0) {
  const [x,y,z] = view.offset;
  const distance = Math.hypot(x,y,z);
  const azimuth = Math.atan2(x,z)+yaw;
  const elevation = clamp(Math.asin(y/distance)+pitch,0.14,1.22);
  const d = Math.cos(elevation)*distance;
  return {...view,offset:[d*Math.sin(azimuth),distance*Math.sin(elevation),d*Math.cos(azimuth)]};
}
const dot = (a,b) => a.reduce((s,n,i) => s+n*b[i],0);
const norm = a => { const l=Math.hypot(...a); return a.map(n=>n/l); };
const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
export function project(point, view, ratio=aspect) {
  const back=norm(view.offset), right=norm(cross([0,1,0],back)), up=cross(back,right);
  const relative=point.map((v,i)=>v-view.target[i]);
  return [50+100*dot(relative,right)/view.width,50-100*dot(relative,up)*ratio/view.width];
}
export function orbitFrame(view, steps, zoom=1) {
  const number=wrap(Math.round(steps),24);
  const whole=rotateView(atlas.chapters[0],number*tau/24);
  const projected=project(view.target,whole);
  const scale=whole.width/view.width*zoom;
  const transform='translate('+((50-projected[0])*scale)+'%, '+((50-projected[1])*scale)+'%) scale('+scale+')';
  const src=number===0?'/media/chapter-field.webp':'/media/orbit/farm-'+two(number)+'.webp';
  return {src,transform,camera:{...view,width:view.width/zoom,offset:whole.offset}};
}
export function routeImage(step) {
  const n=clamp(Math.round(step),0,24);
  return n%8===0?'/media/chapter-'+atlas.chapters[n/8].id+'.webp':'/media/route/step-'+two(n)+'.webp';
}
export const spotImage = id=> id==='overview'?'/media/chapter-field.webp':'/media/spot-'+id+'.webp';
