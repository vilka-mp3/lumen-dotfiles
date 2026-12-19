#version 440
layout(location=0) in vec2 qt_TexCoord0;
layout(location=0) out vec4 fragColor;
layout(std140,binding=0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float progress;
    float ratio;
    float aspectA;
    float aspectB;
    vec4 lineColor;
};
layout(binding=1) uniform sampler2D frameA;
layout(binding=2) uniform sampler2D frameB;

vec2 cover(vec2 uv, float a) {
    return (uv-0.5)*min(vec2(1.0),vec2(ratio/a,a/ratio))+0.5;
}
void main() {
    vec2 uv=qt_TexCoord0;
    vec2 p=(uv-vec2(-.18,.43))*vec2(ratio,1.0);
    float radius=mix(0.0,length(vec2(ratio*1.18,.58))+.12,progress);
    float r=length(p);
    float x=r-radius;
    float arc=atan(p.y,p.x);
    float feather=.017+.033*abs(sin(arc*4.0));
    vec3 a=texture(frameA,cover(uv,aspectA)).rgb;
    vec3 b=texture(frameB,cover(uv,aspectB)).rgb;
    float amount=1.0-smoothstep(-feather,feather,x);
    float rim=1.0-smoothstep(.0,.002,abs(x));
    float echo=1.0-smoothstep(.0,.0013,abs(x-.033-.018*sin(arc*6.0)));
    float halo=exp(-abs(x)*43.0);
    vec3 film=mix(a,b,amount);
    film*=1.0-.54*halo;
    film+=(.28*halo+.83*rim+.23*echo)*lineColor.rgb;
    fragColor=vec4(film,1.0)*qt_Opacity;
}
