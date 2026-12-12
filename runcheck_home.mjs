// Static-execution check for the homepage swarm script.
// Extracts the inline <script> and runs it against a stubbed DOM so a
// setup throw fails loudly — the standing discipline for pages.
import { readFileSync } from 'node:fs';

const html = readFileSync('./index.html', 'utf8');
const m = html.match(/<script>([\s\S]*?)<\/script>/);
if (!m) { console.error('NO SCRIPT FOUND'); process.exit(1); }
const src = m[1];

// ---- minimal DOM stub ----
function makeCanvas() {
  const ctx = {
    setTransform(){}, clearRect(){}, save(){}, restore(){},
    beginPath(){}, arc(){}, fill(){}, stroke(){}, moveTo(){}, lineTo(){},
    fillText(){}, closePath(){},
    fillStyle:'', strokeStyle:'', lineWidth:1, globalAlpha:1,
    shadowColor:'', shadowBlur:0, font:'', textAlign:''
  };
  return {
    width:0, height:0,
    getContext(){ return ctx; },
    getBoundingClientRect(){ return {width:800, height:380, left:0, top:0}; },
    addEventListener(){}, style:{}
  };
}
const canvas = makeCanvas();

// selector buttons stub
function makeButton(){ return { dataset:{cls:'clique'}, classList:{add(){},remove(){}}, addEventListener(){} }; }
const buttons = [makeButton(),makeButton(),makeButton(),makeButton(),makeButton(),makeButton()];

const elements = {};
function el(id){
  if(!elements[id]) elements[id] = {
    textContent:'', innerHTML:'',
    getBoundingClientRect(){ return {width:800,height:380,left:0,top:0}; },
    addEventListener(){}
  };
  return elements[id];
}
const document = {
  getElementById(id){ return id === 'swarm' ? canvas : el(id); },
  querySelectorAll(){ return buttons; },
  createElement(){ return makeCanvas(); }
};

global.document = document;
global.window = { devicePixelRatio:1, addEventListener(){} };
global.requestAnimationFrame = () => {};

try {
  (0, eval)(src);
} catch (e) {
  console.error('SETUP THREW:', e.message);
  console.error(e.stack);
  process.exit(1);
}

console.log('homepage swarm script: scene setup + first frame ran WITHOUT throwing.');
