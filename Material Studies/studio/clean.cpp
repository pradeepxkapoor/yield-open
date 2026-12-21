#include <OpenImageDenoise/oidn.hpp>
#include <cstdio>
#include <cstring>
using namespace oidn;
static DeviceRef d; static FilterRef filt; static BufferRef a,b;
static bool ok(){
    const char *error=nullptr;
    auto status=d.getError(error);
    if(status!=Error::None){fprintf(stderr,"Image filter error: %s\n",error);return false;}
    return true;
}
extern "C" int prepare(int w,int h){
    d=newDevice(DeviceType::CUDA);d.commit();if(!ok())return 1;
    a=d.newBuffer(16*w*h,Storage::Device);b=d.newBuffer(16*w*h,Storage::Device);
    filt=d.newFilter("RT");
    filt.setImage("color",a,Format::Float3,w,h,0,16,16*w);
    filt.setImage("output",b,Format::Float3,w,h,0,16,16*w);
    filt.set("hdr",true);filt.set("inputScale",1.f);filt.commit();return ok()?0:2;
}
extern "C" int apply(float* p,int size,float detail){
    a.write(0,16*size,p);filt.execute();if(!ok())return 1;
    float* q=new float[size*4];b.read(0,16*size,q);
    for(int i=0;i<size;i++)for(int c=0;c<3;c++)p[i*4+c]=detail*p[i*4+c]+(1.f-detail)*q[i*4+c];
    delete[] q;return 0;
}
extern "C" void finish(){filt=FilterRef();a=BufferRef();b=BufferRef();d=DeviceRef();}
