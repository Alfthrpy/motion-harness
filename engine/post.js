// Lens and final colour in one pass: focus, colour, vignette, grain. Each part can be turned off.
import * as THREE from 'three';

const SHADER = /* glsl */ `
varying vec2 v; uniform sampler2D tW, tD; uniform vec2 px; uniform float zNear, zFar, focus, focusStrength, vignette, grain, seed, saturation; uniform vec3 lift, gain; uniform float fiber, print, lpi, heightPx; uniform vec3 inkA, inkB, inkC, inkD, paper, balance; uniform float contrast;
float depthAt(vec2 u){ float d = texture2D(tD, u).x; return zNear * zFar / (zFar - d * (zFar - zNear)); }
float coc(float z){ return clamp(abs(z - focus) / z * focusStrength * 9.0 - 0.9, 0.0, 9.0); }
uniform bool exact;
float hash(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031 + seed); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float valueNoise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1,0), vec2(127.1, 311.7)), dot(i + vec2(0,1), vec2(127.1, 311.7)), dot(i + 1.0, vec2(127.1, 311.7)))) * 43758.5453); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }
// halftone dots of one plate: dot area follows the amount of ink
float plate(vec2 p, float a, float n){ vec2 q = mat2(cos(a), -sin(a), sin(a), cos(a)) * p * lpi; vec2 k = fract(q) - .5; float r = sqrt(clamp(n, 0.0, 1.0)) * .74, t = fwidth(q.x) * .8; return smoothstep(r + t, r - t, length(k)) * step(.02, n); }
void main(){
  float z = depthAt(v), c = coc(z); vec3 w = texture2D(tW, v).rgb;
  if (focusStrength > 0.0) { vec3 s = w; float b = 1.0;
    for (int i = 1; i < 30; i++) { float r = sqrt(float(i) / 30.0), a = float(i) * 2.39996; vec2 o = vec2(cos(a), sin(a)) * r * 9.0 * px; float zi = depthAt(v + o), ci = coc(zi);
      float weight = smoothstep(r * 9.0 - 1.5, r * 9.0 + 1.5, zi < z - 0.15 ? ci : min(ci, c)); s += texture2D(tW, v + o).rgb * weight; b += weight; }
    w = s / b; }
  w *= balance; w = w * gain + lift; float l = dot(w, vec3(.2126, .7152, .0722)); w = mix(vec3(l), w, saturation);
  vec2 q = v - .5; w *= 1.0 - vignette * smoothstep(.18, .62, dot(q, q) * 1.6);
  w = clamp(w, 0.0, 1.0); w = exact ? mix(w * 12.92, 1.055 * pow(w, vec3(1.0 / 2.4)) - .055, step(.0031308, w)) : pow(w, vec3(1.0 / 2.2)); // exact keeps near-black as dark as asked
  if (contrast != 1.0) w = clamp((w - .5) * contrast + .5, 0.0, 1.0);
  if (fiber > 0.0) { vec2 p = gl_FragCoord.xy / heightPx; float f = valueNoise(p * vec2(900., 260.)) * .5 + valueNoise(p * vec2(240., 800.)) * .5; w *= 1.0 + (f - .5) * fiber; w = mix(w, paper, fiber * .35); } // the paper grain stays fixed on screen
  if (print > 0.0) { vec2 p = gl_FragCoord.xy / heightPx; float k = smoothstep(.62, .96, 1.0 - max(w.r, max(w.g, w.b))); vec3 e = pow(w, vec3(.82, .74, .52)); vec3 n = clamp((1.0 - e - k * .5) * 1.1 - .05, 0.0, 1.0); float g = min(n.r, min(n.g, n.b)) * .55; n -= g; k = max(k, g * .8);
    vec3 o = paper; float u = print; o *= mix(vec3(1), inkA, mix(n.r, plate(p, .26, n.r), u)); o *= mix(vec3(1), inkB, mix(n.g, plate(p + .0012, 1.31, n.g), u)); o *= mix(vec3(1), inkC, mix(n.b, plate(p, .0, n.b), u)); o *= mix(vec3(1), inkD, mix(k, plate(p, .78, k), u * .8));
    w = o; }
  w += (hash(gl_FragCoord.xy) - .5) * grain;
  gl_FragColor = vec4(w, 1.0);
}`;

const rgb = (x) => new THREE.Vector3(...[1, 3, 5].map((i) => parseInt(x.slice(i, i + 2), 16) / 255));

/** Whitens a warm light colour by amount (0 to 1); blue light stays blue. Same rule as the set shader in scene.js. */
export function whiten(c, amount) {
  const l = c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722; return !amount || c[0] <= c[2] ? c : c.map((x) => x + (l - x) * amount);
}
/** The owner's colour correction as one gain per channel, at equal brightness. style.grade: {paint, neutral, warmth, brightness, contrast, saturation}. */
export function balanceOf({ warmth = 0, brightness = 0 } = {}) {
  const w = [1 + 0.22 * warmth, 1, 1 - 0.38 * warmth], l = w[0] * 0.2126 + w[1] * 0.7152 + w[2] * 0.0722;
  return w.map((x) => (x * 2 ** brightness) / l);
}

export class PostProcess {
  constructor(w, h, style, mood, disabled = []) {
    const a = style.finish, on = (n, v, fallback = 0) => (disabled.includes(n) ? fallback : v);
    this.target = new THREE.WebGLRenderTarget(w, h, { samples: 4, type: THREE.HalfFloatType });
    this.target.depthTexture = new THREE.DepthTexture(w, h);
    this.u = { tW: { value: this.target.texture }, tD: { value: this.target.depthTexture }, px: { value: new THREE.Vector2((h / 1920) * 1.4 / w, (h / 1920) * 1.4 / h) },
      zNear: { value: 0.1 }, zFar: { value: 60 }, focus: { value: 4 }, fiber: { value: on('fiber', a.fiber ?? 0) }, print: { value: on('print', a.print ?? 0) }, lpi: { value: a.raster ?? 190 }, heightPx: { value: h }, ...Object.fromEntries(['#14a098', '#f0503c', '#ffc933', '#2a2350'].map((x, i) => ['ink' + 'ABCD'[i], { value: rgb(a.ink?.[i] ?? x) }])), paper: { value: rgb(style.color.paper) }, focusStrength: { value: on('focus', a.focus) }, vignette: { value: on('vignette', a.vignette) }, grain: { value: on('grain', a.grain) }, seed: { value: 0 }, exact: { value: false },
      saturation: { value: on('color', mood.saturation, 1) }, balance: { value: new THREE.Vector3(1, 1, 1) }, contrast: { value: 1 }, lift: { value: new THREE.Vector3(...on('color', mood.lift, [0, 0, 0])) }, gain: { value: new THREE.Vector3(...on('color', mood.gain, [1, 1, 1])) } };
    this.scene = new THREE.Scene();
    this.scene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: this.u, depthTest: false, depthWrite: false, toneMapped: false,
      vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: SHADER })));
    this.camera = new THREE.Camera();
  }
  /** Settings that can change without rebuilding the scene. */
  /** plain: on a stage without a room the colours are exactly the ones that were asked for. */
  restyle(style, mood, disabled = [], plain = false) {
    if (plain) disabled = [...disabled, 'color'];
    const a = style.finish, e = style.grade ?? {}, on = (n, v, fallback = 0) => (disabled.includes(n) ? fallback : v), u = this.u;
    Object.entries({ fiber: on('fiber', a.fiber ?? 0), print: on('print', a.print ?? 0), lpi: a.raster ?? 190, focusStrength: on('focus', a.focus), vignette: on('vignette', a.vignette), grain: on('grain', a.grain), saturation: on('color', mood.saturation * (e.saturation ?? 1), 1), contrast: on('color', e.contrast ?? 1, 1) }).forEach(([k, v]) => (u[k].value = v));
    u.gain.value.set(...on('color', whiten(mood.gain, e.neutral), [1, 1, 1])); if (plain) { u.lift.value.set(0, 0, 0); u.exact.value = true; }
    u.paper.value = rgb(style.color.paper); u.balance.value.set(...on('color', balanceOf(e), [1, 1, 1]));
  }
  draw(r, scene, camera, focus, seed) {
    this.u.focus.value = focus; this.u.seed.value = seed; this.u.zNear.value = camera.near; this.u.zFar.value = camera.far;
    r.setRenderTarget(this.target); r.render(scene, camera); r.setRenderTarget(null); r.render(this.scene, this.camera);
  }
}
