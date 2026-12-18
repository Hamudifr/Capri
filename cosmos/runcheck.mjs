// Static runtime check: execute the cosmos scene-construction logic against
// the real THREE.js in Node, stubbing DOM/canvas/WebGL and the post-processing
// composer. Catches any thrown error that would kill the script before render.
import * as THREE from './vendor/three.module.js';
import fs from 'fs';

const T = Object.assign({}, THREE);

// chainable callable stub for canvas 2d context
function chainable() {
  const store = {};
  const fn = function () { return chainable(); };
  return new Proxy(fn, {
    get(t, prop) {
      if (prop in store) return store[prop];
      if (prop === 'then' || prop === Symbol.toPrimitive) return undefined;
      return chainable();
    },
    set(t, prop, val) { store[prop] = val; return true; },
  });
}
function makeCanvas() {
  return { width: 0, height: 0, getContext: () => chainable(),
    style: {}, addEventListener: () => {} };
}
class FakeRenderer {
  domElement = makeCanvas();
  setPixelRatio() {} setSize() {} setClearColor() {}
  render() {} getDrawingBufferSize(v) { v.set(1280, 720); return v; }
  getSize(v) { v.set(1280, 720); return v; }
  getContext() { return {}; }
}
T.WebGLRenderer = FakeRenderer;

// stub post-processing pieces
class FakeComposer {
  constructor() {} addPass() {} setSize() {} render() {}
}
const stubs = { EffectComposer: FakeComposer, RenderPass: FakeComposer,
  UnrealBloomPass: FakeComposer, OutputPass: FakeComposer };

const canvasEl = makeCanvas();
globalThis.document = {
  getElementById: () => canvasEl,
  createElement: (t) => t === 'canvas' ? makeCanvas() : { style:{} },
  addEventListener: () => {},
};
globalThis.window = {
  innerWidth: 1280, innerHeight: 720, devicePixelRatio: 1,
  addEventListener: () => {},
};
globalThis.requestAnimationFrame = () => 0;
globalThis.performance = { now: () => 0 };

const html = fs.readFileSync('./index.html', 'utf8');
const m = html.match(/<script type="module">([\s\S]*?)<\/script>/);
if (!m) { console.error('NO SCRIPT FOUND'); process.exit(2); }
let code = m[1];
// strip ALL import lines (invalid inside a Function body)
code = code.replace(/^\s*import[^\n]*\n/gm, '');

const fn = new Function('THREE', ...Object.keys(stubs), code);
try {
  fn(T, ...Object.values(stubs));
  console.log('RESULT: scene construction + composer setup completed WITHOUT throwing');
} catch (e) {
  console.error('RESULT: THREW during setup:\n' + e.stack);
  process.exit(1);
}
