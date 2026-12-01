import * as THREE from 'three';
import { buildParts, P } from './prims.js';

export const RARITY = {
  Common: '#d2d2d2', Rare: '#50a0ff', Epic: '#b95fff', Legendary: '#ffbe28', Mythic: '#ff4678', Secret: '#ffffff',
};
const ORDER = ['Bonkus', 'PebblePete', 'SirQuackers', 'Snailcopter', 'NoodleMoo', 'Toastoad', 'Breadcat', 'WobblePug',
  'Cactoni', 'Sharkwich', 'BobbaTurtle', 'LlamaDrama', 'BurritoBandito', 'Camelamp', 'Chonkadillo', 'PharaohPigeon',
  'GummyGolem', 'DiscoDino', 'LavaLobster', 'ToasterPhoenix', 'CosmicCapybara', 'Bonkfather',
  'PancakePenguin', 'YetiSpaghetti', 'FrostieNarwhal', 'SnowglobeOwl', 'PolarPizzaBear', 'AuroraAxolotl', 'Popsiclezilla'];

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

function groundPlane(ctx, color, size = 600, y = 0, env = 1) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size, 1, 1),
    new THREE.MeshStandardMaterial({ color: new THREE.Color(color).convertSRGBToLinear(), roughness: 1, envMapIntensity: env }));
  m.rotation.x = -Math.PI / 2; m.position.y = y; m.receiveShadow = true;
  ctx.scene.add(m);
  return m;
}

// per-zone ground for the creature scenes. Snow is drawn a touch darker/bluer with less environment light and a
// lower exposure: flat white under the sun + env map blooms and washes out the white/pastel zone-4 creatures.
const ZONE_GROUND = {
  1: { color: '#7ccf5e' },
  2: { color: '#e9cf93' },
  3: { color: '#4a4052', fog: 0x5a4a6a, sky: ['#2b1d4a', '#8a6aa8'] },
  4: { color: '#c3d4ea', env: 0.45, exposure: 0.9 },
};
function zoneGround(ctx, zone) {
  const g = ZONE_GROUND[zone] || ZONE_GROUND[1];
  groundPlane(ctx, g.color, 600, 0, g.env ?? 1);
  if (g.fog) ctx.scene.fog = new THREE.Fog(g.fog, ctx.scene.fog ? ctx.scene.fog.near : 60, ctx.scene.fog ? ctx.scene.fog.far : 220);
  if (g.sky) for (const c of ctx.scene.children) {
    const u = c.isMesh && c.material && c.material.uniforms;
    if (u && u.top) { u.top.value.set(g.sky[0]); u.bot.value.set(g.sky[1]); }
  }
  if (g.exposure) ctx.scene.onBeforeRender = (renderer) => { renderer.toneMappingExposure = g.exposure; };
}

// ---------------------------------------------------------------- lineup
function lineup(ctx, params) {
  // ?zone=1..4 shows one zone in two rows; ?stage=2 shows the Mega forms
  const stage = params && params.get('stage') === '2' ? 2 : 1;
  const zone = params && params.get('zone') ? Number(params.get('zone')) : 0;
  const key = id => id + (stage === 2 ? '_Mega' : '');
  let ids = ORDER.filter(id => ctx.models[key(id)] && (!zone || ctx.models[id].meta.zone === zone));
  ctx.scene.fog = new THREE.Fog(0xcfe9ff, 90, 300);
  zoneGround(ctx, zone || 1);
  const perRow = zone ? Math.ceil(ids.length / 2) : 8;
  const rows = [];
  for (let i = 0; i < ids.length; i += perRow) rows.push(ids.slice(i, i + perRow));
  // bigger zones (Neon Volcano creatures are scaled up) get wider slots so the camera pulls back to fit them
  // (Mega meta.scale already includes the Mega growth, which the wider Mega base gap covers)
  const meanScale = ids.reduce((a, id) => a + (ctx.models[key(id)].meta.scale || 1), 0) / ids.length;
  const gap = (stage === 2 ? 10.5 : 8.6) * Math.max(1, meanScale / (stage === 2 ? 1.25 : 1));
  rows.forEach((row, ri) => {
    row.forEach((id, i) => {
      // back rows sit half a slot to the side so they show between the front-row creatures
      // (the camera looks toward +Z, so -x is screen right: flip so the roster reads left to right)
      const stagger = zone && ri % 2 === 1 && row.length === perRow ? gap / 2 : 0;
      const x = -((i - (row.length - 1) / 2) * gap + stagger);
      place(ctx, key(id), x, ri * (gap + 3), x * 0.02, { fs: 14, scale: ctx.models[key(id)].meta.scale });
    });
  });
  const depth = (rows.length - 1) * (gap + 3);
  const width = perRow * gap;
  ctx.camera.fov = 42; ctx.camera.updateProjectionMatrix();
  ctx.camera.position.set(0, 7 + width * 0.25, -width * 0.53 - 6);
  ctx.camera.lookAt(0, 3 * meanScale, depth * 0.5);
}

// one creature, close up
function hero(ctx, params) {
  const stage = params.get('stage') === '2' ? 2 : 1;
  const id = (params.get('id') || 'Bonkus') + (stage === 2 ? '_Mega' : '');
  ctx.scene.fog = new THREE.Fog(0xcfe9ff, 40, 160);
  zoneGround(ctx, (ctx.models[id].meta || {}).zone || 1);
  const yaw = params.get('yaw') ? Number(params.get('yaw')) * Math.PI / 180 : -0.35;
  const g = place(ctx, id, 0, 0, yaw, { tag: false, scale: (ctx.models[id].meta || {}).scale || 1 });
  const h = g.userData.height;
  ctx.camera.fov = 35; ctx.camera.updateProjectionMatrix();
  ctx.camera.position.set(-h * 0.7, h * 0.95, -h * 2.3);
  ctx.camera.lookAt(0, h * 0.5, 0);
  const m = ctx.models[id].meta;
  ctx.ui = `<div class="tag" style="left:50%;top:13%;transform:translate(-50%,0)">${tagHtml(m, 30)}</div>`;
}

// stage 1 next to its Mega form: ?id=Bonkus  (or ?ids=A,B,C for several pairs in a row)
function evo(ctx, params) {
  const ids = (params.get('ids') || params.get('id') || 'Bonkus').split(',').filter(id => ctx.models[id] && ctx.models[id + '_Mega']);
  const zone = ctx.models[ids[0]].meta.zone;
  ctx.scene.fog = new THREE.Fog(0xcfe9ff, 60, 220);
  zoneGround(ctx, zone);
  const pairW = 20, n = ids.length;
  let maxH = 0;
  ids.forEach((id, i) => {
    const cx = -((i - (n - 1) / 2) * pairW);          // screen left to right
    const a = place(ctx, id, cx + 4.6, 0, 0.25, { fs: n > 2 ? 15 : 20, scale: ctx.models[id].meta.scale });
    const b = place(ctx, id + '_Mega', cx - 5, 0, -0.25, { fs: n > 2 ? 15 : 20, scale: ctx.models[id + '_Mega'].meta.scale });
    maxH = Math.max(maxH, a.userData.height, b.userData.height);
    // arrow on the ground between the two forms
    const arrow = new THREE.Group();
    const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color('#ffd23c').convertSRGBToLinear(), emissive: new THREE.Color('#ff9a00'), emissiveIntensity: 0.35, roughness: 0.4 });
    const shaft = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.25, 0.55), mat); shaft.position.x = 0.35; arrow.add(shaft);
    const head = new THREE.Mesh(new THREE.ConeGeometry(0.75, 1.1, 3), mat); head.rotation.z = Math.PI / 2; head.rotation.y = 0; head.position.x = -0.75; arrow.add(head);
    arrow.position.set(cx - 0.2, 0.9, -2.4); arrow.castShadow = true;
    ctx.scene.add(arrow);
  });
  const width = n * pairW;
  ctx.camera.fov = 34; ctx.camera.updateProjectionMatrix();
  const dist = Math.max(width * 0.8, maxH * 3.2);
  ctx.camera.position.set(0, maxH * 0.9 + dist * 0.24, -dist);
  ctx.camera.lookAt(0, maxH * 0.62, 0);
}

const SCENES = { lineup, hero, evo, critters: (ctx, params) => import('./critters.js').then((m) => m.critterScene(ctx, params)) };

// plug-in scene modules (docs/SPEC_v4.md): a mode whose name starts with a key below is built by that module's
// buildScene(mode, ctx, params) export
const PLUGINS = { ranchup: './ranchup.js', decor: './ranchup.js', auction: './auction.js', station: './auction.js' };

export async function buildScene(mode, ctx, params) {
  if (mode in SCENES) return SCENES[mode](ctx, params);
  for (const [prefix, file] of Object.entries(PLUGINS)) {
    if (mode.startsWith(prefix)) return (await import(file)).buildScene(mode, ctx, params);
  }
  const mod = await import('./world.js');
  return mod.buildWorldScene(mode, ctx, params);
}

export { place, groundPlane, ORDER, buildParts, P };
