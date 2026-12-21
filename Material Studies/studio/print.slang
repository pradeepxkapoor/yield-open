// Linear-light reconstruction, lens scatter, fine grain and a soft print shoulder.
StructuredBuffer<float4> cfg;
StructuredBuffer<float4> film;
RWStructuredBuffer<float4> clean;
StructuredBuffer<float4> dev;
RWStructuredBuffer<float4> halo;
StructuredBuffer<float4> bright;
RWStructuredBuffer<uint> outputPix;
float lum(float3 v){return dot(v,float3(.2126,.7152,.0722));}
uint hash(uint v){v^=v>>16;v*=0x7feb352d;v^=v>>15;v*=0x846ca68b;return v^(v>>16);}
float rand1(uint i){return (hash(i)>>8)*(1./16777216.);}
uint addr(int2 p,int2 size){p=clamp(p,0,size-1);return p.y*size.x+p.x;}
float3 fit(float3 v){
    // Gentle toe, neutral highlights
    v=max(float3(.0),v-.002);
    float3 a=(v*(2.14*v+.0935))/(v*(2.07*v+.658)+.157);
    a=lerp(a,float3(lum(a)),.05);
    return saturate(a);
}
[numthreads(8,8,1)]
void finishMain(uint3 id:SV_DispatchThreadID){
    int2 sz=int2(cfg[5].xy),p=int2(id.xy);if(any(p>=sz))return;
    uint i=addr(p,sz);
    float4 c=film[i]/cfg[5].w;
    float l=lum(c.xyz);
    float level=clamp(sqrt(64./cfg[5].w),.5,2.);
    float sigma=(.024+.25*min(l,.46))*level;
    float3 acc=c.xyz;float sw=1.;
    for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++){
        if(x==0&&y==0)continue;
        float4 v=film[addr(p+int2(x,y),sz)]/cfg[5].w;
        float3 df=(v.xyz-c.xyz)/sigma;
        float z=abs(c.w-v.w)/max(.0001,.014*c.w);
        float w=exp(-.42*(x*x+y*y)-.22*dot(df,df)-min(10.,z*.57));
        sw+=w;acc+=v.xyz*w;
    }
    float3 outc=lerp(c.xyz,acc/sw,.83);
    clean[i]=float4(outc*cfg[3].w*cfg[8].rgb,c.w);
}
[numthreads(8,8,1)]
void haloMain(uint3 id:SV_DispatchThreadID){
    int2 sz=int2(cfg[5].xy),p=int2(id.xy);int2 q=(sz+3)/4;if(any(p>=q))return;
    float3 sum=0.;
    for(int y=0;y<4;y++)for(int x=0;x<4;x++){
        float3 v=dev[addr(p*4+int2(x,y),sz)].xyz;
        float l=lum(v);
        sum+=v*smoothstep(.14,1.4,l)*(1./16.);
    }
    halo[addr(p,q)]=float4(sum,1.);
}
[numthreads(8,8,1)]
void blurMain(uint3 id:SV_DispatchThreadID){
    int2 sz=(int2(cfg[5].xy)+3)/4,p=int2(id.xy);if(any(p>=sz))return;
    float3 sum=0.;float sw=0.;
    float k=sz.x/480.;
    for(int u=-52;u<=52;u++){
        float3 c=bright[addr(p+int2(int(round(u*k)),0),sz)].xyz;
        float w=.58*exp(-.127*u*u)+.25*exp(-.0072*u*u)+.037*exp(-.00044*u*u);
        sw+=w;sum+=c*w;
    }
    halo[addr(p,sz)]=float4(sum/sw,1.);
}
float3 fetch(int2 p,int2 sz){return dev[addr(p,sz)].rgb;}
[numthreads(8,8,1)]
void gradeMain(uint3 id:SV_DispatchThreadID){
    int2 sz=int2(cfg[5].xy),p=int2(id.xy);int2 q=(sz+3)/4;if(any(p>=sz))return;
    uint i=addr(p,sz);
    float2 uv=(float2(p)+.5)/sz-.5;
    float rr=dot(uv*float2(1.12,1.),uv*float2(1.12,1.));
    float3 c=fetch(p,sz);
    float3 avg=(fetch(p+int2(1,0),sz)+fetch(p-int2(1,0),sz)+fetch(p+int2(0,1),sz)+fetch(p-int2(0,1),sz))*.25;
    c+=.107*(c-avg);
    int2 stepv=int2(sign(uv));
    float ab=.16*rr*min(2.,sz.x/1080.);
    c.r=lerp(c.r,fetch(p+stepv,sz).r,ab);
    c.b=lerp(c.b,fetch(p-stepv,sz).b,ab);
    float3 glow=0.;float denom=0.;
    float2 pt=(float2(p)+.5)*.25-.5;
    int2 a=int2(floor(pt));float2 w=frac(pt);
    float k=q.x/480.;
    for(int y=-38;y<=38;y++){
        float j=y*k;
        int2 r=a+int2(0,int(round(j)));
        float3 val=lerp(bright[addr(r,q)].rgb,bright[addr(r+int2(1,0),q)].rgb,w.x);
        float3 val1=lerp(bright[addr(r+int2(0,1),q)].rgb,bright[addr(r+int2(1,1),q)].rgb,w.x);
        float g=.58*exp(-.131*y*y)+.25*exp(-.0072*y*y)+.037*exp(-.00044*y*y);
        glow+=lerp(val,val1,w.y)*g;denom+=g;
    }
    glow/=denom;
    c=c*.964+cfg[4].x*glow*float3(.079,.059,.049);
    float vig=exp(-cfg[4].y*(.66*rr+.74*rr*rr));
    c*=vig;
    float l=lum(c);
    c=lerp(float3(l),c,.963);
    c*=lerp(float3(.937,1.,1.073),float3(1.036,1.,.958),saturate(l*2.1));
    c=fit(c);
    c=pow(max(.0,c),float3(.454545*cfg[43].w));
    c+=float3(.008,.011,.014)*(1.-smoothstep(.0,.34,lum(c)));
    uint t=hash(i+uint(cfg[5].z)*0x031de7ad);
    float grain=rand1(t)+rand1(t+2)+rand1(t+51)-1.5;
    c+=cfg[8].w*grain*(.006+.012*sqrt(saturate(lum(c)))*(1.-.6*lum(c)));
    uint3 v=uint3(saturate(c)*255+.5);
    outputPix[i]=v.x|(v.y<<8)|(v.z<<16)|0xFF000000u;
}
