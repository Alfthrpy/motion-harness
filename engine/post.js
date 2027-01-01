// Lensa dan warna akhir dalam satu langkah: fokus, warna, vinyet, grain. Setiap bagian bisa dimatikan.
import * as THREE from 'three';

const KODE = /* glsl */ `
varying vec2 v; uniform sampler2D tW, tD; uniform vec2 px; uniform float dekat, jauh, fokus, kuatFokus, vinyet, grain, biji, jenuh; uniform vec3 angkat, gain; uniform float serat, cetak, lpi, tinggiPx; uniform vec3 tintaA, tintaB, tintaC, tintaD, kertas;
float jarak(vec2 u){ float d = texture2D(tD, u).x; return dekat * jauh / (jauh - d * (jauh - dekat)); }
float coc(float z){ return clamp(abs(z - fokus) / z * kuatFokus * 9.0 - 0.9, 0.0, 9.0); }
float acak(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031 + biji); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float halus(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1,0), vec2(127.1, 311.7)), dot(i + vec2(0,1), vec2(127.1, 311.7)), dot(i + 1.0, vec2(127.1, 311.7)))) * 43758.5453); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }
// titik raster satu pelat: luas titik mengikuti banyaknya tinta
float pelat(vec2 p, float a, float n){ vec2 q = mat2(cos(a), -sin(a), sin(a), cos(a)) * p * lpi; vec2 k = fract(q) - .5; float r = sqrt(clamp(n, 0.0, 1.0)) * .74, t = fwidth(q.x) * .8; return smoothstep(r + t, r - t, length(k)) * step(.02, n); }
void main(){
  float z = jarak(v), c = coc(z); vec3 w = texture2D(tW, v).rgb;
  if (kuatFokus > 0.0) { vec3 s = w; float b = 1.0;
    for (int i = 1; i < 30; i++) { float r = sqrt(float(i) / 30.0), a = float(i) * 2.39996; vec2 o = vec2(cos(a), sin(a)) * r * 9.0 * px; float zi = jarak(v + o), ci = coc(zi);
      float ikut = smoothstep(r * 9.0 - 1.5, r * 9.0 + 1.5, zi < z - 0.15 ? ci : min(ci, c)); s += texture2D(tW, v + o).rgb * ikut; b += ikut; }
    w = s / b; }
  w = w * gain + angkat; float l = dot(w, vec3(.2126, .7152, .0722)); w = mix(vec3(l), w, jenuh);
  vec2 q = v - .5; w *= 1.0 - vinyet * smoothstep(.18, .62, dot(q, q) * 1.6);
  w = pow(clamp(w, 0.0, 1.0), vec3(1.0 / 2.2)); 
  if (serat > 0.0) { vec2 p = gl_FragCoord.xy / tinggiPx; float f = halus(p * vec2(900., 260.)) * .5 + halus(p * vec2(240., 800.)) * .5; w *= 1.0 + (f - .5) * serat; w = mix(w, kertas, serat * .35); } // serat kertas menetap di layar
  if (cetak > 0.0) { vec2 p = gl_FragCoord.xy / tinggiPx; float k = smoothstep(.62, .96, 1.0 - max(w.r, max(w.g, w.b))); vec3 e = pow(w, vec3(.82, .74, .52)); vec3 n = clamp((1.0 - e - k * .5) * 1.1 - .05, 0.0, 1.0); float g = min(n.r, min(n.g, n.b)) * .55; n -= g; k = max(k, g * .8);
    vec3 o = kertas; float u = cetak; o *= mix(vec3(1), tintaA, mix(n.r, pelat(p, .26, n.r), u)); o *= mix(vec3(1), tintaB, mix(n.g, pelat(p + .0012, 1.31, n.g), u)); o *= mix(vec3(1), tintaC, mix(n.b, pelat(p, .0, n.b), u)); o *= mix(vec3(1), tintaD, mix(k, pelat(p, .78, k), u * .8));
    w = o; }
  w += (acak(gl_FragCoord.xy) - .5) * grain;
  gl_FragColor = vec4(w, 1.0);
}`;

const rgb = (x) => new THREE.Vector3(...[1, 3, 5].map((i) => parseInt(x.slice(i, i + 2), 16) / 255));

export class Akhir {
  constructor(w, h, gaya, suasana, mati = []) {
    const a = gaya.akhir, on = (n, v, tanpa = 0) => (mati.includes(n) ? tanpa : v);
    this.sasaran = new THREE.WebGLRenderTarget(w, h, { samples: 4, type: THREE.HalfFloatType });
    this.sasaran.depthTexture = new THREE.DepthTexture(w, h);
    this.u = { tW: { value: this.sasaran.texture }, tD: { value: this.sasaran.depthTexture }, px: { value: new THREE.Vector2((h / 1920) * 1.4 / w, (h / 1920) * 1.4 / h) },
      dekat: { value: 0.1 }, jauh: { value: 60 }, fokus: { value: 4 }, serat: { value: on('serat', a.serat ?? 0) }, cetak: { value: on('cetak', a.cetak ?? 0) }, lpi: { value: a.raster ?? 190 }, tinggiPx: { value: h }, ...Object.fromEntries(['#14a098', '#f0503c', '#ffc933', '#2a2350'].map((x, i) => ['tinta' + 'ABCD'[i], { value: rgb(a.tinta?.[i] ?? x) }])), kertas: { value: rgb(gaya.warna.kertas) }, kuatFokus: { value: on('fokus', a.fokus) }, vinyet: { value: on('vinyet', a.vinyet) }, grain: { value: on('grain', a.grain) }, biji: { value: 0 },
      jenuh: { value: on('warna', suasana.jenuh, 1) }, angkat: { value: new THREE.Vector3(...on('warna', suasana.angkat, [0, 0, 0])) }, gain: { value: new THREE.Vector3(...on('warna', suasana.gain, [1, 1, 1])) } };
    this.adegan = new THREE.Scene();
    this.adegan.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: this.u, depthTest: false, depthWrite: false, toneMapped: false,
      vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: KODE })));
    this.kamera = new THREE.Camera();
  }
  gambar(r, adegan, kamera, fokus, biji) {
    this.u.fokus.value = fokus; this.u.biji.value = biji; this.u.dekat.value = kamera.near; this.u.jauh.value = kamera.far;
    r.setRenderTarget(this.sasaran); r.render(adegan, kamera); r.setRenderTarget(null); r.render(this.adegan, this.kamera);
  }
}
