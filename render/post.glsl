#version 300 es
precision highp float;
precision highp sampler2D;
out vec4 color;
uniform sampler2D a, b;
uniform vec2 size, dir;
uniform int step_;
uniform float weight;
vec3 film(vec3 x) { // soft shoulder that keeps orange orange
  float m = max(x.r, max(x.g, x.b)); vec3 one = (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14);
  float k = (m * (2.51 * m + .03)) / (m * (2.43 * m + .59) + .14); vec3 hue = x / max(m, 1e-4) * k;
  vec3 c = mix(hue, one, .35 + .65 * smoothstep(.8, 7., m)); float g = dot(c, vec3(.2126, .7152, .0722));
  return clamp(g + (c - g) * 1.10, 0., 1.);
}
void main() {
  vec2 uv = gl_FragCoord.xy / size;
  if (step_ == 0) color = vec4(texture(a, uv).rgb * weight, 1);                          // average of the samples
  else if (step_ == 1) { vec3 s = vec3(0); float w = 0.; for (int i = -14; i <= 14; i++) { float g = exp(-float(i * i) / 72.); s += texture(a, uv + dir * float(i)).rgb * g; w += g; } color = vec4(s / w, 1); }
  else if (step_ == 2) color = vec4(texture(a, uv).rgb * weight, 1);
  else { vec3 c = texture(a, uv).rgb * .90 + texture(b, uv).rgb; c = film(c * .92); color = vec4(pow(c, vec3(1. / 2.2)), 1); }
}
