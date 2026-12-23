// Henry Street Dash — Photoreal 3D Engine
// Three.js r170 + Poly Haven CC0 HDRI/PBR + photoreal facade textures + custom Blender Dublin cast
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';

const Audio = window.HSD.Audio;
const params = new URLSearchParams(location.search);
const LOW = params.has('low') || window.matchMedia('(pointer: coarse)').matches;
const DEBUG_PUNCH = params.get('debug') === 'punch';

// ---------------------------------------------------------------------------
// DOM
// ---------------------------------------------------------------------------
const container = document.getElementById('viewport3d');
const fxCanvas = document.getElementById('fxCanvas');
const fxCtx = fxCanvas.getContext('2d');
const scoreEl = document.getElementById('scoreVal');
const bestEl = document.getElementById('bestVal');
const comboEl = document.getElementById('comboVal');
const heartsEl = document.getElementById('heartsVal');
const waveEl = document.getElementById('waveVal');
const rushWrap = document.getElementById('rushWrap');
const rushFill = document.getElementById('rushFill');
const encBanner = document.getElementById('encounterBanner');
const encName = document.getElementById('encName');
const encAction = document.getElementById('encAction');
const encDesc = document.getElementById('encDesc');
const overlay = document.getElementById('overlay');
const overlayTitle = document.getElementById('overlayTitle');
const overlaySub = document.getElementById('overlaySub');
const goStats = document.getElementById('goStats');
const startBtn = document.getElementById('startBtn');
const muteBtn = document.getElementById('muteBtn');
const pauseBtn = document.getElementById('pauseBtn');
const punchBtn = document.getElementById('punchBtn');
const pintRack = document.getElementById('pintRack');

// ---------------------------------------------------------------------------
// Renderer, camera, post-processing
// ---------------------------------------------------------------------------
const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x2a2f38, 0.0068);
scene.background = new THREE.Color(0x2a2f38);

const camera = new THREE.PerspectiveCamera(53, 16 / 9, 0.1, 400);
camera.position.set(0, 2.35, 5.0);

const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, LOW ? 1 : 1.5));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.02;
container.appendChild(renderer.domElement);

const composerTarget = new THREE.WebGLRenderTarget(1280, 720, {
  type: THREE.HalfFloatType,
  samples: LOW ? 0 : 2
});
const composer = new EffectComposer(renderer, composerTarget);
composer.addPass(new RenderPass(scene, camera));
const bloomPass = new UnrealBloomPass(new THREE.Vector2(1280, 720), 0.24, 0.38, 0.96);
composer.addPass(bloomPass);
composer.addPass(new OutputPass());

// Cinematic grade: balanced filmic split-tone, subtle contrast, soft vignette, fine grain
const GradeShader = {
  uniforms: {
    tDiffuse: { value: null },
    time: { value: 0 },
    rush: { value: 0 },
    damage: { value: 0 }
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float time;
    uniform float rush;
    uniform float damage;
    varying vec2 vUv;
    float rand(vec2 co) { return fract(sin(dot(co, vec2(12.9898, 78.233))) * 43758.5453); }
    void main() {
      vec2 c = vUv - 0.5;
      float ca = 0.0008 + rush * 0.005 + damage * 0.009;
      vec3 col;
      col.r = texture2D(tDiffuse, vUv + c * ca).r;
      col.g = texture2D(tDiffuse, vUv).g;
      col.b = texture2D(tDiffuse, vUv - c * ca).b;
      float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
      col *= mix(vec3(0.94, 0.99, 1.08), vec3(1.07, 1.01, 0.92), smoothstep(0.15, 0.78, l));
      col = (col - 0.5) * 1.06 + 0.5;
      col = mix(vec3(l), col, 1.08);
      float v = smoothstep(0.98, 0.34, length(c * vec2(1.0, 0.85)));
      col *= mix(0.74, 1.0, v);
      col = mix(col, vec3(1.0, 0.15, 0.1), damage * 0.35 * (1.0 - v));
      col += (rand(vUv * vec2(1920.0, 1080.0) + fract(time)) - 0.5) * 0.016;
      gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
    }
  `
};
const gradePass = new ShaderPass(GradeShader);
composer.addPass(gradePass);

const roadUniforms = {
  uTime: { value: 0 },
  uScrollZ: { value: 0 }
};

function resize() {
  const rect = container.getBoundingClientRect();
  const w = Math.max(320, Math.floor(rect.width));
  const h = Math.max(180, Math.floor(rect.height));
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h, false);
  composer.setSize(w, h);
  bloomPass.setSize(w, h);
  fxCanvas.width = w;
  fxCanvas.height = h;
}
window.addEventListener('resize', resize);
resize();

// ---------------------------------------------------------------------------
// 3-Point Photoreal Dusk Lighting Rig (Cool Sky Key + Warm Rim + Cozy Lamps)
// ---------------------------------------------------------------------------
const hemi = new THREE.HemisphereLight(0x90b2ee, 0x3b2a20, 0.68);
scene.add(hemi);

const skyLight = new THREE.DirectionalLight(0xd2e4ff, 1.12);
skyLight.position.set(6, 18, 6);
skyLight.castShadow = true;
skyLight.shadow.mapSize.set(LOW ? 1024 : 2048, LOW ? 1024 : 2048);
skyLight.shadow.camera.near = 1;
skyLight.shadow.camera.far = 55;
skyLight.shadow.camera.left = -10;
skyLight.shadow.camera.right = 10;
skyLight.shadow.camera.top = 14;
skyLight.shadow.camera.bottom = -16;
skyLight.shadow.bias = -0.0003;
skyLight.shadow.normalBias = 0.015;
scene.add(skyLight);
scene.add(skyLight.target);

const rimLight = new THREE.DirectionalLight(0xffb878, 0.88);
rimLight.position.set(-7, 6.5, -14);
scene.add(rimLight);
scene.add(rimLight.target);

const lampLights = [];
const spillLights = [];
for (let i = 0; i < (LOW ? 3 : 6); i++) {
  const l = new THREE.PointLight(0xffaa56, 14, 18, 2);
  scene.add(l);
  lampLights.push(l);
}
for (let i = 0; i < (LOW ? 0 : 6); i++) {
  const l = new THREE.PointLight(0xffd296, 6.5, 13, 2);
  scene.add(l);
  spillLights.push(l);
}

// ---------------------------------------------------------------------------
// Loaders
// ---------------------------------------------------------------------------
const manager = new THREE.LoadingManager();
const texLoader = new THREE.TextureLoader(manager);
const gltfLoader = new GLTFLoader(manager);
const rgbeLoader = new RGBELoader(manager);

function loadTex(path, srgb = true) {
  return new Promise((resolve) => {
    texLoader.load(path, (t) => {
      if (srgb) t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = renderer.capabilities.getMaxAnisotropy();
      resolve(t);
    }, undefined, () => resolve(null));
  });
}
function loadGLTF(path) {
  return new Promise((resolve) => gltfLoader.load(path, resolve, undefined, () => resolve(null)));
}
function loadHDR(path) {
  return new Promise((resolve) => rgbeLoader.load(path, resolve, undefined, () => resolve(null)));
}

function makeEmissiveMask(img) {
  const w = 1024;
  const h = Math.round((w * img.height) / img.width);
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d');
  g.drawImage(img, 0, 0, w, h);
  const d = g.getImageData(0, 0, w, h);
  const p = d.data;
  const ss = (a, b, x) => {
    const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
    return t * t * (3 - 2 * t);
  };
  for (let i = 0; i < p.length; i += 4) {
    const r = p[i] / 255;
    const gg = p[i + 1] / 255;
    const b = p[i + 2] / 255;
    const l = 0.2126 * r + 0.7152 * gg + 0.0722 * b;
    const k = Math.min(1, ss(0.78, 0.97, l) + ss(0.1, 0.28, r - b) * ss(0.5, 0.75, l));
    const kk = 0.16 + k * 1.5;
    p[i] *= kk;
    p[i + 1] *= kk;
    p[i + 2] *= kk;
  }
  g.putImageData(d, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function mirroredTex(tex) {
  const t = tex.clone();
  t.repeat.x = -1;
  t.offset.x = 1;
  t.needsUpdate = true;
  return t;
}

// ---------------------------------------------------------------------------
// World constants (5-Lane Tetris-style Henry Street!)
// ---------------------------------------------------------------------------
const LANE_W = 1.65;
const MIN_LANE = -2;
const MAX_LANE = 2;
const ALL_LANES = [-2, -1, 0, 1, 2];
const STREET_HALF = 7.0;
const SEG_LEN = 22;
const SEG_COUNT = 14;
const SPAWN_Z = -54;

const FACADES = {
  arnotts: {
    file: 'assets/facades/facade_arnotts.jpg', light: 0xffc98a,
    signs: [{ u: 0.5, y: 0.3, w: 10, h: 0.72, bg: '#11352a', fg: '#f3d27a' }]
  },
  penneys: {
    file: 'assets/facades/facade_penneys.jpg', light: 0xdbe9ff,
    signs: [{ u: 0.5, y: 0.266, w: 11, h: 0.8, bg: '#16399a', fg: '#ffffff' }]
  },
  georgian: {
    file: 'assets/facades/facade_georgian.jpg', light: 0xffd29a,
    signs: [
      { u: 0.25, y: 0.275, w: 8.2, h: 0.6, bg: '#7a1418', fg: '#fbe7b0' },
      { u: 0.745, y: 0.275, w: 8.2, h: 0.6, bg: '#1b2127', fg: '#e9c46a' }
    ]
  },
  stone: {
    file: 'assets/facades/facade_stone.jpg', light: 0xffdcae,
    signs: [{ u: 0.69, y: 0.25, w: 10, h: 0.66, bg: '#0f1113', fg: '#e8c66a' }]
  }
};
const LEFT_SEQ = [
  { f: 'arnotts', signs: ['ARNOTTS'], flip: false },
  { f: 'georgian', signs: ['DELI & ROLLS', 'PHONE REPAIRS'], flip: false },
  { f: 'stone', signs: ['ILAC CENTRE'], flip: false },
  { f: 'georgian', signs: ['THE CHIPPER', 'BOOKMAKERS'], flip: true }
];
const RIGHT_SEQ = [
  { f: 'penneys', signs: ['PENNEYS'], flip: false },
  { f: 'stone', signs: ['JERVIS'], flip: true },
  { f: 'georgian', signs: ['BUTLERS', 'EASONS'], flip: true },
  { f: 'arnotts', signs: ['DUNNES STORES'], flip: true }
];

const assets = { facades: {}, facades3d: {}, cast: {}, humans: {} };
let luasMesh = null;
let crossStreetGroup = null;
let introTime = 0;
let introBell1 = false;
let introBell2 = false;
const streetSegments = [];
let roadTextures = [];

// ---------------------------------------------------------------------------
// Signs
// ---------------------------------------------------------------------------
function makeSign(text, bg, fg, w, h) {
  const c = document.createElement('canvas');
  c.width = 1024;
  c.height = Math.max(48, Math.round((1024 * h) / w));
  const g = c.getContext('2d');
  g.fillStyle = bg;
  g.fillRect(0, 0, c.width, c.height);
  g.fillStyle = fg;
  g.font = `700 ${Math.round(c.height * 0.62)}px "Uncial Antiqua", "Georgia", serif`;
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.shadowColor = fg;
  g.shadowBlur = 14;
  g.fillText(text, c.width / 2, c.height / 2 + 4);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;

  const ce = document.createElement('canvas');
  ce.width = c.width;
  ce.height = c.height;
  const ge = ce.getContext('2d');
  ge.fillStyle = '#000';
  ge.fillRect(0, 0, ce.width, ce.height);
  ge.fillStyle = fg;
  ge.font = g.font;
  ge.textAlign = 'center';
  ge.textBaseline = 'middle';
  ge.fillText(text, ce.width / 2, ce.height / 2 + 4);
  const etex = new THREE.CanvasTexture(ce);
  etex.colorSpace = THREE.SRGBColorSpace;

  const mat = new THREE.MeshStandardMaterial({
    map: tex,
    emissiveMap: etex,
    emissive: 0xffffff,
    emissiveIntensity: 0.68,
    roughness: 0.36,
    metalness: 0.14
  });
  const signGrp = new THREE.Group();
  const face = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.08), mat);
  signGrp.add(face);
  const frame = new THREE.Mesh(
    new THREE.BoxGeometry(w + 0.14, h + 0.14, 0.06),
    new THREE.MeshStandardMaterial({ color: 0x16181c, roughness: 0.45, metalness: 0.6 })
  );
  frame.position.z = -0.025;
  signGrp.add(frame);
  return signGrp;
}

function applyWetPuddleShader(mat) {
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uTime = roadUniforms.uTime;
    shader.uniforms.uScrollZ = roadUniforms.uScrollZ;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWorldPos;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        /* glsl */ `
        #include <common>
        uniform float uTime;
        uniform float uScrollZ;
        varying vec3 vWorldPos;
        float h21(vec2 p) {
          p = fract(p * vec2(123.34, 456.21));
          p += dot(p, p + 45.32);
          return fract(p.x * p.y);
        }
        float vnoise(vec2 p) {
          vec2 i = floor(p);
          vec2 f = fract(p);
          f = f * f * (3.0 - 2.0 * f);
          return mix(
            mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x),
            mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x),
            f.y
          );
        }
        float rainRipple(vec2 p, float t) {
          vec2 cell = floor(p);
          vec2 f = fract(p) - 0.5;
          float rnd = h21(cell);
          float age = fract(t * (0.8 + rnd * 0.6) + rnd * 7.3);
          float d = length(f);
          float ring = smoothstep(0.04, 0.0, abs(d - age * 0.44));
          return ring * (1.0 - age) * step(0.35, rnd);
        }
        `
      )
      .replace(
        '#include <color_fragment>',
        /* glsl */ `
        #include <color_fragment>
        vec2 pUV = vec2(vWorldPos.x * 0.24, (vWorldPos.z - uScrollZ) * 0.19);
        float pN = vnoise(pUV) * 0.62 + vnoise(pUV * 2.35 + 4.1) * 0.28 + vnoise(pUV * 5.2) * 0.10;
        float puddle = smoothstep(0.51, 0.64, pN);
        diffuseColor.rgb *= mix(0.86, 0.40, puddle);
        `
      )
      .replace(
        '#include <roughnessmap_fragment>',
        /* glsl */ `
        #include <roughnessmap_fragment>
        float rip = rainRipple(vec2(vWorldPos.x * 1.9, (vWorldPos.z - uScrollZ) * 1.9), uTime)
                  + rainRipple(vec2(vWorldPos.x * 2.7 + 3.1, (vWorldPos.z - uScrollZ) * 2.7), uTime * 1.15);
        roughnessFactor = mix(clamp(roughnessFactor * 0.92, 0.36, 0.85), 0.055, puddle);
        roughnessFactor = clamp(roughnessFactor - rip * 0.03 * puddle, 0.035, 0.9);
        `
      );
  };
}

// ---------------------------------------------------------------------------
// Street construction (Wet-Puddle Cobblestone Road + Raised Dublin Sidewalks!)
// ---------------------------------------------------------------------------
function buildRoad(diff, nor, rough) {
  const length = 340;
  const zCenter = -length / 2 + 32; // extends seamlessly from z = -308 to z = +32 (ZERO seam!)

  const cloneRep = (tex, rx, ry) => {
    if (!tex) return null;
    const t = tex.clone();
    t.wrapS = THREE.RepeatWrapping;
    t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(rx, ry);
    t.needsUpdate = true;
    return t;
  };

  // Centre Henry St Granite Cobblestone Carriageway (x = -4.65..+4.65, width 9.3m)
  const cDiff = cloneRep(diff, 3.6, length / 2.6);
  const cNor = cloneRep(nor, 3.6, length / 2.6);
  const cRough = cloneRep(rough, 3.6, length / 2.6);
  roadTextures = [cDiff, cNor, cRough].filter(Boolean);

  const roadMat = new THREE.MeshPhysicalMaterial({
    map: cDiff,
    normalMap: cNor,
    normalScale: new THREE.Vector2(1.45, 1.45),
    roughnessMap: cRough,
    roughness: 0.72,
    metalness: 0.04,
    clearcoat: 0.34,
    clearcoatRoughness: 0.22,
    color: 0x7a808a,
    envMapIntensity: 0.85
  });
  if (!LOW) applyWetPuddleShader(roadMat);

  const road = new THREE.Mesh(new THREE.PlaneGeometry(STREET_HALF * 2 + 8, length), roadMat);
  road.rotation.x = -Math.PI / 2;
  road.position.set(0, 0.004, zCenter);
  road.receiveShadow = true;
  scene.add(road);

  // Subtle wet lane guidance strips for readable 5-lane Tetris weaving
  const stripMat = new THREE.MeshBasicMaterial({
    color: 0xfff0c8,
    transparent: true,
    opacity: 0.042,
    depthWrite: false
  });
  for (let i = -2; i <= 1; i++) {
    const strip = new THREE.Mesh(new THREE.PlaneGeometry(0.04, length), stripMat);
    strip.rotation.x = -Math.PI / 2;
    strip.position.set((i + 0.5) * LANE_W, 0.009, zCenter);
    scene.add(strip);
  }

  // Shared Raised Dublin Flagstone Sidewalks, Kerbstones & Gutters
  // Attached per scrolling segment (+ O'Connell St corner) so sidewalks NEVER cut off on either end!
  const sDiff = cloneRep(diff, 1.4, SEG_LEN / 3.4);
  const sNor = cloneRep(nor, 1.4, SEG_LEN / 3.4);
  const sRough = cloneRep(rough, 1.4, SEG_LEN / 3.4);

  streetAssets.sidewalkMat = new THREE.MeshStandardMaterial({
    map: sDiff,
    normalMap: sNor,
    normalScale: new THREE.Vector2(1.1, 1.1),
    roughnessMap: sRough,
    roughness: 0.72,
    metalness: 0.02,
    color: 0x9aa0aa,
    envMapIntensity: 0.55
  });
  streetAssets.kerbMat = new THREE.MeshStandardMaterial({ color: 0x5c626d, roughness: 0.48, metalness: 0.08 });
  streetAssets.gutterMat = new THREE.MeshStandardMaterial({ color: 0x262930, roughness: 0.25, metalness: 0.35 });
  streetAssets.grateMat = new THREE.MeshStandardMaterial({ color: 0x16181c, roughness: 0.35, metalness: 0.75 });
  streetAssets.bollardMat = new THREE.MeshStandardMaterial({ color: 0x0c0e12, roughness: 0.35, metalness: 0.85 });
  streetAssets.goldMat = new THREE.MeshStandardMaterial({ color: 0xd4a938, roughness: 0.25, metalness: 0.90 });

  // Perpendicular O'Connell St / An Post GPO Luas Cross-Street (z = +3.4)
  // Includes wide textured granite avenue floor along X (-120..+120) so Luas vista never shows open void!
  crossStreetGroup = new THREE.Group();
  const oconDiff = cloneRep(diff, 36, 3.5);
  const oconNor = cloneRep(nor, 36, 3.5);
  const oconMat = new THREE.MeshStandardMaterial({
    map: oconDiff,
    normalMap: oconNor,
    roughness: 0.56,
    metalness: 0.08,
    color: 0x5c626e
  });
  const oconRoad = new THREE.Mesh(new THREE.PlaneGeometry(240, 26), oconMat);
  oconRoad.rotation.x = -Math.PI / 2;
  oconRoad.position.set(0, 0.002, 5.5);
  oconRoad.receiveShadow = true;
  crossStreetGroup.add(oconRoad);

  // Corner return sidewalks connecting Henry St (z = -10.8) cleanly to O'Connell St crossing (z = +1.0)!
  const cornerLen = 11.82;
  const cornerZ = -4.9;
  for (const side of [-1, 1]) {
    const cWalk = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.08, cornerLen), streetAssets.sidewalkMat);
    cWalk.position.set(side * 5.85, 0.04, cornerZ);
    cWalk.receiveShadow = true;
    crossStreetGroup.add(cWalk);
    const cKerb = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.095, cornerLen), streetAssets.kerbMat);
    cKerb.position.set(side * 4.62, 0.048, cornerZ);
    cKerb.receiveShadow = true;
    crossStreetGroup.add(cKerb);
    const cGutter = new THREE.Mesh(new THREE.PlaneGeometry(0.18, cornerLen), streetAssets.gutterMat);
    cGutter.rotation.x = -Math.PI / 2;
    cGutter.position.set(side * 4.46, 0.008, cornerZ);
    crossStreetGroup.add(cGutter);
  }

  if (assets.oconnell) {
    crossStreetGroup.add(assets.oconnell.clone(true));
    const gpoSign = makeSign('AN POST  •  GPO DUBLIN', '#064e26', '#fde047', 12.2, 1.05);
    gpoSign.position.set(19.3, 4.42, -2.92);
    crossStreetGroup.add(gpoSign);

    const luasSign = makeSign('LUAS RED LINE  •  O\'CONNELL ST', '#3b1578', '#fbbf24', 4.3, 0.42);
    luasSign.position.set(-9.8, 3.05, 1.52);
    crossStreetGroup.add(luasSign);

    const westSign = makeSign('O\'CONNELL STREET', '#0f3d38', '#fef08a', 11.5, 0.72);
    westSign.position.set(-19.3, 3.88, -2.92);
    crossStreetGroup.add(westSign);
  } else {
    const railMat = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.92, roughness: 0.22 });
    for (const rz of [2.68, 4.12]) {
      const rail = new THREE.Mesh(new THREE.BoxGeometry(140, 0.04, 0.09), railMat);
      rail.position.set(0, 0.025, rz);
      crossStreetGroup.add(rail);
    }
  }
  scene.add(crossStreetGroup);
}

const stoneMat = new THREE.MeshStandardMaterial({ color: 0x8a8378, roughness: 0.8 });
const massMat = new THREE.MeshStandardMaterial({ color: 0x1a1a1e, roughness: 0.95 });
const streetAssets = {};

function buildDublinBin() {
  const grp = new THREE.Group();
  const mBody = new THREE.MeshStandardMaterial({ color: 0x0d3320, roughness: 0.42, metalness: 0.55 });
  const mGold = new THREE.MeshStandardMaterial({ color: 0xd4a938, roughness: 0.3, metalness: 0.85 });
  const cyl = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.20, 0.92, 12), mBody);
  cyl.position.y = 0.46;
  cyl.castShadow = true;
  grp.add(cyl);
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.14, 12), mBody);
  cap.position.y = 0.96;
  grp.add(cap);
  const band = new THREE.Mesh(new THREE.CylinderGeometry(0.226, 0.226, 0.05, 12), mGold);
  band.position.y = 0.72;
  grp.add(band);
  return grp;
}

const festoonWireMat = new THREE.MeshBasicMaterial({ color: 0x181a20 });
const festoonBulbGeo = new THREE.SphereGeometry(0.068, 8, 6);
const festoonBulbMat = new THREE.MeshStandardMaterial({
  color: 0xffe4a8,
  emissive: 0xffb84d,
  emissiveIntensity: 1.55,
  roughness: 0.15
});

function buildFestoonStrand(withBunting = false) {
  const g = new THREE.Group();
  const pts = [];
  const count = 13;
  for (let i = 0; i <= count; i++) {
    const t = i / count;
    const x = (t - 0.5) * 13.6;
    const sag = 4 * t * (1 - t) * 0.85;
    pts.push(new THREE.Vector3(x, 6.45 - sag, 0));
  }
  const curve = new THREE.CatmullRomCurve3(pts);
  const wire = new THREE.Mesh(new THREE.TubeGeometry(curve, 14, 0.015, 5, false), festoonWireMat);
  g.add(wire);
  const buntCols = [0x169b62, 0xffffff, 0xff883e]; // Irish tricolour festival pennants!
  for (let i = 1; i < count; i++) {
    const p = pts[i];
    const b = new THREE.Mesh(festoonBulbGeo, festoonBulbMat);
    b.position.set(p.x, p.y - 0.06, p.z);
    g.add(b);
    if (withBunting && i % 2 === 0) {
      const flag = new THREE.Mesh(
        new THREE.ConeGeometry(0.16, 0.34, 3),
        new THREE.MeshStandardMaterial({ color: buntCols[(i / 2) % 3], roughness: 0.72 })
      );
      flag.rotation.z = Math.PI;
      flag.position.set(p.x, p.y - 0.24, p.z);
      g.add(flag);
    }
  }
  return g;
}

function buildFlowerBasket() {
  const grp = new THREE.Group();
  const pot = new THREE.Mesh(
    new THREE.ConeGeometry(0.22, 0.22, 10),
    new THREE.MeshStandardMaterial({ color: 0x3b2618, roughness: 0.85 })
  );
  pot.rotation.x = Math.PI;
  grp.add(pot);
  const cols = [0xd9265e, 0xf59e0b, 0xa855f7, 0x22c55e];
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    const fl = new THREE.Mesh(
      new THREE.SphereGeometry(0.085, 7, 6),
      new THREE.MeshStandardMaterial({ color: cols[i % cols.length], roughness: 0.65 })
    );
    fl.position.set(Math.cos(a) * 0.14, 0.12 + (i % 2) * 0.05, Math.sin(a) * 0.14);
    grp.add(fl);
  }
  return grp;
}

function buildFacadeSide(seg, side, entry, segIdx) {
  const cfg = FACADES[entry.f];
  const width = SEG_LEN;
  const height = 12.4;
  const x = side * STREET_HALF;

  // Seamless segment-locked raised Dublin footpath + bevelled kerbstone + drainage gutter + storm grates + bollards!
  if (streetAssets.sidewalkMat) {
    const sWalk = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.08, SEG_LEN + 0.04), streetAssets.sidewalkMat);
    sWalk.position.set(side * 5.85, 0.04, 0);
    sWalk.receiveShadow = true;
    seg.add(sWalk);

    const sKerb = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.095, SEG_LEN + 0.04), streetAssets.kerbMat);
    sKerb.position.set(side * 4.62, 0.048, 0);
    sKerb.receiveShadow = true;
    seg.add(sKerb);

    const sGutter = new THREE.Mesh(new THREE.PlaneGeometry(0.18, SEG_LEN + 0.04), streetAssets.gutterMat);
    sGutter.rotation.x = -Math.PI / 2;
    sGutter.position.set(side * 4.46, 0.008, 0);
    seg.add(sGutter);

    for (const gz of [-7.0, 0.0, 7.0]) {
      const grate = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.015, 0.42), streetAssets.grateMat);
      grate.position.set(side * 4.46, 0.011, gz);
      seg.add(grate);
    }

    for (const bz of [-8.0, 0.0, 8.0]) {
      const bol = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.075, 0.86, 10), streetAssets.bollardMat);
      bol.position.set(side * 4.78, 0.51, bz);
      bol.castShadow = true;
      seg.add(bol);
      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.072, 10, 8), streetAssets.goldMat);
      cap.position.set(side * 4.78, 0.94, bz);
      seg.add(cap);
    }
  }

  const model3d = assets.facades3d[entry.f];
  if (model3d) {
    // Real 3D Blender architectural building block (varied rooflines, pilasters, balconies, canopies!)
    const b = model3d.clone(true);
    b.position.set(x, 0.08, 0);
    b.rotation.y = side < 0 ? -Math.PI / 2 : Math.PI / 2;
    seg.add(b);
    if (entry.f === 'arnotts' && entry.signs[0] === 'ARNOTTS' && assets.arnottsXmasSign) {
      const xs = assets.arnottsXmasSign.clone(true);
      xs.position.set(x, 0.08, 0);
      xs.rotation.y = side < 0 ? Math.PI / 2 : -Math.PI / 2;
      seg.add(xs);
    }
  } else {
    const fa = assets.facades[entry.f];
    const mat = fa
      ? new THREE.MeshStandardMaterial({
        map: entry.flip ? fa.mapFlip : fa.map,
        emissiveMap: entry.flip ? fa.emFlip : fa.em,
        emissive: 0xffffff,
        emissiveIntensity: 0.45,
        roughness: 0.78
      })
      : new THREE.MeshStandardMaterial({ color: 0x5a3a30, roughness: 0.9 });
    const facade = new THREE.Mesh(new THREE.PlaneGeometry(width, height), mat);
    facade.position.set(x, height / 2, 0);
    facade.rotation.y = side < 0 ? Math.PI / 2 : -Math.PI / 2;
    facade.receiveShadow = true;
    seg.add(facade);
  }

  // Crisp framed shop signs mounted cleanly along the projecting fascia
  cfg.signs.forEach((s, idx) => {
    const text = entry.signs[idx];
    if (!text) return;
    const sign = makeSign(text, s.bg, s.fg, s.w, s.h);
    const u = entry.flip ? 1 - s.u : s.u;
    const zLocal = (side < 0 ? -1 : 1) * (u - 0.5) * width;
    sign.position.set(x - side * 0.36, s.y * height + 0.08, zLocal);
    sign.rotation.y = side < 0 ? Math.PI / 2 : -Math.PI / 2;
    seg.add(sign);
  });

  if (assets.lamp) {
    for (const lz of [-5.5, 5.5]) {
      const lamp = assets.lamp.clone();
      lamp.position.set(side * 4.95, 0.08, lz);
      seg.add(lamp);
      const basket = buildFlowerBasket();
      basket.position.set(side * 4.70, 4.18, lz);
      seg.add(basket);
      seg.userData.lights.push({ kind: 'lamp', local: new THREE.Vector3(side * 4.95, 5.05, lz), color: 0xffaa56 });
    }
  } else {
    seg.userData.lights.push({ kind: 'lamp', local: new THREE.Vector3(side * 4.95, 5.05, 0), color: 0xffaa56 });
  }

  // Iconic Henry St flower/wrapping-paper market stalls & green Dublin bins on the raised sidewalk
  if (assets.marketStall && (segIdx + (side > 0 ? 1 : 0)) % 2 === 0) {
    const stall = assets.marketStall.clone(true);
    stall.position.set(side * 5.85, 0.08, side > 0 ? -1.5 : 2.2);
    stall.rotation.y = side < 0 ? Math.PI / 2 : -Math.PI / 2;
    stall.scale.setScalar(0.92);
    seg.add(stall);
  }
  const bin = buildDublinBin();
  bin.position.set(side * 4.88, 0.08, side > 0 ? 3.8 : -3.4);
  seg.add(bin);

  seg.userData.lights.push(
    { kind: 'spill', local: new THREE.Vector3(side * 5.6, 3.2, -4), color: cfg.light },
    { kind: 'spill', local: new THREE.Vector3(side * 5.6, 3.2, 5), color: cfg.light }
  );
}

function buildStreetWorld() {
  for (let i = 0; i < SEG_COUNT; i++) {
    const seg = new THREE.Group();
    seg.userData.lights = [];
    // First building block begins at z = -10.8 (flush behind the O'Connell St / GPO corner buildings!)
    seg.position.z = -21.8 - i * SEG_LEN;
    buildFacadeSide(seg, -1, LEFT_SEQ[i % LEFT_SEQ.length], i);
    buildFacadeSide(seg, 1, RIGHT_SEQ[i % RIGHT_SEQ.length], i);
    // Warm festoon string lights + alternating Irish bunting draped overhead across Henry Street!
    for (const fz of [-5.5, 5.5]) {
      const strand = buildFestoonStrand(fz > 0 && i % 2 === 1);
      strand.position.z = fz;
      seg.add(strand);
    }
    scene.add(seg);
    streetSegments.push(seg);
  }

  if (assets.spire) {
    const spire = assets.spire.clone();
    spire.position.set(0, 0, -230);
    spire.scale.setScalar(1.9);
    scene.add(spire);
    // Circular Dublin granite plaza plinth & warm dusk uplight at The Spire base!
    const plaza = new THREE.Mesh(
      new THREE.CylinderGeometry(7.2, 7.6, 0.22, 24),
      new THREE.MeshStandardMaterial({ color: 0x3b4048, roughness: 0.55 })
    );
    plaza.position.set(0, 0.11, -230);
    scene.add(plaza);
  }
}

const _tmpV = new THREE.Vector3();
function updateLightPools() {
  const lamps = [];
  const spills = [];
  for (const seg of streetSegments) {
    for (const L of seg.userData.lights) {
      _tmpV.copy(L.local).add(seg.position);
      if (_tmpV.z < -45 || _tmpV.z > 10) continue;
      const entry = { pos: _tmpV.clone(), color: L.color, d: Math.abs(_tmpV.z + 8) };
      (L.kind === 'lamp' ? lamps : spills).push(entry);
    }
  }
  lamps.sort((a, b) => a.d - b.d);
  spills.sort((a, b) => a.d - b.d);
  lampLights.forEach((l, i) => {
    const e = lamps[i];
    l.visible = !!e;
    if (e) l.position.copy(e.pos);
  });
  spillLights.forEach((l, i) => {
    const e = spills[i];
    l.visible = !!e;
    if (e) {
      l.position.copy(e.pos);
      l.color.setHex(e.color);
    }
  });
}

// ---------------------------------------------------------------------------
// Rain streaks + puddle splash rings
const RAIN_COUNT = LOW ? 220 : 520;
const rainPositions = new Float32Array(RAIN_COUNT * 6);
for (let i = 0; i < RAIN_COUNT; i++) {
  const rx = (Math.random() - 0.5) * 16;
  const ry = Math.random() * 10;
  const rz = 6 - Math.random() * 60;
  rainPositions.set([rx, ry, rz, rx - 0.03, ry - 0.42, rz + 0.12], i * 6);
}
const rainGeo = new THREE.BufferGeometry();
rainGeo.setAttribute('position', new THREE.BufferAttribute(rainPositions, 3));
const rainLines = new THREE.LineSegments(
  rainGeo,
  new THREE.LineBasicMaterial({ color: 0xc8dcff, transparent: true, opacity: 0.22, fog: true })
);
rainLines.frustumCulled = false;
scene.add(rainLines);

const SPLASH_COUNT = LOW ? 8 : 20;
const splashGeo = new THREE.RingGeometry(0.05, 0.095, 16);
const splashes = [];
for (let i = 0; i < SPLASH_COUNT; i++) {
  const mat = new THREE.MeshBasicMaterial({ color: 0xd8e4f5, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false });
  const m = new THREE.Mesh(splashGeo, mat);
  m.rotation.x = -Math.PI / 2;
  m.position.set((Math.random() - 0.5) * 8.4, 0.015, 1.5 - Math.random() * 28);
  scene.add(m);
  splashes.push({ mesh: m, mat, life: Math.random(), speed: 1.5 + Math.random() * 1.2 });
}

// ---------------------------------------------------------------------------
// Cast helpers (MPFB2 skinned humans + Blender props, all Y-up facing +Z!)
// ---------------------------------------------------------------------------
let shadowTex = null;
function attachContactShadow(parent, rx = 0.44, rz = 0.44, opacity = 0.45, yOff = 0.014) {
  if (!shadowTex) {
    const c = document.createElement('canvas');
    c.width = c.height = 128;
    const g = c.getContext('2d');
    const grd = g.createRadialGradient(64, 64, 4, 64, 64, 62);
    grd.addColorStop(0, 'rgba(0,0,0,0.85)');
    grd.addColorStop(0.55, 'rgba(0,0,0,0.38)');
    grd.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = grd;
    g.fillRect(0, 0, 128, 128);
    shadowTex = new THREE.CanvasTexture(c);
  }
  const mesh = new THREE.Mesh(
    new THREE.PlaneGeometry(rx * 2, rz * 2),
    new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, opacity, depthWrite: false })
  );
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = yOff;
  parent.add(mesh);
  return mesh;
}

function cloneCast(key, scale = 1.0) {
  const src = assets.cast[key];
  const g = new THREE.Group();
  if (!src) return g;
  const model = src.clone(true);
  model.traverse((o) => {
    if (o.isMesh) {
      o.castShadow = true;
      o.receiveShadow = true;
    }
  });
  model.scale.setScalar(scale);
  g.add(model);
  return g;
}

function cloneHuman(key, defaultClip = 'Walk', scale = 1.0, timeScale = 1.0) {
  const gltf = assets.humans[key];
  const g = new THREE.Group();
  if (!gltf) {
    // Graceful fallback if a background-loaded human hasn't finished streaming yet
    const fb = cloneCast(key, scale);
    g.add(fb);
    return { root: g, mixer: null, actions: {}, play: () => {}, isSkinned: false };
  }
  const model = SkeletonUtils.clone(gltf.scene);
  model.traverse((o) => {
    if (o.isMesh) {
      o.castShadow = true;
      o.receiveShadow = true;
      o.frustumCulled = false;
      if (o.material) {
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) {
          if (m.envMapIntensity !== undefined) m.envMapIntensity = 0.55;
          if (typeof m.roughness === 'number') m.roughness = Math.max(0.45, m.roughness);
        }
      }
    }
  });
  model.scale.setScalar(scale);
  g.add(model);
  attachContactShadow(g, 0.42 * scale, 0.42 * scale, 0.42);

  const mixer = new THREE.AnimationMixer(model);
  const actions = {};
  for (const clip of (gltf.animations || [])) {
    actions[clip.name] = mixer.clipAction(clip);
  }
  let currentName = null;
  let currentAction = null;

  function play(name, fade = 0.14, rate = timeScale, loopOnce = false) {
    const next = actions[name] || actions.Walk || actions.Idle || Object.values(actions)[0];
    if (!next || name === currentName) {
      if (currentAction) currentAction.timeScale = rate;
      return;
    }
    next.reset();
    next.timeScale = rate;
    next.setLoop(loopOnce ? THREE.LoopOnce : THREE.LoopRepeat, loopOnce ? 1 : Infinity);
    next.clampWhenFinished = loopOnce;
    next.play();
    if (currentAction && currentAction !== next) {
      currentAction.crossFadeTo(next, fade, false);
    }
    currentName = name;
    currentAction = next;
  }

  const startClip = actions[defaultClip] ? defaultClip : (actions.Walk ? 'Walk' : Object.keys(actions)[0]);
  if (startClip) {
    play(startClip, 0, timeScale, false);
    if (currentAction && currentAction.getClip().duration > 0) {
      currentAction.time = Math.random() * currentAction.getClip().duration;
    }
  }
  return { root: g, mixer, actions, play, isSkinned: Object.keys(actions).length > 0 };
}

function makeFlyingSeagull() {
  const src = assets.stork;
  const g = new THREE.Group();
  if (!src) return { root: g, mixer: null };
  const bird = SkeletonUtils.clone(src.scene);
  bird.traverse((o) => {
    if (o.isMesh) {
      o.castShadow = true;
      o.material = o.material.clone();
      o.material.color = new THREE.Color(0xf2f4f7);
      o.material.roughness = 0.55;
    }
  });
  bird.scale.setScalar(0.0082);
  bird.rotation.y = 0; // upright facing camera
  g.add(bird);
  const mixer = new THREE.AnimationMixer(bird);
  if (src.animations[0]) {
    const a = mixer.clipAction(src.animations[0]);
    a.play();
    a.timeScale = 1.35;
  }
  return { root: g, mixer };
}

let glowTex = null;
function makeGlowSprite(color, size) {
  if (!glowTex) {
    const c = document.createElement('canvas');
    c.width = c.height = 128;
    const g = c.getContext('2d');
    const grd = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    grd.addColorStop(0, 'rgba(255,255,255,1)');
    grd.addColorStop(0.35, 'rgba(255,255,255,0.35)');
    grd.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = grd;
    g.fillRect(0, 0, 128, 128);
    glowTex = new THREE.CanvasTexture(c);
  }
  const s = new THREE.Sprite(new THREE.SpriteMaterial({
    map: glowTex, color, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending
  }));
  s.scale.setScalar(size);
  return s;
}

// ---------------------------------------------------------------------------
// Player (Skinned MPFB2 human with Run / Jump / Duck / Punch / Idle clips)
// ---------------------------------------------------------------------------
let playerRig = null;
const playerGroup = new THREE.Group();
scene.add(playerGroup);

const punchRingMat = new THREE.MeshBasicMaterial({
  color: 0xffe27a, transparent: true, opacity: 0, side: THREE.DoubleSide,
  blending: THREE.AdditiveBlending, depthWrite: false
});
const punchRing = new THREE.Mesh(new THREE.RingGeometry(0.35, 0.65, 32), punchRingMat);
punchRing.position.set(0.15, 1.25, -0.85);
playerGroup.add(punchRing);

const rushLight = new THREE.PointLight(0xff6a1a, 0, 10, 2);
rushLight.position.set(0, 1.4, 0.5);
playerGroup.add(rushLight);

// ---------------------------------------------------------------------------
// Background sidewalk crowd (realistic skinned MPFB2 Dubliners!)
// ---------------------------------------------------------------------------
const crowd = [];
const SIDEWALK_INITIAL = ['pedestrian_elder', 'pedestrian_diverse', 'dublin_shopper'];
const SIDEWALK_EXTRA = ['crowd_old_woman', 'crowd_asian_man', 'crowd_builder', 'crowd_jogger', 'crowd_asian_woman'];

function addCrowdMember(key) {
  const h = cloneHuman(key, 'Walk', 0.96 + Math.random() * 0.08, 0.85 + Math.random() * 0.25);
  const side = Math.random() < 0.5 ? -1 : 1;
  const dir = Math.random() < 0.5 ? 1 : -1;
  h.root.position.set(side * (5.1 + Math.random() * 0.85), 0.08, -4 - Math.random() * 110);
  h.root.rotation.y = dir > 0 ? 0 : Math.PI;
  scene.add(h.root);
  crowd.push({ root: h.root, mixer: h.mixer, isSkinned: h.isSkinned, dir, walk: 0.9 + Math.random() * 0.4, phase: Math.random() * 6.28 });
}

function spawnCrowd() {
  const n = LOW ? 6 : 12;
  for (let i = 0; i < n; i++) {
    addCrowdMember(SIDEWALK_INITIAL[i % SIDEWALK_INITIAL.length]);
  }
}

// ---------------------------------------------------------------------------
// Gameplay state (5-lane slower Tetris-style crowd weaving!)
// ---------------------------------------------------------------------------
const OBSTACLE_TYPES = {
  pedestrian_elder: { id: 'pedestrian_elder', quote: '"MIND YERSELF!"', kind: 'punchable', badgeColor: '#d6a56b', mover: false },
  pedestrian_diverse: { id: 'pedestrian_diverse', quote: '"OH EXCUSE ME!"', kind: 'punchable', badgeColor: '#f59e0b', mover: false },
  dublin_shopper: { id: 'dublin_shopper', quote: '"ONLY WENT IN FOR SOCKS!"', kind: 'punchable', badgeColor: '#0284c7', mover: false },
  cafe_girl: { id: 'cafe_girl', quote: '"MIND ME FLAT WHITE!"', kind: 'punchable', badgeColor: '#d97706', mover: true },
  tracksuit_lad: { id: 'tracksuit_lad', quote: '"YUP BRO!"', kind: 'punchable', badgeColor: '#94a3b8', mover: true },
  gaa_pub_fan: { id: 'gaa_pub_fan', quote: '"MAYO FOR SAM!"', kind: 'punchable', badgeColor: '#dc2626', mover: true },
  nightout_crew: { id: 'nightout_crew', quote: '"OUTTA ME WAY HUN!"', kind: 'punchable', badgeColor: '#ec4899', mover: true },
  delivery_ebike: { id: 'delivery_ebike', quote: '"DELIVEROO! COMING THROUGH!"', kind: 'punchable', badgeColor: '#14b8a6', mover: true, fast: true },
  busker_musician: { id: 'busker_musician', quote: '"♪ GALWAY GIRL ♪"', kind: 'low', badgeColor: '#38bdf8', mover: false },
  street_sleeper: { id: 'street_sleeper', quote: '"ANY SPARE CHANGE?"', kind: 'low', badgeColor: '#a78bfa', outerOnly: true, mover: false },
  horse_carriage: { id: 'horse_carriage', quote: '"HORSE OUTSIDE!"', kind: 'carriage', badgeColor: '#d97706', span: 2, mover: false },
  horse_poop: { id: 'horse_poop', quote: '"MIND THE POOP!"', kind: 'low', badgeColor: '#92400e', mover: false },
  seagull_eating: { id: 'seagull_eating', quote: '"GIMME A CHIP!"', kind: 'low', badgeColor: '#f8fafc', mover: false },
  seagull_fly: { id: 'seagull_fly', quote: '"GIMME THAT ROLL!"', kind: 'high', badgeColor: '#e2e8f0', mover: false }
};

const PUNCH_QUIPS = ['EXCUSE ME!', "G'WAY!", 'NOT TODAY!', 'SOZ PAL!', 'MOVE IT!', 'FAIR PLAY!'];
const HIT_QUIPS = ['ME ROLL!!', 'WATCH IT PAL!', 'AWRIGHT?!', 'OI, CAREFUL!'];

// Progressive introduction schedule (so players have time to learn each character!)
const INTRO_SCHEDULE = [
  { at: 0, id: 'shoppers', types: ['dublin_shopper', 'pedestrian_elder', 'pedestrian_diverse'], name: 'Henry St Shoppers', action: 'WEAVE / PUNCH (F)', desc: 'Loaded with Penneys bags — weave into open gaps or shove past (F).' },
  { at: 12, id: 'cafe_girl', types: ['cafe_girl'], name: 'Henry St Café Girl', action: 'MAY SIDESTEP • PUNCH (F)', desc: 'Dashing out for a flat white — weave past or shove (F)!' },
  { at: 22, id: 'tracksuit_lad', types: ['tracksuit_lad'], name: 'Irish Yup Bros Crew', action: 'MAY SIDESTEP • PUNCH (F)', desc: 'Grey Nike Tech Fleece tracksuits & fluffy fades — whole crew walking together!' },
  { at: 50, id: 'seagull_eating', types: ['seagull_eating'], name: 'Chip-Eating Seagull', action: 'JUMP (↑ / SPACE)', desc: 'Pecking chips on the pavement — leap right over.' },
  { at: 78, id: 'busker_musician', types: ['busker_musician'], name: 'Henry St Busker', action: 'WEAVE / JUMP', desc: 'Strumming guitar with amp & coin case.' },
  { at: 110, id: 'gaa_pub_fan', types: ['gaa_pub_fan'], name: 'Mayo GAA Fan', action: 'WEAVE / PUNCH (F)', desc: 'Green & red on Henry Street — Mayo for Sam! May sway sideways.' },
  { at: 145, id: 'delivery_ebike', types: ['delivery_ebike'], name: 'Deliveroo E-Bike', action: 'DODGE / PUNCH (F)', desc: 'Black rain suit, hood & mask — fast & weaving!' },
  { at: 180, id: 'seagull_fly', types: ['seagull_fly'], name: 'Dive-Bombing Seagull', action: 'DUCK (↓) / PUNCH (F)', desc: 'Swooping at head height after your pints!' },
  { at: 215, id: 'nightout_crew', types: ['nightout_crew'], name: 'Dublin Night-Out Crew', action: 'WEAVE / PUNCH (F)', desc: 'Unpredictable movers on Henry Street!' },
  { at: 255, id: 'street_sleeper', types: ['street_sleeper'], name: 'Street Sleeper', action: 'OUTER LANES • JUMP', desc: 'Resting along the kerb — keep left/right clear or hop.' },
  { at: 295, id: 'horse_carriage', types: ['horse_carriage', 'horse_poop'], name: 'Horse & Carriage', action: 'WEAVE 2 LANES • JUMP POOP', desc: 'Blocks two lanes and leaves droppings behind!' }
];

const shownIntros = new Set();
let unlockedTypes = new Set(['dublin_shopper', 'pedestrian_elder', 'pedestrian_diverse']);
let pendingShowcase = null;
let bannerTimer = 0;

function showEncounterBanner(entry) {
  if (!encBanner) return;
  encName.textContent = entry.name;
  encAction.textContent = `[${entry.action}]`;
  encDesc.textContent = entry.desc;
  encBanner.classList.add('visible');
  bannerTimer = 4.6;
}

function checkProgressiveUnlocks() {
  for (const entry of INTRO_SCHEDULE) {
    if (distance >= entry.at && !shownIntros.has(entry.id)) {
      shownIntros.add(entry.id);
      entry.types.forEach((t) => unlockedTypes.add(t));
      showEncounterBanner(entry);
      if (entry.at > 0) pendingShowcase = entry.types[0];
      break;
    }
  }
}

let bestScore = Number(localStorage.getItem('hsd_best_v5') || 0);
bestEl.textContent = `${bestScore} m`;

let ready = false;
let state = 'menu';
let distance = 0;
let worldSpeed = 3.4; // Slower, more crowded Tetris-like pace
const MAX_SPEED = 9.2;
let waveCount = 1;
let spawnTimer = 0.85;
let shakeTime = 0;
let hitStop = 0;
let flashRed = 0;
let combo = 1;
let comboTimer = 0;
let rushTimer = 0;
let punchesLanded = 0;
let rollsGrabbed = 0;
let punchAmmo = 0; // 2 punches per Guinness pint drunk (1st splits the G, 2nd finishes it!)

function makePintSVG(isSplitG) {
  // Tulip Guinness pint icon: full stout + creamy head, OR "Split the G" half-drunk right across the middle of the G!
  if (!isSplitG) {
    return `<svg class="pint-svg" viewBox="0 0 24 36" aria-hidden="true">
      <path d="M4,3 L20,3 L18,19 L17,33 L7,33 L6,19 Z" fill="#0d0907" stroke="#c8a858" stroke-width="1.4"/>
      <path d="M4.4,3.5 L19.6,3.5 L19.1,9.5 L4.9,9.5 Z" fill="#f5ecd7"/>
      <text x="12" y="21.5" text-anchor="middle" fill="#f5d061" font-size="11" font-weight="900" font-family="Georgia,serif">G</text>
    </svg>`;
  }
  return `<svg class="pint-svg split-g" viewBox="0 0 24 36" aria-hidden="true">
    <path d="M4,3 L20,3 L18,19 L17,33 L7,33 L6,19 Z" fill="rgba(255,255,255,0.14)" stroke="#fde047" stroke-width="1.5"/>
    <path d="M6.1,18.5 L17.9,18.5 L17,33 L7,33 Z" fill="#0d0907"/>
    <rect x="6.0" y="16.4" width="12.0" height="2.6" rx="0.8" fill="#f5ecd7"/>
    <text x="12" y="21.5" text-anchor="middle" fill="#fde047" font-size="11" font-weight="900" font-family="Georgia,serif">G</text>
  </svg>`;
}

function renderPunchButton() {
  if (!punchBtn || !pintRack) return;
  if (punchAmmo <= 0) {
    punchBtn.classList.add('hidden');
    pintRack.innerHTML = '';
    return;
  }
  punchBtn.classList.remove('hidden');
  const fullPints = Math.floor(punchAmmo / 2);
  const hasSplitG = (punchAmmo % 2) === 1;
  const maxFullIcons = 5;
  let html = '';
  const shownFull = Math.min(fullPints, maxFullIcons);
  for (let i = 0; i < shownFull; i++) html += makePintSVG(false);
  if (fullPints > maxFullIcons) html += `<span class="pint-more">+${fullPints - maxFullIcons}</span>`;
  if (hasSplitG) html += makePintSVG(true);
  pintRack.innerHTML = html;
}

const player = {
  lane: 0, targetLane: 0, x: 0, y: 0, vy: 0,
  duckTimer: 0, punchTimer: 0, invulnTimer: 0, hp: 3, walkPhase: 0
};

let obstacles = [];
let collectibles = [];
let popups = [];
let particles3D = [];

const particleGeo = new THREE.BoxGeometry(0.065, 0.065, 0.065);
function spawn3DParticles(pos, count, colorHex) {
  const mat = new THREE.MeshBasicMaterial({ color: colorHex });
  for (let i = 0; i < count; i++) {
    const m = new THREE.Mesh(particleGeo, mat);
    m.position.copy(pos);
    scene.add(m);
    particles3D.push({
      mesh: m,
      vx: (Math.random() - 0.5) * 6,
      vy: 1.5 + Math.random() * 4,
      vz: (Math.random() - 0.5) * 6,
      life: 0.6
    });
  }
}

function worldToScreen(vec3) {
  const v = vec3.clone().project(camera);
  return { x: (v.x * 0.5 + 0.5) * fxCanvas.width, y: (-v.y * 0.5 + 0.5) * fxCanvas.height, visible: v.z < 1 };
}
function addPopup(text, worldPos, color = '#fde047', big = false) {
  const sc = worldToScreen(worldPos);
  popups.push({ text, x: sc.x, y: sc.y, vy: -70, life: 0.95, maxLife: 0.95, color, big });
}
function bumpCombo() {
  combo = Math.min(8, combo + 1);
  comboTimer = 4.2;
}
function updateHUD() {
  scoreEl.textContent = `${Math.floor(distance)} m`;
  bestEl.textContent = `${bestScore} m`;
  comboEl.textContent = `x${combo}`;
  if (waveEl) waveEl.textContent = `${waveCount}`;
  heartsEl.textContent = '❤️'.repeat(Math.max(0, player.hp)) + '🖤'.repeat(Math.max(0, 3 - player.hp));
  if (rushTimer > 0) {
    rushWrap.classList.add('active');
    rushFill.style.width = `${Math.max(0, (rushTimer / 4.5) * 100)}%`;
  } else {
    rushWrap.classList.remove('active');
  }
}

function clearEntities() {
  for (const ob of obstacles) scene.remove(ob.group);
  for (const c of collectibles) scene.remove(c.mesh);
  for (const p of particles3D) scene.remove(p.mesh);
  obstacles = [];
  collectibles = [];
  particles3D = [];
  popups = [];
}

function prepopulateInitialCrowd() {
  // Pack Henry Street right from second 0 so there's zero empty waiting time!
  // Wave 1 (z = -22) guarantees an early Guinness pint so the player can unlock Punch right away!
  const zRows = [-14, -22, -30, -39, -48];
  zRows.forEach((zPos, i) => {
    spawnWave(zPos, i === 0 ? 0 : null, i === 1);
  });
}

function resetGame() {
  if (!ready) return;
  clearEntities();
  distance = 0;
  worldSpeed = 3.4;
  waveCount = 1;
  spawnTimer = 1.2;
  shownIntros.clear();
  unlockedTypes = new Set(['dublin_shopper', 'pedestrian_elder', 'pedestrian_diverse']);
  pendingShowcase = null;
  bannerTimer = 0;
  if (encBanner) encBanner.classList.remove('visible');
  shakeTime = 0;
  hitStop = 0;
  flashRed = 0;
  combo = 1;
  comboTimer = 0;
  rushTimer = 0;
  punchesLanded = 0;
  rollsGrabbed = 0;
  punchAmmo = 0;
  renderPunchButton();
  Object.assign(player, { lane: 0, targetLane: 0, x: 0, y: 0, vy: 0, duckTimer: 0, punchTimer: 0, invulnTimer: 0, hp: 3, walkPhase: 0 });
  playerGroup.position.set(0, 0, 0);
  playerGroup.rotation.set(0, 0, 0);

  // Reset street buildings & perpendicular Luas cross-street back to the intersection!
  streetSegments.forEach((seg, i) => {
    seg.position.z = -21.8 - i * SEG_LEN;
  });
  if (crossStreetGroup) {
    crossStreetGroup.visible = true;
    crossStreetGroup.position.z = 0;
  }

  prepopulateInitialCrowd();

  goStats.style.display = 'none';
  overlay.classList.add('hidden');
  updateHUD();

  // Start with the iconic Dublin Luas drop-off intro cutscene on the perpendicular cross-street!
  if (luasMesh) {
    state = 'intro';
    introTime = 0;
    introBell1 = false;
    introBell2 = false;
    playerGroup.visible = false;
    luasMesh.visible = true;
    // Luas runs on the perpendicular tracks at z = +3.4 (between camera and player at z = 0!)
    luasMesh.position.set(34, 0, 3.4);
    Audio.sfxLuasBell();
  } else {
    state = 'playing';
    playerGroup.visible = true;
    checkProgressiveUnlocks();
    Audio.sfxStart();
    Audio.startMusic();
  }
}

function triggerGameOver() {
  state = 'gameover';
  Audio.stopMusic();
  overlayTitle.textContent = 'FLAT OUT ON HENRY ST!';
  overlaySub.textContent = 'The Dublin street crowd got the better of you. Shake it off and grab more Guinness pints!';
  goStats.innerHTML = `
    <div class="go-pill"><strong>${Math.floor(distance)} m</strong><span>Distance</span></div>
    <div class="go-pill"><strong>${bestScore} m</strong><span>Best Run</span></div>
    <div class="go-pill"><strong>${punchesLanded}</strong><span>Shoves</span></div>
    <div class="go-pill"><strong>${rollsGrabbed}</strong><span>Pints</span></div>`;
  goStats.style.display = 'flex';
  startBtn.textContent = 'Play Again';
  overlay.classList.remove('hidden');
}

function triggerAction(action) {
  if (state === 'menu' || state === 'gameover') {
    if (action === 'jump' || action === 'punch') resetGame();
    return;
  }
  if (state !== 'playing') return;
  if (action === 'left') {
    player.targetLane = Math.max(MIN_LANE, player.targetLane - 1);
    Audio.sfxLane();
  } else if (action === 'right') {
    player.targetLane = Math.min(MAX_LANE, player.targetLane + 1);
    Audio.sfxLane();
  } else if (action === 'jump') {
    if (player.y <= 0.04) {
      player.vy = 8.8;
      player.duckTimer = 0;
      Audio.sfxJump();
    }
  } else if (action === 'duck') {
    player.duckTimer = 0.6;
    if (player.y > 0) player.vy = -12;
    Audio.sfxDuck();
  } else if (action === 'punch') {
    if (punchAmmo <= 0) {
      addPopup('🍺 DRINK A GUINNESS TO PUNCH!', new THREE.Vector3(player.x, 2.0, 0), '#f5ecd7', false);
      return;
    }
    if (player.punchTimer <= 0.05) {
      const wasFullPint = (punchAmmo % 2) === 0;
      punchAmmo = Math.max(0, punchAmmo - 1);
      renderPunchButton();
      player.punchTimer = 0.32;
      Audio.sfxPunchSwing();
      const wp = new THREE.Vector3(player.x, 2.15, -0.4);
      addPopup(wasFullPint ? '🍺 SPLIT THE G!' : '🍺 PINT FINISHED!', wp, wasFullPint ? '#fde047' : '#f5ecd7', false);
      checkPunchHits(false);
    }
  }
}
window.HSD.triggerAction = triggerAction;

// ---------------------------------------------------------------------------
// Obstacles & 5-Lane Tetris Wave Spawner
// ---------------------------------------------------------------------------
const HUMAN_OBSTACLE_CLIPS = {
  pedestrian_elder: 'Walk',
  pedestrian_diverse: 'Walk',
  dublin_shopper: 'Walk',
  cafe_girl: 'Walk',
  tracksuit_lad: 'Walk',
  yup_bro_mate: 'Walk',
  gaa_pub_fan: 'Walk',
  nightout_crew: 'Walk',
  delivery_ebike: 'Ride',
  busker_musician: 'Strum'
};

function buildObstacleGroup(typeId) {
  const mixers = [];
  let g;
  let isSkinned = false;
  if (typeId === 'seagull_fly') {
    const s = makeFlyingSeagull();
    s.root.position.y = 1.58;
    g = new THREE.Group();
    g.add(s.root);
    if (s.mixer) mixers.push(s.mixer);
  } else if (typeId === 'tracksuit_lad') {
    // Lead Yup Bro in grey Nike-style Tech Fleece surrounded by his fade-haircut Yup Bro mates!
    g = new THREE.Group();
    const lead = cloneHuman('tracksuit_lad', 'Walk', 1.0, 1.0);
    g.add(lead.root);
    isSkinned = lead.isSkinned;
    if (lead.mixer) mixers.push(lead.mixer);
    const mateKey = assets.humans.yup_bro_mate ? 'yup_bro_mate' : 'tracksuit_lad';
    const mateOffsets = [
      { x: -0.58, z: -0.48, sc: 0.96, spd: 0.94 },
      { x: 0.58, z: -0.60, sc: 0.98, spd: 1.06 }
    ];
    for (const mo of mateOffsets) {
      const m = cloneHuman(mateKey, 'Walk', mo.sc, mo.spd);
      m.root.position.set(mo.x, 0, mo.z);
      g.add(m.root);
      if (m.mixer) mixers.push(m.mixer);
    }
  } else if (HUMAN_OBSTACLE_CLIPS[typeId]) {
    const clip = HUMAN_OBSTACLE_CLIPS[typeId];
    const h = cloneHuman(typeId, clip, 1.0, typeId === 'delivery_ebike' ? 1.3 : 1.0);
    g = h.root;
    isSkinned = h.isSkinned;
    if (h.mixer) mixers.push(h.mixer);
  } else if (typeId === 'horse_carriage') {
    g = cloneCast('horse_carriage', 0.96);
    attachContactShadow(g, 1.05, 1.9, 0.5);
  } else if (typeId === 'horse_poop') {
    g = cloneCast('horse_poop', 1.15);
    attachContactShadow(g, 0.48, 0.48, 0.35, 0.012);
  } else if (typeId === 'seagull_eating') {
    g = cloneCast('seagull_eating', 1.15);
    attachContactShadow(g, 0.46, 0.52, 0.35, 0.012);
  } else if (typeId === 'street_sleeper') {
    g = cloneCast('street_sleeper', 1.0);
    attachContactShadow(g, 0.62, 1.05, 0.45, 0.012);
  } else {
    g = cloneCast(typeId, 1.0);
  }
  return { group: g, mixers, isSkinned };
}

function addObstacleAt(typeId, laneVal, zPos, occupiedLanes = null, canShift = false) {
  const type = OBSTACLE_TYPES[typeId];
  const { group, mixers, isSkinned } = buildObstacleGroup(typeId);
  group.position.set(laneVal * LANE_W, 0, zPos);
  scene.add(group);

  const shiftDir = canShift && type.mover
    ? (laneVal <= MIN_LANE ? 1 : laneVal >= MAX_LANE ? -1 : (Math.random() < 0.5 ? -1 : 1))
    : 0;

  obstacles.push({
    type,
    group,
    mixers,
    isSkinned,
    lane: laneVal,
    lanes: occupiedLanes || [Math.round(laneVal)],
    z: zPos,
    knocked: false,
    vx: 0,
    vy: 0,
    vz: 0,
    hit: false,
    soundPlayed: false,
    shiftDir,
    shifted: false,
    phase: Math.random() * 6.28
  });
}

function spawnWave(zOverride = SPAWN_Z, forcedOpenLane = null, forcePint = false) {
  // Crowded slower Tetris density: 2-3 lanes early, 3-4 lanes mid/late (always >= 1 open gap!)
  waveCount = 1 + Math.floor(distance / 75);
  let targetFill = 2;
  if (distance < 70) targetFill = Math.random() < 0.45 ? 2 : 3;
  else if (distance < 180) targetFill = Math.random() < 0.35 ? 3 : 4;
  else targetFill = 4;

  // Always reserve at least 1 completely open gap lane
  const openLane = forcedOpenLane !== null ? forcedOpenLane : ALL_LANES[Math.floor(Math.random() * ALL_LANES.length)];
  const freeLanes = ALL_LANES.filter((l) => l !== openLane);

  const moverChance = Math.min(0.62, 0.08 + distance / 750);
  const used = new Set();

  // If a brand-new encounter just unlocked, showcase it first in this wave!
  if (pendingShowcase) {
    const scType = pendingShowcase;
    pendingShowcase = null;
    if (scType === 'horse_carriage') {
      const pairs = [[-2, -1], [-1, 0], [0, 1], [1, 2]].filter(([a, b]) => freeLanes.includes(a) && freeLanes.includes(b));
      if (pairs.length > 0) {
        const [a, b] = pairs[Math.floor(Math.random() * pairs.length)];
        addObstacleAt('horse_carriage', (a + b) / 2, zOverride, [a, b], false);
        used.add(a);
        used.add(b);
        addObstacleAt('horse_poop', Math.random() < 0.5 ? a : b, zOverride + 5.8, null, false);
      }
    } else if (scType === 'street_sleeper') {
      const outer = [-2, 2].filter((l) => freeLanes.includes(l));
      if (outer.length > 0) {
        const ol = outer[Math.floor(Math.random() * outer.length)];
        addObstacleAt('street_sleeper', ol, zOverride, [ol], false);
        used.add(ol);
      }
    } else {
      const l = freeLanes[Math.floor(Math.random() * freeLanes.length)];
      addObstacleAt(scType, l, zOverride, [l], OBSTACLE_TYPES[scType].mover);
      used.add(l);
    }
  }

  // Chance to spawn Dublin Horse & Carriage once unlocked (295m+)
  if (unlockedTypes.has('horse_carriage') && used.size === 0) {
    const carriagePairs = [
      [-2, -1], [-1, 0], [0, 1], [1, 2]
    ].filter(([a, b]) => freeLanes.includes(a) && freeLanes.includes(b));

    if (carriagePairs.length > 0 && Math.random() < 0.24 && targetFill >= 2) {
      const [a, b] = carriagePairs[Math.floor(Math.random() * carriagePairs.length)];
      addObstacleAt('horse_carriage', (a + b) / 2, zOverride, [a, b], false);
      used.add(a);
      used.add(b);
      addObstacleAt('horse_poop', Math.random() < 0.5 ? a : b, zOverride + 5.8, null, false);
    }
  }

  // Street sleeper respectfully on outer kerb lanes once unlocked (255m+)
  if (unlockedTypes.has('street_sleeper')) {
    const outerFree = [-2, 2].filter((l) => freeLanes.includes(l) && !used.has(l));
    if (outerFree.length > 0 && used.size < targetFill && Math.random() < 0.28) {
      const ol = outerFree[Math.floor(Math.random() * outerFree.length)];
      addObstacleAt('street_sleeper', ol, zOverride, [ol], false);
      used.add(ol);
    }
  }

  const normalPool = Array.from(unlockedTypes).filter(
    (t) => t !== 'horse_carriage' && t !== 'street_sleeper'
  );

  // Fill remaining Tetris slots from unlocked cast only
  const candidates = freeLanes.filter((l) => !used.has(l)).sort(() => Math.random() - 0.5);
  for (const lane of candidates) {
    if (used.size >= targetFill) break;
    const pick = normalPool[Math.floor(Math.random() * normalPool.length)];
    const zJitter = (Math.random() - 0.5) * 1.4;
    const canShift = Math.random() < moverChance;
    addObstacleAt(pick, lane, zOverride + zJitter, [lane], canShift);
    used.add(lane);
  }

  // Spawn a Pint of Guinness or Spice Bag inside the open Tetris gap (rarer & fuels 2 punches!)
  if (forcePint || Math.random() < 0.28) {
    const kind = (!forcePint && Math.random() < 0.12) ? 'spicebag' : 'pint';
    const src = kind === 'spicebag' ? assets.spiceBag : assets.guinnessPint;
    const holder = new THREE.Group();
    if (src) {
      const m = src.clone();
      m.scale.setScalar(kind === 'spicebag' ? 0.9 : 1.35);
      holder.add(m);
    }
    holder.add(makeGlowSprite(kind === 'spicebag' ? 0xff7a1a : 0xfbbf24, 1.35));
    holder.position.set(openLane * LANE_W, 0.95, zOverride);
    scene.add(holder);
    collectibles.push({ mesh: holder, lane: openLane, z: zOverride, kind, collected: false });
  }
}

function knock(target, side) {
  target.vx = side * (5 + Math.random() * 2);
  target.vy = 6.2;
  target.vz = -7;
}

function checkPunchHits(fromRush) {
  for (const ob of obstacles) {
    if (ob.knocked || ob.type.id === 'horse_carriage' || ob.type.id === 'horse_poop') continue;
    const laneDist = Math.abs(ob.lane - player.lane);
    if (laneDist < 0.72 && ob.z > -4.2 && ob.z < 1.2) {
      if (fromRush || ob.type.kind === 'punchable' || ob.type.id === 'seagull_fly' || ob.type.id === 'seagull_eating') {
        ob.knocked = true;
        knock(ob, ob.lane >= player.lane ? 1 : -1);
        if (ob.type.id.startsWith('seagull')) Audio.sfxSeagull();
        onPunchLanded(15, fromRush, ob.type.id.startsWith('seagull') ? 0xffffff : 0xffe27a);
      }
    }
  }
}

function onPunchLanded(base, fromRush, color) {
  punchesLanded++;
  bumpCombo();
  const pts = base * combo;
  distance += pts;
  shakeTime = 0.16;
  if (!fromRush) hitStop = 0.045;
  const wp = new THREE.Vector3(player.x, 1.4, -1.0);
  spawn3DParticles(wp, 14, color);
  addPopup(`${PUNCH_QUIPS[Math.floor(Math.random() * PUNCH_QUIPS.length)]} +${pts}m`, wp, '#ffb347', true);
  Audio.sfxPunchHit();
}

function damagePlayer() {
  if (player.invulnTimer > 0 || rushTimer > 0 || DEBUG_PUNCH) return;
  player.hp -= 1;
  player.invulnTimer = 1.2;
  combo = 1;
  shakeTime = 0.28;
  flashRed = 0.7;
  addPopup(HIT_QUIPS[Math.floor(Math.random() * HIT_QUIPS.length)], new THREE.Vector3(player.x, 2.0, 0), '#ff6b6b', true);
  Audio.sfxHit();
  updateHUD();
  if (player.hp <= 0) triggerGameOver();
}

// ---------------------------------------------------------------------------
// Update loop
// ---------------------------------------------------------------------------
function updateCrowd(dt, dz) {
  const t = performance.now() * 0.001;
  for (const c of crowd) {
    c.root.position.z += dz + c.dir * c.walk * dt;
    if (c.mixer) {
      c.mixer.update(dt);
    } else {
      c.root.position.y = Math.abs(Math.sin(t * 5 + c.phase)) * 0.045;
      c.root.rotation.z = Math.sin(t * 5 + c.phase) * 0.03;
    }
    if (c.root.position.z > 12) c.root.position.z -= 135 + Math.random() * 20;
    if (c.root.position.z < -140) c.root.position.z += 140;
  }
}

function update(dt) {
  const time = performance.now() * 0.001;
  gradePass.uniforms.time.value = time;
  roadUniforms.uTime.value = time;

  const runDz = state === 'playing' ? worldSpeed * (rushTimer > 0 ? 1.45 : 1) * dt : 0;
  const rp = rainGeo.attributes.position.array;
  for (let i = 0; i < RAIN_COUNT; i++) {
    const o = i * 6;
    rp[o + 1] -= 13 * dt;
    rp[o + 4] -= 13 * dt;
    rp[o + 2] += runDz;
    rp[o + 5] += runDz;
    if (rp[o + 1] < 0 || rp[o + 2] > 6) {
      const nx = player.x + (Math.random() - 0.5) * 16;
      const ny = 7 + Math.random() * 4;
      const nz = rp[o + 2] > 6 ? rp[o + 2] - 60 : rp[o + 2];
      rp.set([nx, ny, nz, nx - 0.03, ny - 0.42, nz + 0.12], o);
    }
  }
  rainGeo.attributes.position.needsUpdate = true;

  for (const sp of splashes) {
    sp.life += dt * sp.speed;
    if (sp.life >= 1) {
      sp.life = 0;
      sp.mesh.position.set((Math.random() - 0.5) * 8.4, 0.015, 1.5 - Math.random() * 28);
    } else {
      sp.mesh.position.z += runDz;
    }
    sp.mesh.scale.setScalar(0.5 + sp.life * 2.4);
    sp.mat.opacity = (1 - sp.life) * 0.32;
  }

  if (!ready) return;

  // --- DUBLIN LUAS RED LINE DROP-OFF INTRO CUTSCENE (Perpendicular Cross-Street!) ---
  if (state === 'intro') {
    introTime += dt;
    for (const ob of obstacles) for (const m of ob.mixers) m.update(dt * 0.5);
    updateCrowd(dt, 0);
    updateLightPools();

    // Phase 1 (0 -> 2.1s): Cinematic pan from An Post GPO portico following the Luas gliding in from RIGHT (+34) to x = 0!
    if (introTime < 2.1) {
      const t = introTime / 2.1;
      const easeOut = 1 - Math.pow(1 - t, 3);
      luasMesh.position.x = 34 * (1 - easeOut);
      const panEase = t * t * (3 - 2 * t);
      camera.position.set(
        -5.4 + (1.4 - -5.4) * panEase,
        3.2 + (2.75 - 3.2) * panEase,
        11.2 + (11.8 - 11.2) * panEase
      );
      camera.lookAt(
        13.5 + (0.0 - 13.5) * panEase,
        4.4 + (1.7 - 4.4) * panEase,
        -2.0 + (1.2 - -2.0) * panEase
      );
    } else if (introTime < 3.0) {
      // Phase 2 (2.1 -> 3.0s): Luas stops at O'Connell St / Henry St crossing! Player steps off on the OTHER (far) side (z = 0)!
      luasMesh.position.x = 0;
      if (!introBell1 && introTime > 2.18) {
        introBell1 = true;
        Audio.sfxLuasBell();
      }
      if (introTime > 2.4) {
        playerGroup.visible = true;
        if (playerRig && playerRig.mixer) {
          playerRig.play('Idle', 0.1, 1.0, false);
          playerRig.mixer.update(dt);
        }
      }
      camera.position.set(1.4, 2.75, 11.8);
      camera.lookAt(0, 1.7, 1.2);
    } else if (introTime < 4.9) {
      // Phase 3 (3.0 -> 4.9s): Luas pulls away to the LEFT (-38) past the Luas shelter & Georgian corner,
      // REVEALING the player on the far side while the camera smoothly zooms into Henry Street chase view!
      if (!introBell2) {
        introBell2 = true;
        Audio.sfxLuasBell();
      }
      const t = (introTime - 3.0) / 1.9;
      const easeIn = t * t * t;
      luasMesh.position.x = -38 * easeIn;

      const camEase = t * t * (3 - 2 * t);
      camera.position.set(
        1.4 * (1 - camEase),
        2.75 + (2.65 - 2.75) * camEase,
        11.8 + (5.2 - 11.8) * camEase
      );
      camera.lookAt(0, 1.7 + (1.3 - 1.7) * camEase, 1.2 + (-16 - 1.2) * camEase);

      if (playerRig && playerRig.mixer) {
        playerRig.play(t > 0.55 ? 'Walk' : 'Idle', 0.2, 1.15, false);
        playerRig.mixer.update(dt);
      }
    } else {
      luasMesh.visible = false;
      playerGroup.visible = true;
      state = 'playing';
      checkProgressiveUnlocks();
      Audio.sfxStart();
      Audio.startMusic();
    }
    return;
  }

  if (state === 'paused' || state === 'gameover') return;

  if (state !== 'playing') {
    if (crossStreetGroup) {
      crossStreetGroup.visible = true;
      crossStreetGroup.position.z = 0;
    }
    updateCrowd(dt, 0);
    if (playerRig && playerRig.mixer) {
      playerRig.play('Idle', 0.2, 0.9, false);
      playerRig.mixer.update(dt);
    }
    camera.position.set(Math.sin(time * 0.32) * 1.6, 2.55 + Math.sin(time * 0.45) * 0.10, 6.2);
    camera.lookAt(Math.sin(time * 0.22) * 2.5, 1.8, -16);
    updateLightPools();
    return;
  }

  if (hitStop > 0) {
    hitStop -= dt;
    return;
  }

  const rushMult = rushTimer > 0 ? 1.42 : 1.0;
  worldSpeed = Math.min(MAX_SPEED, worldSpeed + dt * 0.032); // Slower, crowded street pace
  const activeSpeed = worldSpeed * rushMult;
  const dz = activeSpeed * dt;
  distance += dz;

  // Progressive discovery banner timer & unlocks
  if (bannerTimer > 0) {
    bannerTimer -= dt;
    if (bannerTimer <= 0 && encBanner) encBanner.classList.remove('visible');
  }
  checkProgressiveUnlocks();

  if (Math.floor(distance) > bestScore) {
    bestScore = Math.floor(distance);
    localStorage.setItem('hsd_best_v5', String(bestScore));
  }

  roadUniforms.uScrollZ.value += dz;
  for (const t of roadTextures) t.offset.y += dz / 2.6;
  for (const seg of streetSegments) {
    seg.position.z += dz;
    if (seg.position.z > SEG_LEN + 12) seg.position.z -= SEG_COUNT * SEG_LEN;
  }
  if (crossStreetGroup && crossStreetGroup.visible) {
    crossStreetGroup.position.z += dz;
    if (crossStreetGroup.position.z > 36) crossStreetGroup.visible = false;
  }
  updateCrowd(dt, dz);
  updateLightPools();

  // Player motion across 5 Tetris lanes
  player.lane += (player.targetLane - player.lane) * Math.min(1, dt * 13);
  player.x = player.lane * LANE_W;
  if (player.y > 0 || player.vy !== 0) {
    player.y += player.vy * dt;
    player.vy -= 24 * dt;
    if (player.y <= 0) {
      player.y = 0;
      player.vy = 0;
    }
  }
  if (DEBUG_PUNCH) player.punchTimer = 0.2;
  player.duckTimer = Math.max(0, player.duckTimer - dt);
  player.punchTimer = Math.max(0, player.punchTimer - dt);
  player.invulnTimer = Math.max(0, player.invulnTimer - dt);
  shakeTime = Math.max(0, shakeTime - dt);
  flashRed = Math.max(0, flashRed - dt * 2.2);
  rushTimer = Math.max(0, rushTimer - dt);
  if (comboTimer > 0) {
    comboTimer -= dt;
    if (comboTimer <= 0) combo = 1;
  }

  // Real skeletal animation state machine for skinned MPFB2 player_dublin.glb!
  player.walkPhase += dt * (6.5 + activeSpeed * 0.55);
  if (playerRig) {
    const ducking = player.duckTimer > 0;
    const punching = player.punchTimer > 0;
    const jumping = player.y > 0.08;
    const lean = (player.lane - player.targetLane) * 0.24;
    if (playerRig.mixer) {
      if (punching) playerRig.play('Punch', 0.06, 1.8, false);
      else if (ducking) playerRig.play('Duck', 0.08, 1.2, false);
      else if (jumping) playerRig.play('Jump', 0.08, 1.0, false);
      else if (rushTimer > 0) playerRig.play('Run', 0.12, 1.15, false);
      else playerRig.play('Walk', 0.14, 1.15 + Math.max(0, activeSpeed - 3.4) * 0.14, false);
      playerRig.mixer.update(dt);
      playerGroup.position.set(player.x, player.y, 0);
      playerGroup.rotation.set(0, 0, lean);
      playerGroup.scale.set(1, 1, 1);
      playerRig.root.position.z = punching ? -Math.sin((player.punchTimer / 0.32) * Math.PI) * 0.28 : 0;
    } else {
      const bob = jumping ? 0 : Math.abs(Math.sin(player.walkPhase)) * 0.07;
      playerGroup.position.set(player.x, player.y + bob, 0);
      playerGroup.rotation.set(ducking ? -0.55 : 0, 0, lean);
      playerGroup.scale.set(1, ducking ? 0.62 : 1, 1);
    }
    playerGroup.visible = !(player.invulnTimer > 0 && Math.floor(performance.now() / 80) % 2 === 0);
  }

  punchRingMat.opacity = player.punchTimer > 0 ? Math.min(0.9, player.punchTimer * 3) : 0;
  punchRing.scale.setScalar(1 + (0.32 - player.punchTimer) * 2.8);
  rushLight.intensity = rushTimer > 0 ? 45 + Math.sin(time * 30) * 12 : 0;
  gradePass.uniforms.rush.value += ((rushTimer > 0 ? 1 : 0) - gradePass.uniforms.rush.value) * Math.min(1, dt * 5);
  gradePass.uniforms.damage.value = flashRed;

  // Slightly wider camera angle so all 5 lanes read like Tetris ahead!
  const targetFov = rushTimer > 0 ? 64 : 56 + Math.max(0, worldSpeed - 4.2) * 0.35;
  camera.fov += (targetFov - camera.fov) * Math.min(1, dt * 5);
  camera.updateProjectionMatrix();
  const cbob = player.y > 0.1 ? 0 : Math.abs(Math.sin(player.walkPhase)) * 0.035;
  const sx = shakeTime > 0 ? (Math.random() - 0.5) * shakeTime * 0.85 : 0;
  const sy = shakeTime > 0 ? (Math.random() - 0.5) * shakeTime * 0.85 : 0;
  camera.position.set(player.x * 0.55 + sx, 2.65 + player.y * 0.4 + cbob + sy, 5.2);
  camera.lookAt(player.x * 0.3, 1.3 + player.y * 0.2, -16);

  skyLight.position.set(player.x + 6, 18, 2);
  skyLight.target.position.set(player.x, 0, -8);
  rimLight.position.set(player.x - 7, 6.5, -14);
  rimLight.target.position.set(player.x, 1.0, 0);

  // Denser crowd waves (more people on Henry Street at a slower pace!)
  spawnTimer -= dt;
  if (spawnTimer <= 0) {
    spawnWave();
    spawnTimer = Math.max(1.15, 1.92 - (worldSpeed - 3.4) * 0.12) + Math.random() * 0.28;
  }
  if (rushTimer > 0) checkPunchHits(true);

  // Obstacles
  for (const ob of obstacles) {
    for (const m of ob.mixers) m.update(dt);

    if (ob.knocked) {
      ob.group.position.x += ob.vx * dt;
      ob.group.position.y += ob.vy * dt;
      ob.group.position.z += ob.vz * dt + dz;
      ob.vy -= 20 * dt;
      ob.group.rotation.x -= 6 * dt;
      ob.group.rotation.z += 5 * dt * Math.sign(ob.vx);
      continue;
    }

    const extraSpeed = ob.type.id === 'seagull_fly' ? 3.5
      : ob.type.id === 'delivery_ebike' ? 2.4
      : ob.type.id === 'horse_carriage' ? 0.6
      : (ob.type.kind === 'low' ? 0 : 0.7);
    ob.z += dz + extraSpeed * dt;
    ob.group.position.z = ob.z;

    // Smooth motion: skinned MPFB2 humans use real skeletal animation; props use subtle procedural motion
    if (ob.type.id === 'seagull_fly') {
      ob.group.position.y = Math.sin(time * 5 + ob.phase) * 0.12;
      ob.group.rotation.z = Math.sin(time * 3 + ob.phase) * 0.14;
    } else if (ob.type.id === 'seagull_eating') {
      ob.group.rotation.x = Math.max(0, Math.sin(time * 8 + ob.phase)) * 0.16;
    } else if (ob.type.id === 'horse_carriage') {
      ob.group.position.y = Math.abs(Math.sin(time * 6 + ob.phase)) * 0.04;
    } else if (ob.isSkinned || ob.type.id === 'street_sleeper' || ob.type.id === 'horse_poop') {
      ob.group.position.y = 0;
      ob.group.rotation.z = 0;
    } else {
      ob.group.position.y = Math.abs(Math.sin(time * 5.5 + ob.phase)) * 0.055;
      ob.group.rotation.z = Math.sin(time * 5.5 + ob.phase) * 0.035;
    }

    // Unexpected lateral movers (sidestep smoothly into an adjacent lane!)
    if (ob.shiftDir !== 0 && !ob.shifted && ob.z > -28 && ob.z < -11) {
      const targetLane = ob.lane + ob.shiftDir;
      if (targetLane >= MIN_LANE && targetLane <= MAX_LANE) {
        ob.lane += ob.shiftDir * dt * (ob.type.fast ? 1.8 : 1.0);
        ob.group.position.x = ob.lane * LANE_W;
        if (Math.abs(ob.lane - Math.round(ob.lane)) < 0.06 && Math.round(ob.lane) !== Math.round(ob.lanes[0])) {
          ob.lane = Math.round(ob.lane);
          ob.lanes = [ob.lane];
          ob.shifted = true;
        }
      }
    }

    if (!ob.soundPlayed && ob.z > -26) {
      ob.soundPlayed = true;
      if (ob.type.id.startsWith('seagull')) Audio.sfxSeagull();
      else if (ob.type.id === 'busker_musician') Audio.sfxGuitar();
      else if (ob.type.id === 'horse_carriage') Audio.sfxHorse();
      else if (ob.type.id === 'delivery_ebike') Audio.sfxBikeBell();
    }

    if (player.punchTimer > 0.08 && Math.abs(ob.lane - player.lane) < 0.68 && ob.z > -4.2 && ob.z < 1.0) {
      if (ob.type.kind === 'punchable' || ob.type.id === 'seagull_fly' || ob.type.id === 'seagull_eating') {
        checkPunchHits(false);
        continue;
      }
    }

    // Collision check (carriage blocks 2 lanes cleanly)
    const halfWidth = ob.type.id === 'horse_carriage' ? 1.05 : 0.48;
    const zMin = ob.type.id === 'horse_carriage' ? -2.2 : -0.85;
    const zMax = ob.type.id === 'horse_carriage' ? 2.1 : 0.75;
    if (!ob.hit && ob.z > zMin && ob.z < zMax && Math.abs(ob.lane - player.lane) < halfWidth) {
      const avoidedHigh = ob.type.kind === 'high' && player.duckTimer > 0;
      const avoidedLow = ob.type.kind === 'low' && player.y > 0.65;
      if (!avoidedHigh && !avoidedLow) {
        ob.hit = true;
        if (ob.type.id === 'horse_poop') spawn3DParticles(new THREE.Vector3(player.x, 0.25, 0), 16, 0x5c3818);
        damagePlayer();
      }
    }
  }
  obstacles = obstacles.filter((o) => {
    if (o.z > 10 || o.group.position.y < -6) {
      scene.remove(o.group);
      return false;
    }
    return true;
  });

  // Collectibles
  for (const c of collectibles) {
    c.z += dz;
    c.mesh.position.z = c.z;
    c.mesh.rotation.y += dt * 2.5;
    c.mesh.position.y = 1.05 + Math.sin(time * 4 + c.z) * 0.12;
    if (!c.collected && c.z > -1.0 && c.z < 1.0 && Math.abs(c.lane - player.lane) < 0.62) {
      c.collected = true;
      scene.remove(c.mesh);
      bumpCombo();
      const wp = new THREE.Vector3(player.x, 1.9, 0);
      if (c.kind === 'spicebag') {
        rushTimer = 4.5;
        distance += 40 * combo;
        spawn3DParticles(wp, 18, 0xff7a1a);
        addPopup('SPICE BAG RUSH!!', wp, '#ffd34d', true);
        Audio.sfxSpiceBag();
      } else {
        rollsGrabbed++;
        punchAmmo += 2;
        renderPunchButton();
        const pts = 25 * combo;
        distance += pts;
        spawn3DParticles(wp, 10, 0xfbbf24);
        addPopup(`🍺 GUINNESS! +2 PUNCHES`, wp, '#fde047', false);
        Audio.sfxPickup();
      }
    }
  }
  collectibles = collectibles.filter((c) => {
    if (c.collected) return false;
    if (c.z > 10) {
      scene.remove(c.mesh);
      return false;
    }
    return true;
  });

  particles3D = particles3D.filter((p) => {
    p.mesh.position.x += p.vx * dt;
    p.mesh.position.y += p.vy * dt;
    p.mesh.position.z += p.vz * dt;
    p.vy -= 14 * dt;
    p.life -= dt;
    if (p.life <= 0) {
      scene.remove(p.mesh);
      return false;
    }
    return true;
  });

  for (const p of popups) {
    p.y += p.vy * dt;
    p.life -= dt;
  }
  popups = popups.filter((p) => p.life > 0);
  updateHUD();
}

// ---------------------------------------------------------------------------
// 2D overlay: non-blocking brief punch/pickup popups only (NO blocking labels!)
// ---------------------------------------------------------------------------
function drawFXOverlay() {
  fxCtx.clearRect(0, 0, fxCanvas.width, fxCanvas.height);
  for (const p of popups) {
    fxCtx.save();
    fxCtx.globalAlpha = Math.max(0, Math.min(1, (p.life / p.maxLife) * 1.4));
    fxCtx.font = `700 ${p.big ? 24 : 18}px "Uncial Antiqua", Georgia, serif`;
    fxCtx.textAlign = 'center';
    fxCtx.lineWidth = 5;
    fxCtx.strokeStyle = '#000000';
    fxCtx.strokeText(p.text, p.x, p.y);
    fxCtx.fillStyle = p.color;
    fxCtx.fillText(p.text, p.x, p.y);
    fxCtx.restore();
  }
}

// ---------------------------------------------------------------------------
// Controls
// ---------------------------------------------------------------------------
window.addEventListener('keydown', (e) => {
  if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(e.code)) e.preventDefault();
  if (e.code === 'KeyP' || e.code === 'Escape') {
    togglePause();
    return;
  }
  if (e.code === 'ArrowLeft' || e.code === 'KeyA') triggerAction('left');
  else if (e.code === 'ArrowRight' || e.code === 'KeyD') triggerAction('right');
  else if (e.code === 'ArrowUp' || e.code === 'KeyW' || e.code === 'Space') triggerAction('jump');
  else if (e.code === 'ArrowDown' || e.code === 'KeyS') triggerAction('duck');
  else if (e.code === 'KeyF' || e.code === 'KeyX' || e.code === 'Enter') triggerAction('punch');
});

let touchStartX = 0;
let touchStartY = 0;
container.addEventListener('touchstart', (e) => {
  touchStartX = e.touches[0].clientX;
  touchStartY = e.touches[0].clientY;
}, { passive: true });
container.addEventListener('touchend', (e) => {
  const dx = e.changedTouches[0].clientX - touchStartX;
  const dy = e.changedTouches[0].clientY - touchStartY;
  if (Math.hypot(dx, dy) < 24) triggerAction('punch');
  else if (Math.abs(dx) > Math.abs(dy)) triggerAction(dx > 0 ? 'right' : 'left');
  else triggerAction(dy < 0 ? 'jump' : 'duck');
}, { passive: true });

function togglePause() {
  if (state === 'playing') {
    state = 'paused';
    Audio.stopMusic();
    overlayTitle.textContent = 'PAUSED';
    overlaySub.textContent = 'Catch your breath outside Arnotts. Press P or Resume when ready.';
    goStats.style.display = 'none';
    startBtn.textContent = 'Resume Run';
    overlay.classList.remove('hidden');
  } else if (state === 'paused') {
    state = 'playing';
    overlay.classList.add('hidden');
    Audio.startMusic();
  }
}

startBtn.addEventListener('click', () => {
  if (state === 'paused') togglePause();
  else resetGame();
});
muteBtn.addEventListener('click', () => {
  muteBtn.textContent = Audio.toggleMute() ? '🔇' : '🔊';
});
pauseBtn.addEventListener('click', togglePause);

// ---------------------------------------------------------------------------
// Boot — Fast initial load (core humans + props), then stream remaining MPFB2 cast
// ---------------------------------------------------------------------------
startBtn.disabled = true;
startBtn.textContent = 'Loading Dublin Cast…';
manager.onProgress = (_url, loaded, total) => {
  if (!ready) startBtn.textContent = `Loading Henry Street… ${Math.round((loaded / total) * 100)}%`;
};

const PROP_CAST_KEYS = [
  'street_sleeper',
  'horse_carriage',
  'horse_poop',
  'seagull_eating'
];

const INITIAL_HUMAN_KEYS = [
  'player_dublin',
  'dublin_shopper',
  'cafe_girl',
  'pedestrian_elder',
  'pedestrian_diverse',
  'tracksuit_lad',
  'yup_bro_mate'
];

const LAZY_HUMAN_KEYS = [
  'busker_musician',
  'gaa_pub_fan',
  'delivery_ebike',
  'nightout_crew',
  'crowd_old_woman',
  'crowd_asian_man',
  'crowd_builder',
  'crowd_jogger',
  'crowd_asian_woman'
];

async function preloadRemainingHumans() {
  for (let i = 0; i < LAZY_HUMAN_KEYS.length; i += 3) {
    const batch = LAZY_HUMAN_KEYS.slice(i, i + 3);
    await Promise.all(batch.map(async (key) => {
      const gltf = await loadGLTF(`assets/humans/${key}.glb?v=mayo1`);
      if (gltf) {
        assets.humans[key] = gltf;
        if (key.startsWith('crowd_') && (!LOW || crowd.length < 7)) {
          addCrowdMember(key);
        }
      }
    }));
  }
}

async function boot() {
  const facadeKeys = Object.keys(FACADES);
  const baseResults = await Promise.all([
    loadHDR('assets/hdri/evening_street_2k.hdr'),
    loadTex('assets/textures/dublin_cloudy_sky.jpg'),
    loadTex('assets/textures/paving/diff.jpg'),
    loadTex('assets/textures/paving/nor.jpg', false),
    loadTex('assets/textures/paving/rough.jpg', false),
    loadGLTF('assets/characters/Stork.glb'),
    loadGLTF('assets/models/dublin_lamp.glb'),
    loadGLTF('assets/models/spire.glb'),
    loadGLTF('assets/models/guinness_pint.glb'),
    loadGLTF('assets/models/spice_bag.glb'),
    loadGLTF('assets/models/luas_tram.glb'),
    loadGLTF('assets/models/oconnell_intersection.glb'),
    loadGLTF('assets/models/market_stall.glb'),
    loadGLTF('assets/models/arnotts_xmas_sign.glb'),
    ...facadeKeys.map((k) => loadTex(FACADES[k].file)),
    ...facadeKeys.map((k) => loadGLTF(`assets/models/facade_3d_${k}.glb`)),
    ...PROP_CAST_KEYS.map((k) => loadGLTF(`assets/cast/${k}.glb`)),
    ...INITIAL_HUMAN_KEYS.map((k) => loadGLTF(`assets/humans/${k}.glb?v=walk2`))
  ]);

  let idx = 0;
  const hdr = baseResults[idx++];
  const cloudySky = baseResults[idx++];
  const diff = baseResults[idx++];
  const nor = baseResults[idx++];
  const rough = baseResults[idx++];
  const stork = baseResults[idx++];
  const lamp = baseResults[idx++];
  const spire = baseResults[idx++];
  const chickenRoll = baseResults[idx++];
  const spiceBag = baseResults[idx++];
  const luasGltf = baseResults[idx++];
  const oconnellGltf = baseResults[idx++];
  const stallGltf = baseResults[idx++];
  const arnottsXmasGltf = baseResults[idx++];
  if (arnottsXmasGltf) assets.arnottsXmasSign = arnottsXmasGltf.scene;
  const facadeTexs = baseResults.slice(idx, idx + facadeKeys.length);
  idx += facadeKeys.length;
  const facade3dGltfs = baseResults.slice(idx, idx + facadeKeys.length);
  idx += facadeKeys.length;
  const propGltfs = baseResults.slice(idx, idx + PROP_CAST_KEYS.length);
  idx += PROP_CAST_KEYS.length;
  const humanGltfs = baseResults.slice(idx, idx + INITIAL_HUMAN_KEYS.length);

  if (hdr) {
    hdr.mapping = THREE.EquirectangularReflectionMapping;
    scene.environment = hdr;
    scene.environmentIntensity = 0.72;
  }
  if (cloudySky) {
    cloudySky.mapping = THREE.EquirectangularReflectionMapping;
    scene.background = cloudySky;
    scene.backgroundBlurriness = 0.0;
    scene.backgroundIntensity = 0.96;
  } else if (hdr) {
    scene.background = hdr;
    scene.backgroundBlurriness = 0.45;
    scene.backgroundIntensity = 0.52;
  }

  facadeKeys.forEach((k, i) => {
    const t = facadeTexs[i];
    if (t) {
      const em = makeEmissiveMask(t.image);
      assets.facades[k] = {
        map: t,
        mapFlip: mirroredTex(t),
        em,
        emFlip: mirroredTex(em),
        aspectInv: t.image.height / t.image.width
      };
    }
    if (facade3dGltfs[i]) {
      facade3dGltfs[i].scene.traverse((o) => {
        if (o.isMesh) {
          o.castShadow = true;
          o.receiveShadow = true;
          if (o.material && typeof o.material.emissiveIntensity === 'number') {
            o.material.emissiveIntensity = Math.min(o.material.emissiveIntensity, 0.55);
          }
        }
      });
      assets.facades3d[k] = facade3dGltfs[i].scene;
    }
  });

  const prep = (gltf, maxEm = 2.4) => {
    if (!gltf) return null;
    gltf.scene.traverse((o) => {
      if (o.isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
        if (o.material && typeof o.material.emissiveIntensity === 'number') {
          o.material.emissiveIntensity = Math.min(o.material.emissiveIntensity, maxEm);
        }
      }
    });
    return gltf.scene;
  };
  assets.lamp = prep(lamp, 1.8);
  assets.spire = prep(spire, 3.2);
  assets.guinnessPint = prep(chickenRoll, 1.5);
  assets.spiceBag = prep(spiceBag, 1.5);
  assets.oconnell = prep(oconnellGltf, 1.4);
  assets.marketStall = prep(stallGltf, 1.0);
  assets.stork = stork;

  if (luasGltf) {
    luasMesh = prep(luasGltf);
    luasMesh.visible = false;
    scene.add(luasMesh);
  }

  PROP_CAST_KEYS.forEach((k, i) => {
    assets.cast[k] = prep(propGltfs[i]);
  });
  INITIAL_HUMAN_KEYS.forEach((k, i) => {
    if (humanGltfs[i]) assets.humans[k] = humanGltfs[i];
  });

  buildRoad(diff, nor, rough);
  buildStreetWorld();
  spawnCrowd();

  // Player faces DOWN Henry Street (away from camera) with skeletal Run/Jump/Duck/Punch/Idle!
  playerRig = cloneHuman('player_dublin', 'Idle', 1.0, 1.0);
  playerRig.root.rotation.y = Math.PI;
  playerGroup.add(playerRig.root);

  ready = true;
  startBtn.disabled = false;
  startBtn.textContent = 'Hit Henry Street';
  preloadRemainingHumans();
  if (params.has('autostart')) resetGame();
}
boot();

let lastTime = performance.now();
function animate(now) {
  requestAnimationFrame(animate);
  const dt = Math.min(0.05, (now - lastTime) / 1000);
  lastTime = now;
  update(dt);
  composer.render();
  drawFXOverlay();
}
requestAnimationFrame(animate);
