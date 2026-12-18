// shaders.js — custom toon shader with Fresnel rim light for DOMAIN ZERO.
// Research-backed (toon/cel shading guides): quantized diffuse bands + hard
// specular step + Fresnel rim light that separates characters from background
// and adds volume. Uses only core three.js (ShaderMaterial + uniforms), no
// post-processing passes required — mobile-friendly.
import * as THREE from './vendor/three.module.js';

// Toon+rim vertex shader: computes view-space normal + view position so the
// fragment shader can do NdotL (diffuse), half-vector specular, and Fresnel rim.
const TOON_RIM_VERT = /* glsl */ `
  varying vec3 vNormal;
  varying vec3 vViewPos;
  void main() {
    vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
    vNormal = normalize(normalMatrix * normal);
    vViewPos = -mvPos.xyz; // view-space position (pointing toward camera)
    gl_Position = projectionMatrix * mvPos;
  }
`;

// Toon+rim fragment shader:
//  - quantized diffuse (banded) using the gradient map
//  - hard specular via step()
//  - Fresnel rim light (colored, wraps edges)
//  - ambient floor so shadowed sides never go pure black
const TOON_RIM_FRAG = /* glsl */ `
  uniform vec3 uColor;
  uniform vec3 uRimColor;
  uniform float uRimPower;
  uniform float uRimIntensity;
  uniform float uSpecIntensity;
  uniform sampler2D uGradient;
  varying vec3 vNormal;
  varying vec3 vViewPos;

  void main() {
    vec3 N = normalize(vNormal);
    vec3 V = normalize(vViewPos);
    // Light direction (fixed key light, matches scene's directional key).
    vec3 L = normalize(vec3(0.6, 0.8, 0.5));

    // Quantized diffuse: NdotL mapped through the gradient ramp.
    float ndl = max(dot(N, L), 0.0);
    float band = texture2D(uGradient, vec2(ndl, 0.5)).r;
    vec3 diffuse = uColor * band;

    // Hard specular (toon): step the half-vector dot for a crisp highlight.
    vec3 H = normalize(L + V);
    float spec = pow(max(dot(N, H), 0.0), 48.0);
    spec = step(0.5, spec);
    vec3 specular = vec3(1.0) * spec * uSpecIntensity;

    // Fresnel rim: bright at grazing angles, separates from background.
    float rim = 1.0 - max(dot(N, V), 0.0);
    rim = pow(clamp(rim, 0.0, 1.0), uRimPower) * uRimIntensity;
    vec3 rimCol = uRimColor * rim;

    // Ambient floor so unlit sides keep form.
    vec3 ambient = uColor * 0.18;

    vec3 final = ambient + diffuse + specular + rimCol;
    gl_FragColor = vec4(final, 1.0);
  }
`;

// createToonRimMaterial builds a custom toon+rim ShaderMaterial.
// rimColor: the character's accent rim color (Gojo blue, Sukuna red-pink).
// gradient: the shared GRADIENT_MAP ramp from characters.js.
export function createToonRimMaterial(colorHex, rimColorHex, gradient) {
  return new THREE.ShaderMaterial({
    uniforms: {
      uColor: { value: new THREE.Color(colorHex) },
      uRimColor: { value: new THREE.Color(rimColorHex) },
      uRimPower: { value: 2.6 },
      uRimIntensity: { value: 0.9 },
      uSpecIntensity: { value: 0.35 },
      uGradient: { value: gradient },
    },
    vertexShader: TOON_RIM_VERT,
    fragmentShader: TOON_RIM_FRAG,
  });
}

// Glow sprite texture: radial gradient for additive bloom-like halos.
// Generated once, shared, so we never allocate textures per effect.
let _glowTex = null;
export function getGlowTexture() {
  if (_glowTex) return _glowTex;
  const size = 128;
  const data = new Uint8Array(size * size * 4);
  const cx = size / 2, cy = size / 2;
  const maxR = size / 2;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const dx = x - cx, dy = y - cy;
      const r = Math.sqrt(dx * dx + dy * dy) / maxR;
      const a = Math.max(0, 1 - r);
      const idx = (y * size + x) * 4;
      data[idx] = 255;
      data[idx + 1] = 255;
      data[idx + 2] = 255;
      data[idx + 3] = Math.floor(a * 255);
    }
  }
  const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  tex.minFilter = tex.magFilter = THREE.NearestFilter;
  tex.needsUpdate = true;
  _glowTex = tex;
  return tex;
}

// createGlowSprite builds an additive-blended sprite for bloom-like glow.
// Returns a THREE.Sprite sized `radius`, tinted `color`.
export function createGlowSprite(color, radius) {
  const mat = new THREE.SpriteMaterial({
    map: getGlowTexture(),
    color,
    transparent: true,
    opacity: 1.0,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const sprite = new THREE.Sprite(mat);
  sprite.scale.set(radius * 2, radius * 2, 1);
  return sprite;
}
