#version 300 es
precision highp float;
precision highp sampler2D;
out vec4 color;
uniform vec2 size;      // of the whole picture
uniform vec2 jitter;    // inside the pixel, for antialiasing
uniform float time;     // seconds, 0 to LOOP
uniform float seed;
uniform sampler2D name; // signed distance to the letters, in ems
uniform vec4 nameBox;   // width and height in ems, baseline from the bottom, padding
uniform vec4 lens;      // focal, horizon, name left, name size (in picture heights)
uniform vec4 star;      // sun x, sun height over the horizon, sun radius, day (0 night, 1 day)
uniform vec2 deep;      // distance to the name, height of the eye
uniform sampler2D face; // a web page, when a screen stands in the water instead of the name
uniform vec4 panel;     // its middle, turn, width and height; no width, no screen. A turn over 90 hides the stars, 99 draws only the sun

const float LOOP = 10.0, BANG = 3.6, FALL = BANG - .35, RISE = 6.9, TAU = 6.2831853;

float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float hash3(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float noise(vec3 p) {
  vec3 i = floor(p), f = fract(p); f = f * f * f * (f * (f * 6. - 15.) + 10.);
  vec2 e = vec2(0, 1);
  return mix(mix(mix(hash3(i), hash3(i + e.yxx), f.x), mix(hash3(i + e.xyx), hash3(i + e.yyx), f.x), f.y),
             mix(mix(hash3(i + e.xxy), hash3(i + e.yxy), f.x), mix(hash3(i + e.xyy), hash3(i + e.yyy), f.x), f.y), f.z);
}
const mat3 TURN = mat3(0., .8, .6, -.8, .36, -.48, -.6, -.48, .64);
float fbm(vec3 p, int n) { float s = 0., a = .5; for (int i = 0; i < n; i++) { s += a * noise(p); p = TURN * p * 2.03; a *= .5; } return s; }
float ridge(vec3 p, int n) { float s = 0., a = .5; for (int i = 0; i < n; i++) { float v = 1. - abs(noise(p) * 2. - 1.); s += a * v * v; p = TURN * p * 2.1; a *= .5; } return s; }
float ease(float a, float b, float x) { x = clamp((x - a) / (b - a), 0., 1.); return x * x * (3. - 2. * x); }

// The life of the star ---------------------------------------------------------
float since() { return time - BANG; }
float radius() {
  if (time > RISE) return star.z;
  float swell = ease(FALL - 1.45, FALL, time), fall = clamp((time - FALL) / .35, 0., 1.);
  return star.z * (1. + .13 * swell) * (1. - fall * fall * fall);
}
float height() {
  if (time < RISE) return star.y;
  float r = clamp((time - RISE) / (LOOP - RISE), 0., 1.); r = 1. - pow(1. - r, 3.);
  return mix(-star.z * 1.45, star.y, r);
}
float shining() { // light it gives, 1 on a calm day
  if (time > RISE) return ease(RISE, LOOP - .4, time);
  float fall = ease(FALL + .03, BANG, time);
  return (1. + .55 * ease(FALL - 1.45, FALL, time)) * (1. - .85 * fall) * (1. - step(BANG, time));
}
float flash() { float t = since(); return t < 0. || t > 5. ? 0. : exp(-t * 2.6) * ease(-.02, .07, t); }
float embers() { float t = since(); return t < 0. ? 0. : exp(-t * .62) * (1. - ease(2.1, 3.5, t)); }

vec3 fire(float x) { // from dark ember to white
  return vec3(1.25, .95, .72) * vec3(smoothstep(-.05, .52, x), .92 * pow(smoothstep(.12, 1.08, x), 1.55), .8 * pow(smoothstep(.42, 1.3, x), 2.2));
}

vec3 sun(vec2 p, float R, float t) {
  float d = length(p) / R, angle = atan(p.y, p.x);
  float unrest = ease(FALL - 1.45, FALL, time) * step(time, RISE);
  float lick = fbm(vec3(cos(angle) * 3.1, sin(angle) * 3.1, t * .55), 5);
  d /= 1. + (lick - .47) * (.022 + .13 * unrest);
  vec3 c = vec3(0);
  if (d < 1.) {
    vec3 n = vec3(p / R, sqrt(1. - d * d));
    vec3 q = n * 5.6 + vec3(t * .05, 0, t * .12);
    vec3 warp = vec3(fbm(q + 7.1, 4), fbm(q + 2.7, 4), fbm(q + 5.3, 4)) - .47;
    float cells = ridge(q * 1.7 + warp * 2.3, 6), big = fbm(q * .42 + warp * .8 + 3., 5);
    float heat = .36 + .40 * smoothstep(.16, .74, cells) * smoothstep(.18, .70, big) + .40 * smoothstep(.54, .78, big) * smoothstep(.1, .6, cells);
    heat *= 1. - .16 * smoothstep(.0, .75, n.z) ;
    heat += .34 * pow(1. - n.z, 3.) + .35 * unrest;
    c = fire(heat) * (1.15 + heat * 1.3);
  }
  // Prominences and corona
  float out_ = max(d - 1., 0.);
  float flare = pow(fbm(vec3(cos(angle) * 2.3, sin(angle) * 2.3, t * .25 - out_ * .8), 5), 2.2) * 3.2;
  c += smoothstep(.985, 1.004, d) * (vec3(1.9, .62, .10) * exp(-out_ * 26.) * (.75 + flare) + vec3(1.1, .27, .05) * exp(-out_ * 6.5) * (.10 + .42 * flare));
  return c * (1. + unrest * .7);
}

vec3 burst(vec2 p) { // what is left after the bang
  float t = since();
  if (t < 0. || t > 3.6) return vec3(0);
  float life = embers(), R = .03 + .62 * (1. - exp(-t * 1.05)), d = length(p);
  vec3 c = vec3(0);
  if (d < R * 1.3) {
    float b = d / R;
    for (int side = 0; side < 2; side++) {
      float z = sqrt(max(1. - b * b * .6, 0.)) * (side == 0 ? 1. : -1.);
      vec3 n = vec3(p / R, z);
      vec3 q = n * 2.6 + 11.;
      vec3 warp = vec3(fbm(q, 4), fbm(q + 3.1, 4), fbm(q + 8.4, 4)) - .47;
      float torn = 1. + (fbm(n * 1.9 + 31., 4) - .47) * .85, bb = b / torn; if (bb > 1.) continue;
      float threads = pow(ridge(q * 1.15 + warp * 3.4, 6), 4.6) * 15.;
      float gas = smoothstep(.44, .80, fbm(q * .8 + warp * 1.6, 5));
      float shell = min(1. / sqrt(max(1. - bb * bb, .02)), 4.) * smoothstep(1., .86, bb);
      float cool = clamp(t * .34 + .32 * (fbm(q * .7 + 20., 3) - .5), 0., 1.);
      vec3 hot = mix(vec3(2.0, .92, .26), vec3(1.6, .27, .03), smoothstep(0., .5, cool));
      vec3 cold = vec3(.03, .50, .72);
      c += mix(hot, cold, smoothstep(.54, .80, b + .25 * (fbm(q * .9 + 40., 3) - .5)) * smoothstep(.12, .42, cool)) * (threads * .95 + gas * .10) * (.16 + .34 * shell) * smoothstep(1., .90, bb);
    }
    c *= life * 1.25;
  }
  // One flat ring that outruns everything else
  vec2 e = mat2(.94, .34, -.34, .94) * p; e.y *= 3.4;
  float ring = 1.75 * (1. - exp(-t * 1.25)) , w = .008 + .030 * t;
  float r = length(e) - ring;
  c += vec3(1.6, .66, .22) * exp(-abs(r) / w) * exp(-t * 2.7) * 1.9 * (.7 + .6 * noise(vec3(normalize(e + 1e-5) * 9., 2.)));
  // The core
  c += vec3(.75, .9, 1.) * (exp(-d * 260.) * 9. + exp(-d * 34.) * .55) * life * step(.05, t);
  c += vec3(2.6, 1.55, .72) * exp(-d * (6. + t * 6.)) * flash() * 4.;
  return c;
}

vec3 sky(vec3 rd, bool mirrored) {
  float y = max(rd.y / max(rd.z, .05), 0.);
  vec2 p = rd.xy / max(rd.z, .05) - vec2(star.x, height()) / lens.x;
  p *= lens.x;
  float up = y * lens.x, day = star.w, d = length(p);
  float L = shining(), F = flash(), E = embers();
  vec3 night = mix(vec3(.013, .034, .052), vec3(.0028, .0065, .0135), smoothstep(0., .55, up));
  vec3 morning = mix(vec3(.80, .74, .66), vec3(.50, .62, .70), smoothstep(0., .75, up));
  vec3 c = mix(night, morning * (.25 + .75 * max(L, .35 * E)), day);
  float low = height() < 0. ? .75 : 1.;
  // Light in the air: a warm band on the water, wider and redder than the glow around the disc
  c += L * low * (vec3(.74, .165, .022) * exp(-up * 11.) * (.05 + .85 * exp(-abs(p.x) * 2.1)) + vec3(.66, .19, .040) * exp(-d * 4.6) * .52 + vec3(.052, .018, .022) * exp(-up * 3.4) * exp(-abs(p.x) * 1.2));
  c += (F * 1.65 * vec3(1., .31, .040) + E * vec3(.085, .022, .008)) * (exp(-d * 1.7) * .9 + .10) ;
  c += E * vec3(.004, .040, .056) * exp(-d * .9);
  // High thin cloud, still, lit from below
  float veil = 0.;
  if (up > .004) {
    vec2 q = rd.xz / (rd.y + .055);
    float a = fbm(vec3(q.x * .34 + 4., q.y * .95, 1.), 6), b = fbm(vec3(q.x * 1.3 + 9., q.y * 2.9 + a * 2., 4.), 5);
    veil = smoothstep(.46, .86, a * .72 + b * .42) * smoothstep(.0, .10, up) * (1. - .55 * smoothstep(.3, .8, up));
    vec3 lit = L * low * mix(vec3(.60, .17, .048), vec3(.040, .020, .024), smoothstep(.05, .85, d)) + (F * 1.5 + E * .06) * vec3(1., .33, .06) * exp(-d * 1.1) + vec3(.006, .013, .020) + day * vec3(.55);
    c = mix(c, lit, veil * .62);
  }
  // Stars come out when the light goes
  float dark = (1. - clamp(L * 1.5 + F * 3. + E * .25, 0., 1.)) * (1. - day);
  if (dark > 0. && !mirrored && panel.y < 90.) {
    vec2 g = rd.xy / rd.z * 95.; vec2 id = floor(g);
    float s = hash(id), m = hash(id + 7.7);
    vec2 at = vec2(hash(id + 1.3), hash(id + 2.9)) * .7 + .15 - fract(g);
    float mag = pow(m, 7.);
    c += dark * step(.86, s) * (.05 + 2.2 * mag) * exp(-dot(at, at) * (150. - 95. * mag)) * mix(vec3(.72, .85, 1.), vec3(1., .86, .7), hash(id + 5.)) * smoothstep(.0, .16, up) * (1. - veil * .8);
  }
  if (radius() > .004 && (time < BANG || time > RISE)) { vec3 s = sun(p, radius(), time > RISE ? time - LOOP : time); float b = max(s.r, s.g); c = mix(c, s, clamp(b * 1.2, 0., 1.)) + s * .12; }
  c += burst(p);
  return c;
}

// The sea ------------------------------------------------------------------------
// Every wave turns a whole number of times per loop, so the last frame meets the first.
void wave(int i, out vec2 k, out float w, out float ph, out float steep) {
  float f = float(i), a = hash(vec2(f, 3.1)), b = hash(vec2(f, 8.7));
  float len = 5.2 * pow(.845, f) * (.88 + .24 * a);
  float dir = 1.5 + (b - .5) * (1.0 + f * .055);
  float m = TAU / len; k = m * vec2(cos(dir), -sin(dir));
  w = TAU / LOOP * max(1., floor(sqrt(9.81 * m) * LOOP / TAU * .62 + .5)); ph = a * 91.; steep = .0165 * (1. - .45 * smoothstep(8., 26., f));
}
float swell(vec2 x) { float h = 0.; vec2 k; float w, ph, s; for (int i = 0; i < 9; i++) { wave(i, k, w, ph, s); h += s / length(k) * sin(dot(k, x) + w * time + ph); } return h; }
vec3 slope(vec2 x, float foot) {
  vec2 g = vec2(0); float lost = 0.; vec2 k; float w, ph, s;
  for (int i = 0; i < 30; i++) { wave(i, k, w, ph, s); float m = length(k), keep = exp(-m * m * foot * foot * .5); g += s * k / m * cos(dot(k, x) + w * time + ph) * keep; lost += s * s * (1. - keep * keep) * .5; }
  return vec3(g, sqrt(lost));
}

// The name -----------------------------------------------------------------------
float letters(vec2 q) { // q in ems from the left of the baseline
  vec2 uv = (q + vec2(nameBox.w, nameBox.z)) / nameBox.xy;
  vec2 far = max(max(-uv, uv - 1.), 0.) * nameBox.xy;
  return texture(name, clamp(uv, .002, .998)).r + length(far);
}
vec2 spot; bool lit;
bool screen(vec3 ro, vec3 rd, out float hit, out vec3 n) {
  float c = cos(panel.y), s = sin(panel.y), thick = .16; mat3 turn = mat3(c, 0, s, 0, 1, 0, -s, 0, c);
  vec3 o = turn * (ro - vec3(panel.x, panel.w * .5 - .16, deep.x)), d = turn * rd, half_ = vec3(panel.zw * .5, thick);
  vec3 m = 1. / d, k = abs(m) * half_, a = -m * o - k, b = -m * o + k;
  float near = max(max(a.x, a.y), a.z), far = min(min(b.x, b.y), b.z);
  if (near > far || near < 0.) return false;
  hit = near; vec3 q = o + d * near; n = -sign(d) * step(a.yzx, a.xyz) * step(a.zxy, a.xyz);
  lit = n.z < -.5; spot = q.xy / panel.zw + .5; n = n * turn; return true;
}
bool monolith(vec3 ro, vec3 rd, out float hit, out vec3 n, out float edge) {
  if (panel.z > 0.) { edge = 1.; return screen(ro, rd, hit, n); }
  float D = deep.x, em = lens.w * D / lens.x, thick = .085 * em;
  vec2 org = vec2(lens.z * D / lens.x, -.045 * em);
  edge = 1.;
  if (rd.z <= 0.) return false;
  float t = max((D - ro.z) / rd.z, 0.), end = (D + thick - ro.z) / rd.z;
  if (end < 0.) return false;
  for (int i = 0; i < 90 && t < end; i++) {
    vec3 p = ro + rd * t; vec2 q = (p.xy - org) / em; float d = letters(q);
    if (d < .0012) {
      hit = t; vec2 e = vec2(.004, 0);
      vec2 g = normalize(vec2(letters(q + e) - letters(q - e), letters(q + e.yx) - letters(q - e.yx)) + 1e-6);
      if (p.z < D + .003) { edge = -d; float bevel = smoothstep(.010, .0, -d); n = normalize(vec3(g * bevel * .9, -1.)); } else n = vec3(g, 0.);
      return true;
    }
    t += max(d * em / max(length(rd.xy), .02) * .9, .004);
  }
  return false;
}
vec3 glow(vec2 uv) { // undoes the film curve, so the page keeps its own colours
  vec2 rim = min(uv, 1. - uv) * panel.zw; if (min(rim.x, rim.y) < .035) return vec3(.012);
  vec3 y = pow(texture(face, uv).rgb, vec3(2.2)) * .87, a = 2.43 * y - 2.51, b = .59 * y - .03, c = .14 * y;
  return (-b - sqrt(max(b * b - 4. * a * c, 0.))) / (2. * a) / .83;
}
vec3 stone(vec3 p, vec3 n, vec3 rd) {
  if (panel.z > 0. && lit) return glow(spot);
  vec3 to = normalize(vec3(vec2(star.x, height()) / lens.x, 1.));
  float L = shining(), F = flash(), E = embers();
  vec3 lamp = L * vec3(1.9, .50, .055) * smoothstep(-star.z, star.y, height()) + F * vec3(5., 2.9, 1.5) + E * vec3(.34, .22, .16);
  vec3 fill = mix(vec3(.98, .95, .91), vec3(.055, .060, .068), star.w) / (1. + F * F * 60.);
  if (panel.z > 0.) fill *= .06;
  float face = -n.z;
  vec3 c = fill * (.03 + .97 * face) * (.72 + .28 * clamp(p.y / 1.3, 0., 1.));
  c += lamp * (pow(max(dot(n, to), 0.), .8) * 1.25 + pow(1. - abs(dot(n, -rd)), 4.) * .5);
  c += lamp * .035 * face;
  return c;
}

void main() {
  vec2 uv = (gl_FragCoord.xy + jitter - .5 * size) / size.y;
  if (panel.y > 98.) { color = vec4(sun(uv, .33, 0.), 1); return; } // the disc alone
  vec3 ro = vec3(0, deep.y, 0), rd = normalize(vec3(uv.x, uv.y - lens.y, lens.x));
  vec3 c, n; float hit, edge, sea = 1e9;
  if (rd.y < .012) {
    float t = max((ro.y - .16) / max(-rd.y, 1e-4), .2), far = min((ro.y + .16) / max(-rd.y, 1e-4), 900.);
    if (rd.y >= 0.) far = 0.;
    float last = t, h = 0.;
    for (int i = 0; i < 64 && t < far; i++) {
      vec3 p = ro + rd * t; h = p.y - swell(p.xz) * exp(-t * .012);
      if (h < .0006 * t) { sea = t; break; }
      last = t; t += max(h * 1.6, .003 * t);
    }
    if (sea > 1e8 && rd.y < 0.) sea = ro.y / -rd.y;
  }
  bool name_ = monolith(ro, rd, hit, n, edge) && hit < sea;
  if (name_) c = stone(ro + rd * hit, n, rd);
  else if (sea < 1e8) {
    vec3 p = ro + rd * sea;
    float foot = sea * sea / (ro.y * lens.x * size.y) * .30;
    vec3 s = slope(p.xz, foot);
    // What the pixel is too coarse to show comes back as blur, one random facet per sample
    vec2 u = vec2(hash(gl_FragCoord.xy * .37 + seed), hash(gl_FragCoord.yx * .61 + seed * 1.7 + 4.));
    vec2 rough = sqrt(-2. * log(max(u.x, 1e-4))) * vec2(cos(TAU * u.y), sin(TAU * u.y)) * min(s.z, .07);
    n = normalize(vec3(-s.x - rough.x * .6, 1., -s.y - rough.y));
    vec3 r = reflect(rd, n); r.y = abs(r.y) + .0015; r = normalize(r);
    float f = .02 + .98 * pow(1. - max(dot(-rd, n), 0.), 5.);
    vec3 m; float at, ed; vec3 back;
    if (monolith(p + vec3(0, .002, 0), r, at, m, ed)) back = stone(p + r * at, m, r) * .82; else back = sky(r, true);
    vec3 body = mix(vec3(.0022, .0095, .0145), vec3(.10, .20, .23), star.w) * (1. + shining() * .8 + flash() * 9.);
    c = mix(body, min(back, vec3(7.)), clamp(f, 0., .96));
    c = mix(c, sky(normalize(vec3(rd.x, .002, rd.z)), true), (1. - exp(-max(sea - 40., 0.) * .0045)) * .85);
  } else c = sky(rd, false);
  color = vec4(min(c, vec3(24.)), 1);
}
