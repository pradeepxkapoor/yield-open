// Material library for the test hall, evaluated in each part's rest coordinates.
static const uint FLOOR=0, BLACK=1, STEEL=2, BRASS=3, IRON=4, PAINT=5, RUBBER=6, GLASS=7, CHIP=8, AZURE=9, WHITE=10, BISQUE=11, ASH=12, CUT=13, CONC=14, CORE=15, BALL=16, ALLOY=17, BRONZE=18, ENAMEL=19, OXIDE=20, CABLE=21, DULL=22, RED=23, DEEP=24, BOARD=25, TILE=26, GRID=27, BRICK=28, MARBLE=29;
static const uint WARM=30, COOL=31, STRIP=32, LAMP=33, WHITEHOT=34, STREAK=35, DAY=36, GLIMMER=37;
float4 tex(float3 x) {return noiseTex.SampleLevel(linearRepeat,(x+.5f)*(1.f/128.f),0);}
float noise(float3 x) {return tex(x).x;}
float vary(float3 x) { return .53*noise(x)+.26*noise(x*2.13)+.135*noise(x*4.36)+.075*noise(x*8.91); }
float4 micro(float3 x) {return tex(x)-.5;}
float groove(float v, float w){return 1-smoothstep(.0,w,abs(frac(v+.5)-.5));}
float3 mx(float x,float3 y,float3 z){return lerp(y,z,saturate(x));}
struct Surface {float3 a; float3 f; float3 n; float rough;};
float3 emit(uint mat, float3 p, float par){
    if(mat==WARM)return float3(1,.57,.29)*5.7;
    if(mat==COOL)return float3(.44,.7,1)*3.8;
    if(mat==STRIP)return float3(.88,.94,1)*10.;
    if(mat==LAMP)return float3(1,.31,.065)*15.;
    if(mat==WHITEHOT)return float3(1,.8,.55)*16.;
    if(mat==STREAK)return float3(1,.095,.009)*3.3;
    if(mat==DAY)return float3(.74,.88,1)*(.45+1.5*par)*(.6+.55*noise(p*1.48));
    return float3(1,.7,.41)*max(.65,par);
}
float3 reflect0(float3 base,float metal){return lerp(float3(.04),base,metal);}
float3 bitan(float3 v,float3 n){return v-dot(n,v)*n;}
Surface surface(uint m,float3 pt,float3 n,float3 pos,float param,float attr,float dist){
    float3 p=pt;
    float3 alb=float3(.43);float met=0.,r=.46;float3 bump=0.;float fres=.041;
    float4 grain=micro(p*1083.);
    float4 mid=micro(p*61.);
    float4 broad=micro(p*3.49);
    float4 dust=micro(p*325.);
    float cutoff=1./(1.+dist*.12);
    float g=grain.x*cutoff+dust.x*.55;
    float v=mid.z*.57+broad.y*.43;
    float edge=smoothstep(.24,.46,mid.y+.09*g);
    // Ground steel, with honing marks, fogging and dark patina.
    if(m==FLOOR || m==TILE || m==MARBLE){
        float3 a=float3(.042,.055,.064);
        float wax=noise(p*float3(14,2.3,2))*.65+noise(p*float3(35,42,4))*.35;
        float4 hair=micro(p*float3(3,634,41));
        float q=abs(hair.x+hair.z*.13+broad.w*.06);
        float scratch=smoothstep(.388,.49,q)+smoothstep(.37,.51,abs(tex(p*float3(362,542,2)).w-.5));
        if(m==TILE){
            float2 uv=p.xy*float2(.48,.32);
            float seam=max(groove(uv.x,.003),groove(uv.y,.003));
            a=lerp(float3(.058,.067,.066),float3(.155,.139,.109),saturate(v+.15+g*.13));
            a*=1-.83*seam; a*=.6+.52*noise(floor(float3(uv,3)));
            wax=.63+.4*mid.w; r=.46+.4*broad.x+.14*g+.27*seam;
            bump=.023*mid.xyz+.13*dust.xyz;
            met=.13;
        } else {
            float f=vary(p*2);
            if(m==MARBLE){
                float vein=abs(noise(p*2+mid.y*.083+g*.016)-.46);
                a=lerp(float3(.035,.046,.05),float3(.21,.21,.18),.38*(1-smoothstep(.001,.021,vein)));
            }
            a+=.014*scratch+.004*g;
            met=.52; r=.145+.25*wax+.071*g+.11*scratch;
            bump=.019*hair.xyz+.012*dust.xyz+.011*mid.xyz+.002*grain.xyz;
            a*=.77+.42*f;
        }
        alb=a*(.93+.18*wax);
    } else if(m==STEEL || m==IRON || m==BRASS || m==BRONZE || m==BALL || m==ALLOY || m==CABLE || m==DULL || m==OXIDE){
        float4 line=micro(float3(p.xy*5,p.z*1024));
        float4 turn=micro(float3(length(p.xy)*1920,p.z*19,mid.z*.033));
        float scratch=max(smoothstep(.34,.51,abs(line.x)+.05*g),smoothstep(.36,.49,abs(turn.y)+.034*g));
        float freck=smoothstep(.265,.36,g*.4+mid.w*.65);
        float tarnish=saturate(.36+v*1.78+g*.23);
        float scuff=mid.y+.6*dust.w;
        alb=float3(.50,.54,.56);
        met=.965;
        r=.25+.085*g+.044*line.y+.055*scratch+.11*v;
        bump=.019*line.xyz+.015*dust.xyz+.019*grain.xyz+.008*mid.xyz;
        if(m==BRASS||m==BRONZE){
            alb=(m==BRASS)?float3(.79,.44,.131):float3(.488,.178,.071);
            alb*=1.-.45*tarnish-.22*freck;
            alb=lerp(alb,float3(.075,.13,.107),smoothstep(.30,.52,mid.w+.31*broad.z+.12*g+.12*dust.y)*(m==BRONZE?.72:.23));
            r+=.075*tarnish+.035*scuff-.07;
            bump+=.017*turn.xyz;
        }
        if(m==IRON||m==DULL||m==CABLE||m==OXIDE){
            float pit=smoothstep(.15,.52,mid.w+.34*g+broad.z*.32);
            float rust=(m==OXIDE)?saturate(tarnish+.24):max(0.,tarnish-.62)*pit;
            alb=(m==DULL)?float3(.24,.25,.255):float3(.10,.12,.132);
            if(m==CABLE)alb=float3(.17,.165,.137)*(.7+.3*cos(p.z*4500+p.x*230));
            alb=lerp(alb,float3(.242,.074,.021),rust);
            met=.85-.61*rust;
            r+=.107+.134*tarnish+.135*pit;
            bump+=.052*mid.xyz+.16*dust.xyz+.075*grain.xyz;
        }
        if(m==BALL){
            r=.032+.018*dust.w+.041*tarnish+.09*freck;
            alb=float3(.605,.644,.675);
            bump=.0025*mid.xyz+.0025*grain.xyz+.015*grain.xyz*freck;
        }
        if(m==ALLOY){
            float cold=clamp(attr,0.,1.);
            r=.177+.128*line.y+.043*mid.y+.049*g+.081*cold;
            float tt=pt.z;
            alb=float3(.516,.567,.601)*(.89+.093*broad.w+.06*line.z);
            bump=.014*line.xyz+.012*grain.xyz+.012*mid.xyz+.009*turn.xyz+(.008+cold*.074)*dust.xyz;
            float stripe=1-smoothstep(.032,.033,abs(tt-.83));
            stripe=max(stripe,1-smoothstep(.004,.005,abs(tt-.881)));
            stripe*=.95+.05*line.x;
            float flaking=cold*.414+mid.y*.192+g*.295+.34*dust.x+.19*broad.z;
            float bare=smoothstep(.411,.531,flaking);
            float streak=pow(saturate((turn.x+line.z)*1.5),9.)*smoothstep(.082,.33,cold);
            r+=.031+.056*cold+.064*streak;
            alb*=1.-.16*streak-.056*cold;
            alb=lerp(alb,float3(.605,.118,.023),stripe*(1.-bare));met-=.64*stripe*(1.-bare);
        }
        alb*=1.+.075*scuff+.059*g;
    } else if (m==BLACK||m==PAINT||m==RUBBER||m==ENAMEL||m==RED||m==DEEP||m==GRID) {
        float wear=smoothstep(.285,.47,mid.y*.8+broad.w*.3+.18*g+.20*dust.y);
        met=.31;r=.345+.09*v+.08*g;
        alb=float3(.029,.038,.044);
        if(m==RUBBER){alb=float3(.009,.012,.014);met=.03;r=.51+.073*g;}
        if(m==BLACK){met=.76;alb=float3(.047,.059,.066);r-=.04;}
        if(m==DEEP){met=.05;alb=float3(.013,.017,.024);r=.69;}
        if(m==PAINT||m==ENAMEL||m==RED){
            alb=(m==PAINT)?float3(.631,.186,.022):((m==ENAMEL)?float3(.028,.121,.14):float3(.45,.041,.011));
            alb*=.73+.52*noise(p*11.)+.09*g;
            alb=lerp(alb,float3(.112,.08,.056),wear);
            r+=wear*.23+.08*v;met+=.5*wear;
        }
        if(m==GRID){alb=float3(.084,.104,.111);met=.59;}
        bump=.035*dust.xyz+.052*grain.xyz+.032*mid.xyz;
    } else if(m==WHITE || m==AZURE || m==BISQUE){
        // Porcelain: oxide blue under clear glaze, fine crazing, hand-turned gilt lip.
        float u=pt.x;float t=pt.y;
        float4 wheel=micro(float3(pt.x*5.,pt.y*543,pt.z));
        float oxide=.49+.28*v+.29*dust.x;
        float3 milk=float3(.815,.777,.68)*(.94+.047*g+.08*oxide);
        alb=milk;met=.0;r=.124+.03*g+.029*v;
        bump=.008*grain.xyz+.006*mid.xyz+.007*wheel.xyz;
        if(m==AZURE){
            float3 blue=float3(.015,.057,.143)*(.65+.67*oxide);
            float theta=u*6.2831853;
            float z=t+.0008*broad.x+.00044*mid.z+.00012*g;
            float tw=theta*22.+.019*mid.w;
            // Lapped scallops on a dark glaze, with incised inner ribs.
            float x=frac(tw/6.2831853+.5)-.5;
            float motif=abs((z-.474)/.264);
            float d=length(float2(1.96*x,motif));
            float mask=1.-smoothstep(.97,1.,d);
            float gold=0.;
            float scallop=smoothstep(.73,.97,cos(31.*d+.48*mid.x));
            float ribs=smoothstep(.81,.98,cos(127*x+.6*mid.x+sin(11*motif)))*.32;
            float petals=smoothstep(.36,.94,cos(tw*2.0+.24*sin(z*39)))*.55;
            float indigo=smoothstep(.11,.115,z)*(1.-smoothstep(.852,.857,z));
            float flutes=.18+.62*mask+.078*scallop+.13*petals;
            float3 cobalt=blue*(.46+flutes)+float3(.026,.116,.118)*(.4+oxide)*ribs;
            cobalt=lerp(cobalt,milk,.6*(1.-smoothstep(.002,.012,abs(d-.98)))*indigo);
            float trim=1.-smoothstep(.011,.013,abs(z-.225));
            float fret=smoothstep(.70,.95,cos(tw*2.))*trim;
            float motif2=(1.-smoothstep(.003,.006,abs(d-.813)))*.58;
            gold=max(gold,motif2);gold=max(gold,fret);
            gold=max(gold,1.-smoothstep(.002,.003,abs(abs(z-.224)-.019)));
            gold=max(gold,1.-smoothstep(.002,.003,abs(abs(z-.794)-.007)));
            gold=max(gold,1.-smoothstep(.004,.005,abs(z-.849)));
            gold=max(gold,1.-smoothstep(.004,.006,abs(z-.112)));
            gold=max(gold,1.-smoothstep(.009,.011,abs(z-.991)));
            float medallion=smoothstep(.63,.86,cos(12.*theta+sin(52.*z)))*smoothstep(.875,.9,z)*(1.-smoothstep(.953,.96,z));
            alb=lerp(milk,cobalt,max(indigo,medallion));
            alb=lerp(alb,float3(.899,.527,.14),gold);met=.91*gold;
            float craze=1.-smoothstep(.001,.018,abs(mid.z+dust.z*.08));
            alb*=1.-.055*craze;
            r+=.055*gold+.055*craze;
        }
        if(m==BISQUE){alb=float3(.68,.592,.463)*(.85+.14*g+.26*mid.w);r=.66;bump=.38*dust.xyz+.58*grain.xyz+.16*mid.xyz;}
    } else if(m==ASH||m==CUT||m==BOARD){
        float3 q=p;
        float2 k1=(q.xz-float2(.106,.968))*float2(1.,.538);
        float2 k2=(q.xz-float2(-.132,1.278))*float2(1.,.679);
        float knots=exp(-51.*length(k1))*saturate(.6-2.5*q.y)+exp(-76.*length(k2));
        q.x+=.0084*sin(q.z*4.17+q.y*3.)+.0045*sin(q.z*7.2+q.y*7.5)+sign(k1.x)*.28*abs(k1.x)*exp(-424.*dot(k1,k1))+.31*(k2.x+.021)*exp(-1376.*dot(k2,k2));
        q.y+=.006*cos(q.z*5.5+q.x*6.07);
        float3 warped=q+float3(.005+.002*knots,-.005,0)*tex(q*float3(12,15,3)).xyz+.002*tex(q*float3(48,42,6)).xyz;
        float rings=length(warped.xy+float2(.16,.124)+.009*sin(q.z*4))*71.7;
        rings+=.42*sin(rings*.69)+.18*sin(rings*1.89)+.26*noise(q*float3(8.,7.,3.))+.088*noise(q*float3(44.,42.,8.));
        rings+=.14*sin(1.6*rings)+.047*g;
        float4 fiber=micro(warped*float3(1550.,1500.,8.));
        float4 strand=micro(warped*float3(370.,350.,4.));
        float pores=smoothstep(.232,.418,fiber.y+strand.z*.33);
        float late=1-smoothstep(.055,.24,abs(frac(rings)-.27));
        float swath=noise(q*float3(20.,25.,2.4));
        float c=.67+.39*strand.z+.35*fiber.w-.31*late-.46*pores+.13*mid.y+.065*g+.25*(swath-.44);
        float circle=length(k1*(1.+.18*g))+.002*grain.w;
        float knotEye=(1.-smoothstep(.005,.017,circle))+(1.-smoothstep(.004,.009,length(k2)+.001*sin(q.z*199.)));
        c-=knotEye*(.6+.17*cos(circle*1394.))+.19*knots*(1.+cos(844.*circle));
        float3 dark=float3(.183,.055,.016);
        alb=lerp(dark,float3(.817,.482,.183),saturate(c));
        alb*=.91+.13*strand.w-.43*knots-.32*knotEye+.077*mid.x;
        alb=lerp(alb,alb*float3(1.08,1.23,1.42),smoothstep(.37,.83,swath));
        if(m==CUT)alb*=float3(1.14,1.22,1.37);
        if(m==BOARD)alb*=float3(.54,.47,.39);
        r=.49+.13*pores+.05*g;
        bump=.23*fiber.xyz+.092*strand.xyz+.053*grain.xyz;
        bump.z*=.24;
        if(m==CUT)bump+=.13*grain.xyz;
    } else if(m==CONC||m==CORE||m==BRICK){
        float4 a=micro(p*23);
        float4 b=micro(p*124);
        float4 j=micro(p*778);
        bool core=(m==CORE);
        float3 col=(core?float3(.247,.226,.19):float3(.401,.376,.33));
        if(m==BRICK) col=float3(.3,.128,.086);   // Victorian red-brown brick
        float gravel=smoothstep(.06,.136,a.w*.54+mid.w*.46+b.z*.24+grain.z*.077);
        float holes=smoothstep(.27,.375,b.z+(.22*a.x)+.08*g);
        float pits=smoothstep(.275,.44,dust.z+b.y*.35+.21*grain.w);
        float form=.88+.18*noise(p*float3(5.,4.,87.));
        float darkstone=step(.0,mid.x);
        float3 pebble=lerp(float3(.093,.083,.073),float3(.457,.421,.362),darkstone);
        alb=lerp(col,pebble,gravel*(core?.89:.33));
        alb*=form*(.87+.40*v+.23*dust.x+.21*g+.14*j.x+.09*broad.x)*(1.-.65*holes-.73*pits);
        if(!core){
          float skin=.86+.21*vary(p*3.13)+.24*b.x+.21*a.z+.13*mid.x;
          float scar=smoothstep(.21,.39,.54*b.w+.76*a.y+.52*grain.x+.013*sin(p.z*433));
          float bleed=.31*noise(p*float3(65.,18.,3.1))+.12*noise(p*float3(290.,9.,6.));
          alb*=skin*(.814+bleed)*(.99-.434*scar);
        }
        r=.67+.17*v+.1*g;
        bump=(.38*j.xyz+.22*dust.xyz+.26*grain.xyz+.20*b.xyz+.12*a.xyz)*(core?1.51:1.13)+.51*b.xyz*holes+.74*dust.xyz*pits;
    }
    float3 ns=normalize(n+bitan(bump,n));
    Surface o;
    o.a=max(float3(.001),alb*(1-met));o.f=lerp(float3(fres),alb,met);o.rough=clamp(r,.023,.94);o.n=ns;
    return o;
}
