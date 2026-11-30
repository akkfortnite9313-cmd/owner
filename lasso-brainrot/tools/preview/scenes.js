import * as THREE from 'three';
import { buildParts, P } from './prims.js';

export const RARITY = {
  Common: '#d2d2d2', Rare: '#50a0ff', Epic: '#b95fff', Legendary: '#ffbe28', Mythic: '#ff4678', Secret: '#ffffff',
};
const ORDER = ['Bonkus', 'PebblePete', 'SirQuackers', 'NoodleMoo', 'Toastoad', 'WobblePug', 'Cactoni', 'Sharkwich',
  'LlamaDrama', 'BurritoBandito', 'Chonkadillo', 'PharaohPigeon', 'GummyGolem', 'DiscoDino', 'LavaLobster',
  'CosmicCapybara', 'Bonkfather'];

function money(n) {
  const u = ['', 'K', 'M', 'B'];
  let i = 0;
  while (n >= 1000 && i < u.length - 1) { n /= 1000; i++; }
  return '$' + (Math.round(n * 100) / 100) + u[i];
}

export function tagHtml(meta, size = 15, mutation = null) {
  const rc = RARITY[meta.rarity];
  const mult = mutation === 'Gold' ? 2 : mutation === 'Diamond' ? 4 : mutation === 'Rainbow' ? 8 : 1;
  const secret = meta.rarity === 'Secret' ? ';text-shadow:0 0 4px #f00,0 2px 0 #900,2px 0 0 #900,-2px 0 0 #900' : '';
  return (mutation ? `<div style="font-size:${size - 2}px;color:#ffc828">${mutation}</div>` : '') +
    `<div style="font-size:${size}px">${meta.name}</div>` +
    `<div style="font-size:${size - 3}px;color:${rc}${secret}">${meta.rarity}</div>` +
    `<div style="font-size:${size - 3}px;color:#62ff78">${money(meta.income * mult)}/s</div>`;
}

function place(ctx, id, x, z, yaw = 0, opts = {}) {
  const g = ctx.buildCreature(ctx.models, id, opts.scale || 1);
  g.position.set(x, g.userData.height / 2 + (opts.y || 0), z);
  g.rotation.y = yaw;
  ctx.scene.add(g);
  if (opts.tag !== false) ctx.tags.push({ obj: g, lift: g.userData.height / 2 + 0.5, html: tagHtml(ctx.models[id].meta, opts.fs || 15, opts.mutation) });
  return g;
}

function groundPlane(ctx, color, size = 600, y = 0) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size, 1, 1),
    new THREE.MeshStandardMaterial({ color: new THREE.Color(color).convertSRGBToLinear(), roughness: 1 }));
  m.rotation.x = -Math.PI / 2; m.position.y = y; m.receiveShadow = true;
  ctx.scene.add(m);
  return m;
}

// ---------------------------------------------------------------- lineup
function lineup(ctx) {
  ctx.scene.fog = new THREE.Fog(0xcfe9ff, 90, 260);
  groundPlane(ctx, '#7ccf5e');
  const rows = [ORDER.slice(0, 6), ORDER.slice(6, 12), ORDER.slice(12)];
  rows.forEach((row, ri) => {
    row.forEach((id, i) => {
      const x = (i - (row.length - 1) / 2) * 8.2;
      place(ctx, id, x, ri * 11, x * 0.02, { fs: 14, scale: ctx.models[id].meta.scale });
    });
  });
  ctx.camera.fov = 42; ctx.camera.updateProjectionMatrix();
  ctx.camera.position.set(0, 18, -30);
  ctx.camera.lookAt(0, 2.5, 11);
}

// one creature, close up
function hero(ctx, params) {
  const stage = params.get('stage') === '2' ? 2 : 1;
  const id = (params.get('id') || 'Bonkus') + (stage === 2 ? '_Mega' : '');
  ctx.scene.fog = new THREE.Fog(0xcfe9ff, 40, 160);
  groundPlane(ctx, '#7ccf5e');
  const yaw = params.get('yaw') ? Number(params.get('yaw')) * Math.PI / 180 : -0.35;
  const g = place(ctx, id, 0, 0, yaw, { tag: false, scale: (ctx.models[id].meta || {}).scale || 1 });
  const h = g.userData.height;
  ctx.camera.fov = 35; ctx.camera.updateProjectionMatrix();
  ctx.camera.position.set(-h * 0.7, h * 0.95, -h * 2.3);
  ctx.camera.lookAt(0, h * 0.5, 0);
  const m = ctx.models[id].meta;
  ctx.ui = `<div class="tag" style="left:50%;top:13%;transform:translate(-50%,0)">${tagHtml(m, 30)}</div>`;
}

const SCENES = { lineup, hero };

export async function buildScene(mode, ctx, params) {
  if (mode in SCENES) return SCENES[mode](ctx, params);
  const mod = await import('./world.js');
  return mod.buildWorldScene(mode, ctx, params);
}

export { place, groundPlane, ORDER, buildParts, P };
