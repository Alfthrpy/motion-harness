// Lensa dan warna akhir dalam satu langkah: fokus, warna, vinyet, grain. Setiap bagian bisa dimatikan.
import * as THREE from 'three';

const KODE = /* glsl */ `
varying vec2 v; uniform sampler2D tW, tD; uniform vec2 px; uniform float dekat, jauh, fokus, kuatFokus, vinyet, grain, biji, jenuh; uniform vec3 angkat, gain;
float jarak(vec2 u){ float d = texture2D(tD, u).x; return dekat * jauh / (jauh - d * (jauh - dekat)); }
float coc(float z){ return clamp(abs(z - fokus) / z * kuatFokus * 9.0 - 0.9, 0.0, 9.0); }
float acak(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031 + biji); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main(){
  float z = jarak(v), c = coc(z); vec3 w = texture2D(tW, v).rgb;
  if (kuatFokus > 0.0) { vec3 s = w; float b = 1.0;
    for (int i = 1; i < 30; i++) { float r = sqrt(float(i) / 30.0), a = float(i) * 2.39996; vec2 o = vec2(cos(a), sin(a)) * r * 9.0 * px; float zi = jarak(v + o), ci = coc(zi);
      float ikut = smoothstep(r * 9.0 - 1.5, r * 9.0 + 1.5, zi < z - 0.15 ? ci : min(ci, c)); s += texture2D(tW, v + o).rgb * ikut; b += ikut; }
    w = s / b; }
  w = w * gain + angkat; float l = dot(w, vec3(.2126, .7152, .0722)); w = mix(vec3(l), w, jenuh);
  vec2 q = v - .5; w *= 1.0 - vinyet * smoothstep(.18, .62, dot(q, q) * 1.6);
  w = pow(clamp(w, 0.0, 1.0), vec3(1.0 / 2.2)); w += (acak(gl_FragCoord.xy) - .5) * grain;
  gl_FragColor = vec4(w, 1.0);
}`;

export class Akhir {
  constructor(w, h, gaya, suasana, mati = []) {
    const a = gaya.akhir, on = (n, v, tanpa = 0) => (mati.includes(n) ? tanpa : v);
    this.sasaran = new THREE.WebGLRenderTarget(w, h, { samples: 4, type: THREE.HalfFloatType });
    this.sasaran.depthTexture = new THREE.DepthTexture(w, h);
    this.u = { tW: { value: this.sasaran.texture }, tD: { value: this.sasaran.depthTexture }, px: { value: new THREE.Vector2((h / 1920) * 1.4 / w, (h / 1920) * 1.4 / h) },
      dekat: { value: 0.1 }, jauh: { value: 60 }, fokus: { value: 4 }, kuatFokus: { value: on('fokus', a.fokus) }, vinyet: { value: on('vinyet', a.vinyet) }, grain: { value: on('grain', a.grain) }, biji: { value: 0 },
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
