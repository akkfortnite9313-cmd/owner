// Preview of the map, built from tools/preview/world.json (same data as src/server/WorldData.luau)
// plus the functional pieces from WorldBuilder.luau (plots, podiums, arches, gates) mirrored by hand.
import * as THREE from 'three';
import { buildParts, material } from './prims.js';
import { place, tagHtml, RARITY } from './scenes.js';

const D2R = Math.PI / 180;
const hex = (h) => { const c = new THREE.Color(h); return [Math.round(c.r * 255), Math.round(c.g * 255), Math.round(c.b * 255)]; };

function terrain(ctx, world) {
  const tc = world.terrainColors;
  world.terrain.forEach((op, i) => {
    const lift = i * 0.003;
    let mesh;
    const matName = op[op.length - 1];
    const color = hex(tc[matName] || '#888888');
    const mat = material(color, matName === 'CrackedLava' ? 'Neon' : 'Grass', 0);
    if (op[0] === 'block') {
      mesh = new THREE.Mesh(new THREE.BoxGeometry(op[4], op[5], op[6]), mat);
      mesh.position.set(op[1], op[2] + lift, op[3]);
    } else if (op[0] === 'ball') {
      mesh = new THREE.Mesh(new THREE.SphereGeometry(op[4], 40, 24), mat);
      mesh.position.set(op[1], op[2], op[3]);
    } else {
      mesh = new THREE.Mesh(new THREE.CylinderGeometry(op[5], op[5], op[4], 48), mat);
      mesh.position.set(op[1], op[2], op[3]);
    }
    mesh.receiveShadow = true; mesh.castShadow = op[0] !== 'block';
    ctx.scene.add(mesh);
  });
}

const tplCache = {};
function prop(ctx, world, name, x, y, z, yaw, scale, parent) {
  const t = world.templates[name];
  if (!t) return;
  const g = buildParts(t.parts, scale);
  g.position.set(x, y, z);
  g.rotation.y = yaw * D2R;
  if (t.fx.includes('lamp') || t.fx.includes('lava')) {
    const l = new THREE.PointLight(t.fx.includes('lava') ? 0xff7a20 : 0xffd696, 12, 22 * scale, 2);
    l.position.set(0, t.fx.includes('lava') ? 1 : 6.9 * scale, 0);
    g.add(l);
  }
  (parent || ctx.scene).add(g);
  return g;
}

function textSprite(text, w, h, bg, fg = '#fff8e6', font = 64) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const x = c.getContext('2d');
  if (bg) { x.fillStyle = bg; x.fillRect(0, 0, w, h); }
  x.font = `700 ${font}px Fredoka, Arial Rounded MT Bold, Arial`;
  x.textAlign = 'center'; x.textBaseline = 'middle';
  x.lineWidth = font / 6; x.strokeStyle = '#2a190e'; x.strokeText(text, w / 2, h / 2 + 2);
  x.fillStyle = fg; x.fillText(text, w / 2, h / 2 + 2);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function box(ctx, size, pos, color, matName = 'SmoothPlastic', opts = {}) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(...size), material(hex(color), matName, opts.tr || 0));
  m.position.set(...pos); m.castShadow = true; m.receiveShadow = true;
  if (opts.rot) m.rotation.set(...opts.rot);
  ctx.scene.add(m); return m;
}
function vcyl(ctx, h, d, pos, color, matName = 'SmoothPlastic', tr = 0) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(d / 2, d / 2, h, 40), material(hex(color), matName, tr));
  m.position.set(...pos); m.castShadow = true; m.receiveShadow = true; ctx.scene.add(m); return m;
}

function plots(ctx, world, owner) {
  const SLOT_COLS = [-15, -7.5, 0, 7.5, 15], SLOT_ROWS = [16, 7, -2, -11];
  const out = [];
  world.plots.forEach(([px, pz], i) => {
    box(ctx, [50, 1.2, 50], [px, 0, pz], '#80d65c', 'Grass');
    for (const [ex, ez] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) {
      const alongX = ex === 0;
      box(ctx, alongX ? [51, 1.5, 1] : [1, 1.5, 51], [px + ex * 25, 0.15, pz + ez * 25], '#a5a5af', 'Cobblestone');
    }
    for (const pl of world.plotProps) prop(ctx, world, pl[0], px + pl[1], pl[2], pz + pl[3], pl[4], pl[5]);
    for (const sx of [-9, 9]) box(ctx, [0.8, 7, 0.8], [px + sx, 4.1, pz + 26.2], '#7a5030', 'Wood');
    box(ctx, [19.6, 4.2, 0.3], [px, 6.6, pz + 26.0], '#6e4628', 'Wood');
    const name = i === 0 ? (owner || 'Empty Ranch') : (i % 3 === 1 ? 'xX_Lasso_Xx\'s Ranch' : 'Empty Ranch');
    const sign = new THREE.Mesh(new THREE.BoxGeometry(19, 3.6, 0.5), [
      material(hex('#f0cd8c'), 'Wood', 0), material(hex('#f0cd8c'), 'Wood', 0), material(hex('#f0cd8c'), 'Wood', 0),
      material(hex('#f0cd8c'), 'Wood', 0),
      new THREE.MeshStandardMaterial({ map: textSprite(name, 760, 144, '#f0cd8c'), roughness: 0.8 }),
      new THREE.MeshStandardMaterial({ map: textSprite(name, 760, 144, '#f0cd8c'), roughness: 0.8 })]);
    sign.position.set(px, 6.6, pz + 26.2); sign.castShadow = true; ctx.scene.add(sign);
    const pads = [];
    let n = 0;
    for (const sz of SLOT_ROWS) for (const sx of SLOT_COLS) {
      n++;
      vcyl(ctx, 0.7, 5.6, [px + sx, 0.6 + 0.35, pz + sz], '#ebe8e1', 'SmoothPlastic');
      const unlocked = i === 0 ? n <= 12 : n <= 6;
      vcyl(ctx, 0.16, 4.8, [px + sx, 0.6 + 0.74, pz + sz], unlocked ? '#6effaa' : '#96969e', unlocked ? 'Neon' : 'SmoothPlastic', unlocked ? 0.25 : 0);
      pads.push([px + sx, 0.6 + 0.82, pz + sz]);
    }
    out.push(pads);
  });
  return out;
}

function arches(ctx, world) {
  const names = ['Meme Meadow', 'Desert of Drip  -  Power 10', 'Neon Volcano  -  Power 25'];
  const cols = ['#5aaa46', '#d79646', '#963cc8'];
  world.zones.forEach(([z0], i) => {
    for (const x of [-14, 14]) {
      vcyl(ctx, 17, 2.2, [x, 8.5, z0], '#7a5030', 'Wood');
      vcyl(ctx, 1.2, 3, [x, 0.6, z0], '#8c8c96', 'Cobblestone');
      box(ctx, [1, 1.3, 1], [x, 13.5, z0 - 1.6], '#ffd68c', 'Neon');
    }
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.9, 0.9, 32, 24), material(hex('#7a5030'), 'Wood', 0));
    beam.rotation.z = Math.PI / 2; beam.position.set(0, 17, z0); beam.castShadow = true; ctx.scene.add(beam);
    box(ctx, [25, 5.8, 0.4], [0, 14.2, z0 + 0.1], '#462d1c', 'Wood');
    const tex = textSprite(names[i], 1200, 250, cols[i], '#fff0c8', 96);
    const board = new THREE.Mesh(new THREE.BoxGeometry(24, 5, 0.6), [0, 0, 0, 0, 1, 1].map(k => k ? new THREE.MeshStandardMaterial({ map: tex, roughness: 0.8 }) : material(hex(cols[i]), 'Wood', 0)));
    board.position.set(0, 14.2, z0); ctx.scene.add(board);
    if (i > 0) {
      const gate = new THREE.Mesh(new THREE.BoxGeometry(240, 40, 1), new THREE.MeshBasicMaterial({ color: 0xff4040, transparent: true, opacity: 0.18 }));
      gate.position.set(0, 20, z0 - 2); ctx.scene.add(gate);
    }
  });
}

function buildMap(ctx, world, opts = {}) {
  terrain(ctx, world);
  for (const pl of world.place) prop(ctx, world, pl[0], pl[1], pl[2], pl[3], pl[4], pl[5]);
  arches(ctx, world);
  return plots(ctx, world, opts.owner);
}

function wild(ctx, list) {
  for (const [id, x, z, yaw, mut] of list) place(ctx, id, x, z, yaw, { fs: 13, mutation: mut, scale: ctx.models[id].meta.scale });
}

function hud(ctx, opts) {
  const btn = (txt, col, col2, extra) => `<div style="${extra};position:absolute;border-radius:14px;border:3px solid #1b1b2b;
    background:linear-gradient(180deg,${col} 0%,${col2} 100%);box-shadow:0 5px 0 #1b1b2b,inset 0 3px 0 rgba(255,255,255,.35);
    color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;gap:6px;text-shadow:0 2px 0 #1b1b2b,0 0 3px #1b1b2b">${txt}</div>`;
  let html = `
  <div style="position:absolute;left:50%;top:10px;transform:translateX(-50%);display:flex;gap:10px;align-items:center">
    <div style="border-radius:16px;border:3px solid #1b1b2b;background:linear-gradient(180deg,#5fe36f,#2fae46);box-shadow:0 5px 0 #1b1b2b,inset 0 3px 0 rgba(255,255,255,.35);padding:4px 18px 6px;text-align:center;min-width:190px">
      <div style="font-size:34px;color:#fff;font-weight:700;text-shadow:0 3px 0 #1b1b2b,0 0 3px #1b1b2b">💰 ${opts.cash || '$12.4K'}</div>
      <div style="font-size:17px;color:#eaffea;font-weight:700;text-shadow:0 2px 0 #1b1b2b;margin-top:-4px">+${opts.income || '$186'}/s</div>
    </div>
  </div>
  ${btn('🛒 SHOP', '#ffc04d', '#ff8a1c', 'left:12px;top:40%;width:128px;height:52px;font-size:21px')}
  ${btn('♻️ REBIRTH', '#d48bff', '#9a3fe0', 'left:12px;top:calc(40% + 64px);width:128px;height:52px;font-size:19px')}
  ${btn('💎 STORE', '#6fd0ff', '#2f8fe8', 'left:12px;top:calc(40% + 128px);width:128px;height:52px;font-size:21px')}`;
  if (opts.tug) {
    html += `${btn('PULL!', '#7cf08a', '#2fbf4f', 'right:26px;bottom:150px;width:150px;height:150px;border-radius:50%;font-size:36px')}
    <div style="position:absolute;left:50%;top:104px;transform:translateX(-50%);width:440px;border-radius:18px;border:3px solid #1b1b2b;background:linear-gradient(180deg,rgba(52,48,84,.95),rgba(30,28,52,.95));box-shadow:0 5px 0 #1b1b2b;padding:8px 14px 10px;text-align:center">
      <div style="font-size:22px;font-weight:700;color:${RARITY[opts.tug.rarity]};text-shadow:0 2px 0 #111">🤠 ${opts.tug.name} <span style="font-size:16px">[${opts.tug.rarity}]</span></div>
      <div style="margin:8px 0 6px;height:26px;border-radius:13px;background:#14121f;border:2px solid #000;overflow:hidden">
        <div style="width:${opts.tug.p}%;height:100%;border-radius:12px;background:linear-gradient(180deg,#ffe36b,#ffb21c)"></div></div>
      <div style="font-size:19px;font-weight:700;color:#ffe36b;text-shadow:0 2px 0 #111">TAP! TAP! TAP!</div></div>`;
  } else {
    html += btn('🤠 LASSO', '#ffb35c', '#ff7a1c', 'right:26px;bottom:150px;width:150px;height:150px;border-radius:50%;font-size:28px');
  }
  if (opts.toast) html += `<div style="position:absolute;left:50%;bottom:24px;transform:translateX(-50%);border-radius:12px;border:3px solid #1b1b2b;background:linear-gradient(180deg,#d68bff,#9b45e6);box-shadow:0 4px 0 #1b1b2b;padding:6px 16px;font-size:18px;color:#fff;font-weight:700;text-shadow:0 2px 0 #1b1b2b">${opts.toast}</div>`;
  ctx.ui = html;
}

function rope(ctx, from, to) {
  const mid = from.clone().lerp(to, 0.5); mid.y += 1.4;
  const curve = new THREE.QuadraticBezierCurve3(from, mid, to);
  const m = new THREE.Mesh(new THREE.TubeGeometry(curve, 40, 0.14, 8), material(hex('#cda05a'), 'SmoothPlastic', 0));
  m.castShadow = true; ctx.scene.add(m);
}

function avatar(ctx, x, z, yaw, shirt = '#3b6fe0') {
  const g = new THREE.Group();
  const part = (s, p, c) => { const m = new THREE.Mesh(new THREE.BoxGeometry(...s), material(hex(c), 'SmoothPlastic', 0)); m.position.set(...p); m.castShadow = true; g.add(m); return m; };
  part([2, 2, 1], [0, 3, 0], shirt); part([1, 2, 1], [-0.5, 1, 0], '#2d3550'); part([1, 2, 1], [0.5, 1, 0], '#2d3550');
  part([1, 2, 1], [-1.5, 3, 0], '#f5c89a');
  const arm = part([1, 2, 1], [1.5, 3.6, -0.5], '#f5c89a'); arm.rotation.x = -1.3;
  const head = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 1.2, 24), material(hex('#f5c89a'), 'SmoothPlastic', 0));
  head.position.set(0, 4.6, 0); head.castShadow = true; g.add(head);
  const hat = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.2, 0.12, 24), material(hex('#7a4a28'), 'SmoothPlastic', 0)); hat.position.set(0, 5.25, 0); g.add(hat);
  const hat2 = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.65, 0.7, 24), material(hex('#7a4a28'), 'SmoothPlastic', 0)); hat2.position.set(0, 5.6, 0); g.add(hat2);
  g.position.set(x, 0, z); g.rotation.y = yaw; ctx.scene.add(g);
  return g;
}

export async function buildWorldScene(mode, ctx, params) {
  const world = await (await fetch('./world.json')).json();
  ctx.scene.fog = new THREE.Fog(0xcfe6ff, 160, 620);
  ctx.sun.shadow.camera.left = -160; ctx.sun.shadow.camera.right = 160;
  ctx.sun.shadow.camera.top = 160; ctx.sun.shadow.camera.bottom = -160;
  ctx.sun.shadow.camera.updateProjectionMatrix();

  if (mode === 'ranch') {
    ctx.sun.position.set(-40, 140, 20); ctx.sun.target.position.set(-90, 0, -40); ctx.scene.add(ctx.sun.target);
    const pads = buildMap(ctx, world, { owner: "Your Ranch" });
    const mine = ['Bonkus', 'PebblePete', 'SirQuackers', 'NoodleMoo', 'Toastoad', 'WobblePug', 'Cactoni', 'Sharkwich', 'LlamaDrama', 'BurritoBandito', 'Chonkadillo', 'PharaohPigeon'];
    const muts = { 2: 'Gold', 9: 'Gold' };
    mine.forEach((id, k) => {
      const [x, y, z] = pads[0][k];
      const g = ctx.buildCreature(ctx.models, id, ctx.models[id].meta.scale);
      g.position.set(x, y + g.userData.height / 2, z); g.rotation.y = Math.PI; ctx.scene.add(g);
      ctx.tags.push({ obj: g, lift: g.userData.height / 2 + 0.4, html: tagHtml(ctx.models[id].meta, 12, muts[k]) });
    });
    avatar(ctx, -88, -8, Math.PI * 0.85);
    ctx.camera.fov = 50; ctx.camera.updateProjectionMatrix();
    ctx.camera.position.set(-80, 30, 22);
    ctx.camera.lookAt(-90, 0, -38);
    hud(ctx, { cash: '$48.2K', income: '$612' });
  } else if (mode === 'meadow') {
    ctx.sun.target.position.set(0, 0, 80); ctx.scene.add(ctx.sun.target);
    ctx.sun.position.set(-60, 140, 20);
    buildMap(ctx, world);
    wild(ctx, [
      ['Toastoad', 6, 66, 0.4], ['Bonkus', -12, 60, 0.9], ['NoodleMoo', -24, 84, 2.0], ['SirQuackers', 24, 92, -0.5],
      ['PebblePete', -4, 104, 0.4], ['WobblePug', 34, 72, -1.2, 'Gold'], ['Bonkus', -40, 56, 0.3], ['SirQuackers', 46, 110, 0.6],
      ['NoodleMoo', 10, 128, 3.0], ['Bonkus', -30, 120, 1.0],
    ]);
    const me = avatar(ctx, 3, 47, Math.PI * 0.92);
    const hand = new THREE.Vector3(3.8, 4.0, 45.6);
    rope(ctx, hand, new THREE.Vector3(6, 1.6, 64.5));
    // someone running home with a brainrot over their head
    avatar(ctx, -18, 44, Math.PI * 0.15, '#e04848');
    const carried = ctx.buildCreature(ctx.models, 'Toastoad', 1.05);
    carried.position.set(-18, 5.8 + carried.userData.height / 2, 44); carried.rotation.y = Math.PI * 0.15; ctx.scene.add(carried);
    ctx.camera.fov = 55; ctx.camera.updateProjectionMatrix();
    ctx.camera.position.set(-1, 13, 28);
    ctx.camera.lookAt(5, 2, 70);
    hud(ctx, { tug: { name: 'Toastoad', rarity: 'Rare', p: 64 }, toast: '✨ A Gold Pharaoh Pigeon appeared in Desert of Drip!' });
  } else if (mode === 'overview') {
    ctx.sun.position.set(-120, 260, 120); ctx.sun.target.position.set(0, 0, 150); ctx.scene.add(ctx.sun.target);
    ctx.sun.shadow.camera.left = -330; ctx.sun.shadow.camera.right = 330; ctx.sun.shadow.camera.top = 420; ctx.sun.shadow.camera.bottom = -420;
    ctx.sun.shadow.camera.far = 1000; ctx.sun.shadow.camera.updateProjectionMatrix();
    ctx.scene.fog = new THREE.Fog(0xcfe6ff, 500, 1400);
    buildMap(ctx, world);
    ctx.camera.fov = 50; ctx.camera.updateProjectionMatrix();
    ctx.camera.position.set(230, 260, -260);
    ctx.camera.lookAt(0, 0, 170);
  } else if (mode === 'desert' || mode === 'volcano') {
    buildMap(ctx, world);
    const z0 = mode === 'desert' ? 200 : 380;
    ctx.sun.target.position.set(0, 0, z0 + 60); ctx.scene.add(ctx.sun.target); ctx.sun.position.set(-60, 140, z0 - 40);
    const list = mode === 'desert'
      ? [['Cactoni', 8, z0 + 24, 0.3], ['Sharkwich', -14, z0 + 30, 0.7], ['LlamaDrama', 22, z0 + 44, -0.6], ['BurritoBandito', -4, z0 + 52, 0.2],
         ['Chonkadillo', -28, z0 + 46, 1.1], ['PharaohPigeon', 12, z0 + 70, -0.3, 'Gold'], ['Cactoni', -40, z0 + 70, 0.5]]
      : [['GummyGolem', 8, z0 + 24, 0.3], ['DiscoDino', -14, z0 + 32, 0.6], ['LavaLobster', 22, z0 + 42, -0.7], ['CosmicCapybara', -2, z0 + 56, 0.2],
         ['Bonkfather', -30, z0 + 50, 0.9], ['GummyGolem', 34, z0 + 66, -0.4, 'Diamond']];
    wild(ctx, list);
    ctx.camera.fov = 55; ctx.camera.updateProjectionMatrix();
    ctx.camera.position.set(-2, 14, z0 - 6); ctx.camera.lookAt(2, 2, z0 + 45);
    hud(ctx, {});
  }
}
