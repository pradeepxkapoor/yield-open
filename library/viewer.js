/* Offline model viewer for the packed Yield geometry. No network libraries. */
const YIELD = (() => {
'use strict';
const el=s=>document.getElementById(s);
const canvas=el('model');
const gl=canvas.getContext('webgl2',{alpha:true, antialias:true,preserveDrawingBuffer:false});
const frame=el('frame'), play=el('play'), info=el('info');
const table=new Map(library.rows.map(r=>[r.id,r]));
const vs=`#version 300 es
precision highp float;
layout(location=0) in vec3 packedP;
layout(location=1) in vec3 packedN;
layout(location=2) in vec3 tint;
uniform vec3 halfSize,center,shift,target;
uniform vec4 spin;
uniform vec2 turn;
uniform float aspect, zoom;
out vec3 N;
out vec3 C;
vec3 rotatePart(vec3 p){return p+2.*cross(spin.xyz,cross(spin.xyz,p)+spin.w*p);}
vec3 camera(vec3 p){
 vec2 cs=cos(turn),ss=sin(turn);
 vec3 a=vec3(cs.x*p.x+ss.x*p.z,p.y,cs.x*p.z-ss.x*p.x);
 return vec3(a.x,cs.y*a.y-ss.y*a.z,ss.y*a.y+cs.y*a.z);
}
void main(){
 vec3 p=camera(rotatePart(packedP*halfSize+center)+shift-target)*zoom;
 N=camera(rotatePart(packedN)); C=pow(tint,vec3(2.2));
 float persp=max(.45,1.-.095*p.z);
 gl_Position=vec4(p.x/aspect,p.y,-p.z*.05,persp);
}`;
const fs=`#version 300 es
precision highp float;
in vec3 N;
in vec3 C;
uniform vec3 finish;
out vec4 frag;
vec3 unitVector(vec3 v){return v*inversesqrt(max(dot(v,v),.0000001));}
float bar(vec3 r,vec3 d,float w,float softness){
 float k=dot(r,normalize(d));
 return smoothstep(1.-w-softness,1.-w+softness,k);
}
void main(){
 vec3 n=unitVector(N);
 if(n.z<-.07)n=-n;
 vec3 v=vec3(0.,0.,1.);
 vec3 r=reflect(-v,n);
 float m=finish.x,t=finish.y;
 float f=pow(1.-clamp(n.z,0.,1.),3.);
 vec3 key=normalize(vec3(-.35,.66,.74));
 vec3 fill=normalize(vec3(.89,.17,.43));
 float a=max(dot(n,key),0.);
 float b=max(dot(n,fill),0.);
 vec3 dif=C*(vec3(.22,.26,.26)+a*vec3(1.1,.99,.84)+b*vec3(.36,.5,.64));
 float s=.025+.20*t;
 vec3 env=vec3(.074,.103,.121)+vec3(.47,.46,.39)*(.5+.5*r.y);
 env+=vec3(2.4,2.3,1.85)*bar(r,vec3(-.3,.8,.55),.13,s);
 env+=vec3(.8,1.20,1.52)*bar(r,vec3(.97,.19,.12),.060,s);
 env+=vec3(.78,.64,.46)*bar(r,vec3(-.7,-.62,.13),.07,s);
 env+=vec3(.51,.49,.41)*smoothstep(.98-s,1.,cos(10.*r.x))*smoothstep(0.,.8,r.y);
 vec3 spec=mix(vec3(.055),C,m)*env;
 vec3 col=dif*(1.-.62*m)+spec+f*vec3(.20,.23,.22);
 if(finish.z>.5){col=.11*env+vec3(.035,.11,.121)+f*vec3(.53,.65,.67)+C*.046;}
 col=(col*(2.51*col+.03))/(col*(2.43*col+.59)+.14);
 frag=vec4(pow(clamp(col,0.,1.),vec3(.4545)),finish.z>1.5?.23+.61*f:1.);
}`;
let program;
const u={};
const pending=new Map();
let objects=[],current=null,rot=[0,0],target=[0,0,0],magnification=1,fit=1,loading=0;
let playing=false,requestTick=0,last=0,drag=null;
function init(){
 if(!gl||!window.DecompressionStream)return false;
 program=gl.createProgram();
 for(const [kind,src] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
  const sh=gl.createShader(kind);gl.shaderSource(sh,src);gl.compileShader(sh);
  if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(sh));
  gl.attachShader(program,sh);
 }
 gl.linkProgram(program);
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(program));
 gl.useProgram(program);
 for(let n of ['halfSize','center','shift','target','spin','turn','aspect','zoom','finish'])u[n]=gl.getUniformLocation(program,n);
 gl.enable(gl.DEPTH_TEST);
 gl.clearColor(0,0,0,0);
 return true;
}
const ready=init();
function receive(id,desc,data){
 const hit=pending.get(id);
 if(hit)hit.resolve([desc,data]);
}
function read(id){
 if(pending.has(id)) return pending.get(id).promise;
 let resolve,reject;
 const promise=new Promise((ok,err)=>{resolve=ok;reject=err});
 const s=document.createElement('script');
 s.src='library/packed/'+table.get(id).packet;
 s.onerror=()=>reject(Error('The packed model is missing.'));
 pending.set(id,{promise,resolve,reject});
 document.head.append(s);
 promise.then(()=>{pending.delete(id);s.remove()},()=>{pending.delete(id);s.remove()});
 return promise;
}
async function upload(id,revision){
 const [desc,data]=await read(id);
 if(revision!==loading)return null;
 const bin=atob(data);
 const z=new Uint8Array(bin.length);
 for(let i=0;i<z.length;++i)z[i]=bin.charCodeAt(i);
 const ds=new Blob([z]).stream().pipeThrough(new DecompressionStream('deflate'));
 const array=await new Response(ds).arrayBuffer();
 if(revision!==loading)return null;
 if(array.byteLength!==desc.byteLength)throw Error('Incomplete geometry');
 const vertex=gl.createBuffer(),index=gl.createBuffer();
 gl.bindBuffer(gl.ARRAY_BUFFER,vertex);gl.bufferData(gl.ARRAY_BUFFER,array,gl.STATIC_DRAW);
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,index);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,array,gl.STATIC_DRAW);
 return {...desc,id,vertex,index};
}
function remove(list){
 if(!gl)return;
 for(const x of list) if(x){gl.deleteBuffer(x.vertex);gl.deleteBuffer(x.index)}
}
function render(){
 if(!ready)return;
 const w=canvas.clientWidth,h=canvas.clientHeight;
 if(!w||!h)return;
 const px=Math.min(devicePixelRatio,2,2060/w,1320/h);
 if(canvas.width!==Math.round(w*px)||canvas.height!==Math.round(h*px)){canvas.width=Math.round(w*px);canvas.height=Math.round(h*px);}
 const aspect=w/h;
 gl.viewport(0,0,canvas.width,canvas.height);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 if(!objects.length)return;
 const track=current==='wheel'?library.wheel.frames[Number(frame.value)-1]:null;
 if(track)target=[2.16,1.61+.41*(track[0][1]-1.65),1.2];
 gl.uniform1f(u.aspect,aspect);
 gl.uniform1f(u.zoom,fit*magnification*Math.min(1,aspect));
 gl.uniform2fv(u.turn,rot);gl.uniform3fv(u.target,target);
 objects.forEach((entry,i)=>{
   const pose=track?track[i]:[0,0,0,0,0,0,1];
   gl.bindBuffer(gl.ARRAY_BUFFER,entry.vertex);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,entry.index);
   gl.uniform3fv(u.halfSize,entry.half);gl.uniform3fv(u.center,entry.center);
   gl.uniform3fv(u.shift,pose.slice(0,3));gl.uniform4fv(u.spin,pose.slice(3));
   const shell=entry.id.startsWith("filament-");
   for(let pass=0;pass<(shell?3:1);pass++){
    if(pass===1)gl.colorMask(false,false,false,false);
    if(pass===2){
     gl.colorMask(true,true,true,true);
     gl.enable(gl.BLEND);gl.depthFunc(gl.EQUAL);
     gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
    }
    for(const [start,count,num,kind,pbr] of entry.groups){
     if(shell&&pbr[2]!==Number(pass>0))continue;
     gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.SHORT,true,12,start);
     gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,3,gl.BYTE,true,12,start+6);
     gl.enableVertexAttribArray(2);gl.vertexAttribPointer(2,3,gl.UNSIGNED_BYTE,true,12,start+9);
     gl.uniform3fv(u.finish,pass===2?[pbr[0],pbr[1],2]:pbr);
     if(!num)gl.drawArrays(gl.TRIANGLES,0,count);
     else gl.drawElements(gl.TRIANGLES,num,kind===2?gl.UNSIGNED_SHORT:gl.UNSIGNED_INT,start+count*12);
    }
   }
   if(shell){gl.disable(gl.BLEND);gl.depthFunc(gl.LESS)}
 });
}
function time(){
 el('clock').textContent=frame.value.padStart(3,'0')+' / 312';
 render();
}
function stop(){
 playing=false;cancelAnimationFrame(requestTick);play.textContent='Play';
}
function tick(now){
 if(!playing)return;
 const f=1+Math.floor((now-last)*library.wheel.fps/1000);
 if(f!==Number(frame.value)){frame.value=Math.max(1,Math.min(f,312));time()}
 if(f>=312){stop();return}
 requestTick=requestAnimationFrame(tick);
}
function reset(){
 magnification=1;rot=current==='wheel'?[.12,.15]:[-.38,.24];
 if(current?.match(/drive-belt-(belt|rupture)$/))rot=[-.68,.93];
 if(current==='drive-belt-splice')rot=[-1.14,.45];
 if(current==='drive-belt-journal')rot=[-.9,.32];
 if(current==='glass-001'||current==='glass-128')rot=[-.24,.98];
 if(current?.includes('pendulum'))rot=[-.18,-.06];
 render();
}
async function show(id){
 stop();
 const revision=++loading;
 current=id;frame.value=1;play.disabled=true;
 remove(objects);objects=[];reset();time();
 canvas.dataset.ready='';
 if(!ready){info.textContent='For a rotating preview, open this page in a browser with WebGL 2 and built-in decompression. The downloads still work.';return}
 info.textContent='Loading the geometry…';
 const names=id==='wheel'?library.wheel.ids:[id];
 let loaded=[];
 try{
  // Load a few buffers together to keep browser memory bounded.
  for(let i=0;i<names.length;i+=5){
   const next=await Promise.all(names.slice(i,i+5).map(k=>upload(k,revision)));
   loaded.push(...next);
   if(revision!==loading){remove(loaded);return}
  }
  objects=loaded;
  if(id==='wheel'){fit=.166;play.disabled=false}
  else {fit=.803/Math.max(...objects[0].half);target=objects[0].center;if(id==='drive-belt-journal'||id==='cascade-rollers')fit*=.84;if(id.startsWith('drive-belt-')&&id.match(/belt$|rupture$/))fit*=1.54}
  info.textContent='';render();canvas.dataset.ready=id;
 }catch(e){remove(loaded);if(loading===revision)info.textContent='Could not load the part. Keep the library folder beside this page.';console.error(e)}
}
play.onclick=()=>{
 if(playing)stop();else{
   if(frame.value==='312'){frame.value=1;time()}
   last=performance.now()-(Number(frame.value)-1)*1000/24;
   play.textContent='Pause';playing=true;requestTick=requestAnimationFrame(tick);
 }
};
frame.oninput=()=>{stop();time()};
el('reset').onclick=reset;
function zoom(k){magnification=Math.min(6,Math.max(.33,magnification*k));render()}
el('down').onclick=()=>zoom(.8);
el('up').onclick=()=>zoom(1.25);
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,rot[0],rot[1]]};
canvas.onpointermove=e=>{if(!drag)return;rot=[drag[2]+(e.clientX-drag[0])*.009,drag[3]+(e.clientY-drag[1])*.009];render()};
canvas.onlostpointercapture=canvas.onpointerup=canvas.onpointercancel=()=>{drag=null};
canvas.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.00095))},{passive:false});
canvas.onkeydown=e=>{
 const k=e.key;
 if(k.startsWith('Arrow')){
  e.preventDefault();rot[0]+=(Number(k==='ArrowRight')-Number(k==='ArrowLeft'))*.14;
  rot[1]+=(Number(k==='ArrowDown')-Number(k==='ArrowUp'))*.14;render()
 }else if(k==='+'||k==='=')zoom(1.2);else if(k==='-')zoom(1/1.2);else if(k==='0')reset();
};
new ResizeObserver(render).observe(canvas);
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
return {receive,show,stop};
})();
