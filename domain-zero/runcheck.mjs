// runcheck.mjs — DOMAIN ZERO harness integrity check.
// 1) module graph imports cleanly in Node (syntax + import resolution)
// 2) index.html references resolve to existing files
// 3) if a base URL is given: HTTP 200 + correct MIME for every asset
// Usage: node runcheck.mjs [baseUrl]
import { readFileSync, existsSync, writeFileSync, mkdtempSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import { dirname, join, relative } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const root = here;
const baseUrl = process.argv[2] || null;
const checks = [];
const ok = (name, detail) => checks.push({ name, pass: true, detail });
const bad = (name, detail) => checks.push({ name, pass: false, detail });

// 1) module graph — browser-bound app.js gets a syntax check (--check),
// the rest get a real ESM import in Node.
for (const mod of ['glb.js', 'poses.js', 'characters.js', 'gates.js']) {
  try {
    await import('./' + mod);
    ok(`module imports: ${mod}`, 'ESM graph resolves');
  } catch (e) {
    bad(`module imports: ${mod}`, String(e && e.message ? e.message : e));
  }
}
try {
  const tmp = join(mkdtempSync(join(tmpdir(), 'dz-')), 'app.mjs');
  writeFileSync(tmp, readFileSync(join(here, 'app.js'), 'utf8'));
  execFileSync(process.execPath, ['--check', tmp], { stdio: 'pipe' });
  ok('module syntax: app.js', 'ESM parse clean (browser module)');
} catch (e) {
  bad('module syntax: app.js', String(e && e.stderr ? e.stderr.toString().slice(0, 300) : e));
}

// 2) files referenced by index.html exist
const html = readFileSync(join(root, 'index.html'), 'utf8');
const refs = [...html.matchAll(/(?:src|href)="([^"]+)"/g)].map((m) => m[1]).filter((r) => !r.startsWith('http'));
for (const ref of refs) {
  const p = join(root, ref);
  existsSync(p) ? ok(`asset exists: ${ref}`, 'on disk') : bad(`asset exists: ${ref}`, 'MISSING');
}

// 3) three.js version pin (pipeline doc: version pinned as a gate)
try {
  const three = readFileSync(join(root, 'vendor/three.core.js'), 'utf8');
  const rev = three.match(/REVISION\s*=\s*'([^']+)'/);
  rev ? ok('three.js vendored', `REVISION ${rev[1]}`) : bad('three.js vendored', 'REVISION not found');
} catch (e) {
  bad('three.js vendored', String(e));
}

// 4) optional HTTP check
if (baseUrl) {
  for (const path of ['/', '/app.js', '/gates.js', '/characters.js', '/poses.js', '/glb.js', '/vendor/three.module.js']) {
    try {
      const res = await fetch(baseUrl + path);
      const isJs = path.endsWith('.js');
      const mime = res.headers.get('content-type') || '';
      if (res.status === 200 && (!isJs || mime.includes('javascript'))) {
        ok(`http ${path}`, `200 ${mime}`);
      } else {
        bad(`http ${path}`, `${res.status} ${mime}`);
      }
    } catch (e) {
      bad(`http ${path}`, String(e));
    }
  }
}

const passed = checks.filter((c) => c.pass).length;
const receipt = {
  test: 'domain-zero runcheck',
  generated_at: new Date().toISOString(),
  base_url: baseUrl,
  checks,
  result: passed === checks.length ? 'PASS' : 'FAIL',
};
console.log(JSON.stringify(receipt, null, 2));
process.exit(passed === checks.length ? 0 : 1);
