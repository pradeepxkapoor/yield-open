// YIELD, forward sensor integration via Vulkan hardware ray queries.
StructuredBuffer<float4> src;
StructuredBuffer<float4> xf;
RWStructuredBuffer<float4> vertices;
uint count;
[numthreads(128,1,1)]
void transformMain(uint3 tid:SV_DispatchThreadID){
    uint i=tid.x;if(i>=count)return;
    float4 p=src[i*3];uint k=(uint)p.w*3;
    float3 n=src[i*3+1].xyz;
    float4 x=xf[k],y=xf[k+1],z=xf[k+2];p.w=1;
    vertices[i*2]=float4(dot(x,p),dot(y,p),dot(z,p),1);
    vertices[i*2+1]=float4(dot(x.xyz,n),dot(y.xyz,n),dot(z.xyz,n),0);
}
RaytracingAccelerationStructure scene;
StructuredBuffer<float4> mesh;
StructuredBuffer<uint4> prims;
StructuredBuffer<float4> cfg;
Texture3D<float4> noiseTex;
Texture3D<float2> volumeTex;
SamplerState linearRepeat;
RWStructuredBuffer<float4> film;
uint startSample,numSamples;
static const float PI=3.14159265359, TAU=6.28318530718;
static const float INF=10000.0;
uint mix32(uint v) {
    v ^= v >> 16; v *= 0x7feb352du; v ^= v >> 15; v *= 0x846ca68bu; v ^= v >> 16;
    return v;
}
float rnd(inout uint seed){
    seed=seed*747796405u+2891336453u;
    uint x=((seed>>((seed>>28u)+4u))^seed)*277803737u;
    return float(((x>>22u)^x)>>8u)*5.96046447754e-8;
}
float2 ran2(inout uint seed){float a=rnd(seed);float b=rnd(seed);return float2(a,b);}
float2 disk(float2 a){
    float t=TAU*a.x;
    return float2(cos(t),sin(t))*sqrt(a.y);
}
float3 hemi(float3 n,float2 d){
    float3 u=normalize(cross(n,abs(n.z)<.99?float3(0,0,1):float3(0,1,0)));
    return u*d.x+cross(n,u)*d.y+n*sqrt(saturate(1-dot(d,d)));
}
float max3(float3 a){return max(a.r,max(a.g,a.b));}
float lum(float3 a){return dot(a,float3(.2126,.7152,.0722));}
float pow5(float f){float p=f*f;return p*p*f;}
float3 schlick(float3 r,float c){return r+(1.-r)*pow5(1.-saturate(c));}
float3 normOr(float3 x,float3 y){return dot(x,x)>.01?normalize(x):y;}
#include "metal.slang"
struct Hit {uint k;float dist;float3 w;};
Hit intersect(float3 o,float3 d,float nearT,float farT){
    RayDesc ray;
    ray.Origin=o;ray.Direction=d;ray.TMin=nearT;ray.TMax=farT;
    RayQuery<RAY_FLAG_FORCE_OPAQUE | RAY_FLAG_SKIP_PROCEDURAL_PRIMITIVES> q;
    q.TraceRayInline(scene,0,0xFF,ray);q.Proceed();
    Hit h;
    h.k=0xffffffffu;h.dist=farT;h.w=0;
    if(q.CommittedStatus()==COMMITTED_TRIANGLE_HIT){
        h.k=q.CommittedPrimitiveIndex();h.dist=q.CommittedRayT();
        float2 b=q.CommittedTriangleBarycentrics();h.w=float3(1.-b.x-b.y,b);
    }
    return h;
}
float vis(float3 o,float3 d,float nearT,float farT){
    RayDesc ray;
    ray.Origin=o;ray.Direction=d;ray.TMin=nearT;ray.TMax=farT;
    RayQuery<RAY_FLAG_FORCE_OPAQUE | RAY_FLAG_SKIP_PROCEDURAL_PRIMITIVES | RAY_FLAG_ACCEPT_FIRST_HIT_AND_END_SEARCH> q;
    q.TraceRayInline(scene,0,0xff,ray);q.Proceed();
    if(q.CommittedStatus()!=COMMITTED_TRIANGLE_HIT)return 1.;
    uint m=prims[q.CommittedPrimitiveIndex()].w;
    return (m==GLASS||m==CHIP)?.69:0.;
}
float3 background(float3 d){
    float3 upper=cfg[7].rgb*(.17+.63*saturate(d.z));
    float3 horizon=lerp(float3(.24,.182,.118),float3(.073,.123,.178),saturate(d.x*.5+.5));
    float side=abs(d.x+.41*d.y);
    float radiance=.92*smoothstep(.935,1.12,side)*smoothstep(-.05,.46,d.z);
    float3 r=lerp(horizon,upper,saturate(d.z*2+.075))*(.45+.55*smoothstep(-.6,.2,d.z));
    return (r+radiance*float3(1,.91,.83))*cfg[6].y;
}
float3 panel(float3 o,float3 d,float distance){
    float3 a=0;
    for(uint i=0;i<(uint)cfg[7].w;i++){
        uint j=10+4*i;float4 l=cfg[j],u=cfg[j+1],v=cfg[j+2];
        if(cfg[j+3].w>.5)continue;   // a hidden emitter: lights the scene, never seen as a panel
        float3 n=cross(u.xyz,v.xyz);
        float den=dot(d,n);
        if(den<1e-6)continue;
        float t=dot(l.xyz-o,n)/den;
        if(t<0.||t>=distance)continue;
        float3 p=o+d*t-l.xyz;
        float2 uv=abs(float2(dot(p,u.xyz),dot(p,v.xyz)))*4./float2(u.w*u.w,v.w*v.w);
        float edge=1-smoothstep(.962,1.024,max(uv.x,uv.y));
        a+=cfg[j+3].rgb*(l.w*edge*(1.-.25*dot(uv,uv)));
    }
    return a;
}
float3 brdf(Surface b,float3 view,float3 L,bool spec){
    float3 n=b.n;
    float nv=max(.002,dot(n,view));
    float nl=max(0.,dot(n,L));
    float3 h=normalize(view+L);float nh=saturate(dot(n,h));float hv=saturate(dot(h,view));
    float alpha=max(.003,b.rough*b.rough);float a2=alpha*alpha;
    float dr=nh*nh*(a2-1)+1;
    float D=a2/(PI*dr*dr);
    float vg=(nl*sqrt((1.-a2)*nv*nv+a2)+nv*sqrt((1.-a2)*nl*nl+a2));
    float3 F=schlick(b.f,hv);
    return nl*(b.a*(1.-F)*(1./PI)+(spec?F*D*(.5/max(vg,.002)):float3(0.)));
}
float3 ggx(float3 n,float3 view,float rough,float2 e){
    // Visible normal sampling in stretched space
    float3 t=normalize(cross(n,abs(n.z)>.99?float3(0,1,0):float3(0,0,1)));
    float3 b=cross(n,t);
    float a=rough*rough;
    float3 v=normalize(float3(a*dot(view,t),a*dot(view,b),max(.001,dot(view,n))));
    float3 T=dot(v.xy,v.xy)>1e-9?normalize(float3(-v.y,v.x,0)):float3(1,0,0);
    float2 k=disk(e);float s=.5*(1+v.z);
    k.y=lerp(sqrt(saturate(1.-k.x*k.x)),k.y,s);
    float3 h=T*k.x+cross(v,T)*k.y+v*sqrt(saturate(1.-dot(k,k)));
    return normalize(a*h.x*t+a*h.y*b+max(0.,h.z)*n);
}
float4 cloud(float3 o,float3 d,float dmax,inout uint seed){
    float4 box=cfg[40],size=cfg[41];
    if(box.w<=0)return float4(0,0,0,1);
    float3 inv=1./d;
    float3 t0=(box.xyz-o)*inv,t1=(box.xyz+size.xyz-o)*inv;
    float3 v0=min(t0,t1),v1=max(t0,t1);
    float a=max(max(v0.x,v0.y),max(0.,v0.z));
    float b=min(min(v1.x,v1.y),min(v1.z,dmax));
    if(b<=a)return float4(0,0,0,1);
    float3 color=0.;float tr=1.;
    float ds=max((b-a)/62.,size.w);
    float offset=rnd(seed);
    float3 ld=normalize(cfg[10].xyz-box.xyz-.5*size.xyz);
    float mu=dot(ld,d);
    float phase=.33+.32/max(.1,pow(1.23-.9*mu,1.5));
    for(float t=a+offset*ds;t<b&&tr>.005;t+=ds){
        float3 p=o+d*t;
        float3 q=(p-.39*cfg[43].z*float3(.43,-.33,1.1))*cfg[42].w;
        float3 warp=(tex(q*2.1).xyz-.5)*.132+(tex(q*4.7).yzx-.5)*.081+(tex(q*11.42).xyz-.5)*.043;
        float3 coord=(p+warp*(3.15/cfg[42].w)-box.xyz)/size.xyz;
        float2 grid=volumeTex.SampleLevel(linearRepeat,clamp(coord,.005,.995),0);
        if(grid.x<.0003)continue;
        float curl=clamp(.845+2.38*(noise(q*3.7)-.5)+1.35*(noise(q*13.)-.5)+1.27*(noise(q*29.)-.5),.043,3.8);
        float density=grid.x*curl*box.w;
        float extinction=exp(-ds*density);
        float3 lit=cfg[42].rgb*(float3(.124,.162,.212)+phase*cfg[13].rgb*(.11+2.51*grid.y*grid.y));
        color+=lit*(1.-extinction)*tr;
        tr*=extinction;
    }
    return float4(color,tr);
}
float3 integrate(float3 o,float3 d,inout uint seed,float3 lightXi,out float depth){
    float3 L=0;float3 beta=1.;
    float st=cfg[43].y;
    float eps=st*.0000085;
    float tscene=0;
    bool inside=false;bool glossy=true;bool diffuse=false;
    float eta=1.513;
    depth=200.;
    int scatters=0;
    for(int bounce=0;bounce<12;bounce++){
        Hit hit=intersect(o,d,eps,INF);
        float len=hit.dist;
        if(bounce==0){
            depth=min(len,200.*st);
            if(cfg[40].w>0){
                float4 vol=cloud(o,d,len,seed);
                L+=vol.rgb;beta*=vol.w;
                if(vol.w<.007)break;
            }
        }
        if(inside)beta*=exp(-min(len,.16*st)*float3(5.6,1.05,2.42)/st);
        if(glossy&&bounce>0) L+=beta*panel(o,d,len);
        if(hit.k==0xffffffffu){L+=beta*background(d);break;}
        if(bounce==0 || inside || glossy){
            float3 fog=cfg[9].xyz;
            float tr=exp(-cfg[6].x*min(len/st,100.));
            L+=beta*(1.-tr)*fog;
            beta*=tr;
        }
        float3 p=o+d*len;tscene+=len;
        uint4 f=prims[hit.k];
        uint m=f.w;
        float4 s0=src[3*f.x+1];
        float par=s0.w;
        if(m>=30){
            float3 light=(m==39)?cfg[52].rgb*cfg[52].w:emit(m,p,par);   // 39: a filament driven by the scene
            if(m==38){
                float life=saturate((cfg[43].z-par)/max(.004,src[3*f.x+2].w));
                float3 incandescent=lerp(float3(1.,.51,.134),float3(.972,.073,.006),sqrt(life));
                light=incandescent*(23.13*pow(1.-life,1.46));
            }
            L+=beta*(diffuse?min(light,float3(2.5)):light);
            break;
        }
        float3 a=mesh[2*f.x].xyz;float3 b=mesh[2*f.y].xyz;float3 c=mesh[2*f.z].xyz;
        float3 ng=normalize(cross(b-a,c-a));
        bool front=dot(ng,d)<0.;ng=front?ng:-ng;
        float3 ns=normOr(mesh[2*f.x+1].xyz*hit.w.x+mesh[2*f.y+1].xyz*hit.w.y+mesh[2*f.z+1].xyz*hit.w.z,ng);
        ns=dot(ns,ng)<0.? -ns:ns; ns=dot(ns,d)>.0001?ng:ns;
        float4 texc=src[3*f.x+2]*hit.w.x+src[3*f.y+2]*hit.w.y+src[3*f.z+2]*hit.w.z;
        float3 v=-d;
        if(m==GLASS || m==CHIP){
            float3 gr=texc.xyz;
            float3 norm=normalize(ns+(m==CHIP?.053:.0008)*micro(gr*1095.).rgb+(m==CHIP?.027:.0007)*micro(gr*153.).rgb);
            float ior=eta;
            float ci=saturate(dot(norm,v));float r=inside?ior:1./ior;
            float ct=1.-r*r*(1-ci*ci);
            float F=1.;
            if(ct>0.){
                float cc=sqrt(ct);
                float rs=(r*ci-cc)/max(1.e-6,r*ci+cc);float rp=(ci-r*cc)/max(1.e-6,ci+r*cc);
                F=.5*(rs*rs+rp*rp);
            }
            if(rnd(seed)<F) {
                d=reflect(d,norm);
                o=p+ng*eps;
            }else{
                d=normalize(d*r+norm*(r*ci-sqrt(max(0.,ct))));
                o=p-ng*eps;inside=!inside;
            }
            if(m==CHIP){
                L+=beta*float3(.029,.045,.048)*(.35+.65*abs(ng.z));
                beta*=float3(.958,.971,.969);
            }
            glossy=true;
            if(bounce==11)L+=beta*background(d);
            continue;
        }
        inside=false;
        Surface surf=surface(m,texc.xyz,ns,p,par,texc.w,tscene);
        float3 n=surf.n;
        if(dot(n,v)<.003)n=ns;
        surf.n=n;
        // Rectangular softboxes. Sample direct light for diffuse and broader specular lobes.
        uint nL=(uint)cfg[7].w;
        bool mirror=surf.rough<.355;
        if(nL>0){
            float3 k=bounce==0?lightXi:float3(ran2(seed),rnd(seed));
            uint l=min(nL-1,(uint)(k.z*nL));
            uint j=10+l*4;
            float4 lt=cfg[j],u=cfg[j+1],w=cfg[j+2];
            float3 light=lt.xyz+(k.x*2-1)*u.xyz+(k.y*2-1)*w.xyz;
            float3 wi=light-p;
            float dist=length(wi);wi/=dist;
            float cosL=saturate(dot(wi,normalize(cross(u.xyz,w.xyz))));
            if(dot(n,wi)>0. && cosL>0.){
                float val=u.w*w.w*lt.w*(float)nL*cosL/(dist*dist);
                float sh=vis(p+eps*ng,wi,eps,dist-eps);
                if(cfg[40].w>0 && bounce==0){
                    float3 uvw=(p-cfg[40].xyz)/cfg[41].xyz;
                    if(all(uvw>0)&&all(uvw<1.)){
                       float shade=volumeTex.SampleLevel(linearRepeat,clamp(uvw,.005,.995),0).y;
                       sh*=lerp(1.,shade,l==0?.83:.36);
                    }
                }
                float3 add=val*sh*cfg[j+3].xyz*brdf(surf,v,wi,!mirror);
                L+=beta*min(add,float3(14.));
            }
        }
        // Warm reflected light local to metal-on-metal contact patches.
        if(bounce==0 && cfg[46].w>.001){
            for(uint li=0;li<4;li++){
                float4 spark=cfg[46+li];float3 wi=spark.xyz-p;
                float d2=dot(wi,wi);
                if(d2>2.9||d2<.00001||spark.w<.001||dot(n,wi)<=0)continue;
                float dist=sqrt(d2);
                wi/=dist;
                float sh=vis(p+eps*ng,wi,eps,max(.001,dist-.063));
                float3 br=brdf(surf,v,wi,true);
                float3 rad=sh*(1.-smoothstep(1.34,2.9,d2))*min(br,1.72)*float3(1.,.286,.052)*spark.w/(.067+d2);
                L+=beta*rad;
            }
        }
        // A point source on the filament (a lamp inside the scene), shadowed, dimmed through glass.
        if(cfg[50].w>0.){
            float3 wi=cfg[50].xyz-p;float d2=max(dot(wi,wi),1.e-6);float dist=sqrt(d2);wi/=dist;
            if(dot(n,wi)>0.){
                float sh=vis(p+eps*ng,wi,eps,max(eps,dist-cfg[51].w));
                float3 add=sh*brdf(surf,v,wi,!mirror)*cfg[51].rgb*cfg[50].w/d2;
                L+=beta*min(add,float3(30.));
            }
        }
        // Low-order skylight for the long, dark room behind the camera.
        L+=beta*surf.a*cfg[7].rgb*(cfg[6].w*(.64+.36*n.z));
        if(++scatters>=3)break;
        float3 F=schlick(surf.f,max(.01,dot(n,v)));
        float specW=lum(F);float difW=lum(surf.a);
        float ps=clamp(specW/(specW+difW+.00001),.094,.974);
        if(difW<.008)ps=1.;
        if(rnd(seed)<ps){
            float3 h=ggx(n,v,surf.rough,ran2(seed));
            d=reflect(-v,h);
            if(dot(d,n)<=0.||dot(d,ng)<=-.02)break;
            float nl=dot(d,n);float a2=pow(surf.rough,4);
            float g1=2.*nl/(nl+sqrt(nl*nl*(1.-a2)+a2));
            beta*=schlick(surf.f,dot(v,h))*g1/ps;
            glossy=mirror;
        }else{
            d=hemi(n,disk(ran2(seed)));
            beta*=surf.a*(1.-F)/(1.-ps);
            diffuse=true;glossy=false;
        }
        o=p+eps*ng;
        if(max3(beta)<.015)break;
    }
    return max(L,0.);
}
[numthreads(8,8,1)]
void renderMain(uint3 id:SV_DispatchThreadID){
    uint2 size=uint2(cfg[5].xy);
    if(any(id.xy>=size))return;
    uint i=id.y*size.x+id.x;
    uint frame=(uint)cfg[5].z;
    uint seed=mix32(i+0x120da3du*(frame%32));
    float2 scr=ran2(seed),off=ran2(seed),offL=ran2(seed);float l=rnd(seed);
    float4 eye=cfg[0],forward=cfg[1],right=cfg[2],up=cfg[3];
    float4 res=0.;
    if(startSample>0)res=film[i];
    for(uint t=0;t<numSamples;t++){
        uint j=t+startSample;
        uint st=mix32(seed^(0xa24baed5u*(j+1)));
        float2 sub=frac(scr+float2(.754877666,.569840291)*j);
        float2 uv=(float2(id.xy)+sub-.5*float2(size))*float2(2.,-2.)/size.x;
        float r2=dot(uv,uv); uv*=1.+.009*r2+.003*r2*r2;
        float3 d=forward.xyz+eye.w*(right.xyz*uv.x+up.xyz*uv.y);
        float2 iris=disk(frac(off+float2(.43844718,.81917251)*j));
        float3 dof=(right.xyz*iris.x+up.xyz*iris.y)*forward.w;
        float3 dir=normalize(d*right.w-dof);
        float3 xi=frac(float3(offL,l)+float3(.31268191,.67104361,.41421356)*j);
        float depth;
        float3 rgb=integrate(eye.xyz+dof,dir,st,xi,depth);
        rgb=all(isfinite(rgb))?min(rgb,26.):0.;
        res+=float4(rgb,depth);
    }
    film[i]=res;
}
