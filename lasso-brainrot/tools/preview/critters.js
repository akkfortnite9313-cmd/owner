// Ambient critters in the preview: same part data as the game (tools/critters.py -> critters.json), built with the
// same primitive builder as the brainrots (prims.js).
//   critterScene(ctx, params)  'critters' mode: every critter big in a line-up (?scale=3, ?pose=0 for the rest pose,
//                              ?only=Tumbleweed,Duck for a close-up of a few)
//   addCritters(ctx, world)    scatters posed critters at world.json "life" markers (robust to a missing list)
import * as THREE from 'three';
import { buildParts } from './prims.js';

const D2R = Math.PI / 180;
const FLAG_GLOW = 4, FLAG_SHADOW = 8, FLAG_DROP = 16, FLAG_DISC = 32;

// loaded once at import time, so addCritters() can be called synchronously by world.js
let DATA = null;
try {
  const res = await fetch('./critters.json');
  if (res.ok) DATA = await res.json();
} catch (e) { DATA = null; }

export function critterData() { return DATA; }

// A pose: joint name -> angle (radians), plus a few whole-body extras the client also uses.
const POSES = {
  ButterflyPink: { WingL: 0.7, WingR: 0.7 }, ButterflyBlue: { WingL: 0.35, WingR: 0.35 }, ButterflyLemon: { WingL: 1.0, WingR: 1.0 },
  Bee: { WingL: 0.5, WingR: 0.5 },
  BirdBlue: { WingL: 0.35, WingR: 0.35 }, BirdRed: { WingL: -0.25, WingR: -0.25 }, BirdYellow: { WingL: 0.6, WingR: 0.6 },
  Chicken: { LegL: 0.3, LegR: -0.3 }, Chick: { WingL: 0.5, WingR: 0.5, LegL: -0.3, LegR: 0.3 },
  Duck: {}, Duckling: {},
  FishKoi: { Tail: 0.4, pitch: 0.35 }, FishBlue: { Tail: -0.4, pitch: -0.25 },
  BunnyWhite: { EarL: 0.2, EarR: 0.05 }, BunnyBrown: { EarL: 0.4, EarR: 0.4, pitch: 0.2 },
  Firefly: { WingL: 0.5, WingR: 0.5 },
  LizardGreen: { Tail: 0.4 }, LizardSand: { Tail: -0.5 },
  Penguin: { WingL: 0.5, WingR: 0.5 },
  Snowbird: { WingL: 0.0, WingR: 0.0 }, Robin: { WingL: 0.9, WingR: 0.9 },
  SnowPuff: {},
};

// Builds one critter as a THREE.Group whose origin is the critter pivot (as in the game).
// opts: { pose: {joint: angle}, scale, drops: false (hide splash fx), shadow: true,
//         shadowY: local y of the blob shadow (the game keeps it on the ground under a centred critter, e.g. the tumbleweed) }
export function buildCritter(name, opts = {}) {
  const d = DATA && DATA.models[name];
  const root = new THREE.Group();
  if (!d) return root;
  const s = opts.scale || 1;
  const pose = opts.pose || {};
  const groups = [root];
  d.joints.forEach((j) => {
    const g = new THREE.Group();
    g.position.set(j.p[0] * s, j.p[1] * s, j.p[2] * s);
    const a = (pose[j.name] || 0) * j.sign;
    if (j.axis === 'X') g.rotation.x = a; else if (j.axis === 'Y') g.rotation.y = a; else g.rotation.z = a;
    root.add(g);
    groups.push(g);
  });
  const buckets = groups.map(() => []);
  for (const p of d.parts) {
    if (p.fl & (FLAG_DROP | FLAG_DISC)) continue; // splash fx stay hidden inside the body until the client uses them
    if ((p.fl & FLAG_SHADOW) && opts.shadow === false) continue;
    const j = p.j || 0;
    const piv = j ? d.joints[j - 1].p : [0, 0, 0];
    const py = (p.fl & FLAG_SHADOW) && opts.shadowY !== undefined ? opts.shadowY / s : p.p[1];
    buckets[j].push({ ...p, p: [p.p[0] - piv[0], py - piv[1], p.p[2] - piv[2]] });
  }
  buckets.forEach((parts, i) => { if (parts.length) groups[i].add(buildParts(parts, s)); });
  root.userData.size = d.size.map((v) => v * s);
  return root;
}

// ------------------------------------------------------------------------------------------ line-up scene
const ORDER = ['ButterflyPink', 'ButterflyBlue', 'ButterflyLemon', 'Bee', 'Firefly', 'BirdBlue', 'BirdRed', 'BirdYellow',
  'Chicken', 'Chick', 'Duck', 'Duckling', 'FishKoi', 'FishBlue', 'BunnyWhite', 'BunnyBrown',
  'LeafGreen', 'LeafOrange', 'Blossom', 'Tumbleweed', 'LizardGreen', 'LizardSand', 'LavaBubble', 'Ember',
  'Penguin', 'Snowbird', 'Robin', 'SnowPuff'];
// critters whose pivot is the body centre: lift them so they float above the line-up ground
const CENTRED = new Set(['ButterflyPink', 'ButterflyBlue', 'ButterflyLemon', 'Bee', 'Firefly', 'BirdBlue', 'BirdRed',
  'BirdYellow', 'FishKoi', 'FishBlue', 'LeafGreen', 'LeafOrange', 'Blossom', 'Tumbleweed', 'LavaBubble', 'Ember', 'SnowPuff']);

// ?demo=1: a little farmyard built from fake life markers through addCritters(), seen from the player's height
// (with a 2 x 5 x 1 block as a Roblox character for scale)
const DEMO_LIFE = [
  ['Ducks', -6, 0.02, 10, 4, 3], ['Fish', -6, 0.02, 10, 4, 2], ['Fireflies', -6, 2, 10, 6, 3],
  ['Chickens', 6, 0, 4, 4, 3], ['Bunnies', -2, 0, -2, 4, 2], ['Butterflies', 3, 2, -4, 5, 3], ['Bees', 9, 2, 12, 4, 3],
  ['Birds', 0, 16, 20, 14, 3], ['Leaves', 10, 6, 20, 4, 3], ['Lizards', -12, 0, 2, 4, 2], ['Penguins', 14, 0, 2, 4, 2],
  ['Snowbirds', -10, 0, -6, 3, 2], ['SnowPuffs', 16, 5, 12, 3, 2], ['Tumbleweed', -14, 0, 14, 4, 1],
  ['LavaBubbles', 18, 0.05, 22, 3, 2], ['Embers', 18, 0.5, 22, 3, 3], ['Bogus', 0, 0, 0, 3, 3], ['Chickens', 1, 2],
];

function demoScene(ctx) {
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 400),
    new THREE.MeshStandardMaterial({ color: new THREE.Color('#7ccf5e').convertSRGBToLinear(), roughness: 1 }));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true;
  ctx.scene.add(ground);
  const pond = new THREE.Mesh(new THREE.CircleGeometry(5, 40),
    new THREE.MeshStandardMaterial({ color: new THREE.Color('#3aa7e8').convertSRGBToLinear(), roughness: 0.15, transparent: true, opacity: 0.85 }));
  pond.rotation.x = -Math.PI / 2; pond.position.set(-6, 0.01, 10); ctx.scene.add(pond);
  const lava = new THREE.Mesh(new THREE.CircleGeometry(3.5, 32),
    new THREE.MeshStandardMaterial({ color: new THREE.Color('#ff5a1a').convertSRGBToLinear(), emissive: new THREE.Color('#ff3a00'), emissiveIntensity: 1.2 }));
  lava.rotation.x = -Math.PI / 2; lava.position.set(18, 0.04, 22); ctx.scene.add(lava);
  const hero = new THREE.Mesh(new THREE.BoxGeometry(2, 5, 1),
    new THREE.MeshStandardMaterial({ color: new THREE.Color('#2f6fe0').convertSRGBToLinear() }));
  hero.position.set(-7, 2.5, -7); hero.castShadow = true; ctx.scene.add(hero);
  ctx.tags.push({ obj: hero, lift: 3, html: '<div style="font-size:13px">player (5 studs)</div>' });
  const g = addCritters(ctx, { life: DEMO_LIFE });
  ctx.ui = `<div class="tag" style="left:50%;top:5%;transform:translate(-50%,0);font-size:20px">addCritters demo: ${g.children.length} critters from ${DEMO_LIFE.length} markers (2 invalid)</div>`;
  ctx.scene.fog = new THREE.Fog(0xcfe9ff, 60, 200);
  ctx.camera.fov = 50; ctx.camera.updateProjectionMatrix();
  ctx.camera.position.set(-4, 9, -22);
  ctx.camera.lookAt(2, 1.5, 8);
}

export function critterScene(ctx, params) {
  if (params.get('demo') === '1') return demoScene(ctx);
  const S = Number(params.get('scale') || 4);
  const posed = params.get('pose') !== '0';
  const only = (params.get('only') || '').split(',').filter(Boolean);
  const names = ORDER.filter((n) => DATA && DATA.models[n] && (!only.length || only.includes(n)));
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(800, 800),
    new THREE.MeshStandardMaterial({ color: new THREE.Color('#7ccf5e').convertSRGBToLinear(), roughness: 1 }));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true;
  ctx.scene.add(ground);
  ctx.scene.fog = new THREE.Fog(0xcfe9ff, 120, 400);
  const perRow = Math.min(7, names.length), gapX = 3.3 * S, gapZ = 3.6 * S;
  const rows = Math.ceil(names.length / perRow);
  names.forEach((n, i) => {
    const r = Math.floor(i / perRow), k = i % perRow;
    const inRow = Math.min(perRow, names.length - r * perRow);
    const d = DATA.models[n];
    const lift = CENTRED.has(n) ? d.size[1] * S / 2 + 0.6 * S : 0;
    const g = buildCritter(n, { scale: S, pose: posed ? POSES[n] : {}, shadowY: -lift + 0.03 * S });
    const size = g.userData.size || [1, 1, 1];
    g.position.set(-((k - (inRow - 1) / 2) * gapX), lift, r * gapZ);
    g.rotation.y = 0.45;
    if (posed && POSES[n] && POSES[n].pitch) g.rotation.x = POSES[n].pitch;
    ctx.scene.add(g);
    ctx.tags.push({ obj: g, lift: (CENTRED.has(n) ? size[1] / 2 : size[1]) + 0.35 * S, html: `<div style="font-size:15px">${n}</div>` });
  });
  const width = perRow * gapX, depth = (rows - 1) * gapZ;
  ctx.camera.fov = 36; ctx.camera.updateProjectionMatrix();
  ctx.camera.position.set(0, width * 0.62, -width * 0.66);
  ctx.camera.lookAt(0, 0, depth * 0.48);
  ctx.sun.shadow.camera.left = -width; ctx.sun.shadow.camera.right = width;
  ctx.sun.shadow.camera.top = width; ctx.sun.shadow.camera.bottom = -width;
  ctx.sun.shadow.camera.updateProjectionMatrix();
}

// ------------------------------------------------------------------------------------------ world scatter
function rng(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

function markerList(world) {
  const raw = (world && (world.life || world.Life)) || [];
  const out = [];
  for (const m of raw) {
    let o = null;
    if (Array.isArray(m) && m.length >= 6) o = { kind: m[0], x: +m[1], y: +m[2], z: +m[3], radius: +m[4], count: +m[5] };
    else if (m && typeof m === 'object') o = { kind: m.kind || m.Kind, x: +(m.x ?? m.X), y: +(m.y ?? m.Y ?? 0), z: +(m.z ?? m.Z), radius: +(m.radius ?? m.Radius ?? 6), count: +(m.count ?? m.Count ?? 1) };
    if (o && typeof o.kind === 'string' && [o.x, o.y, o.z].every(Number.isFinite)) {
      o.radius = Number.isFinite(o.radius) && o.radius > 0 ? o.radius : 6;
      o.count = Number.isFinite(o.count) ? Math.max(0, Math.min(12, Math.round(o.count))) : 1;
      out.push(o);
    }
  }
  return out;
}

// One posed critter per marker slot, laid out the way the client animates them (snapshot of a moment).
export function addCritters(ctx, world, opts = {}) {
  const group = new THREE.Group();
  group.name = 'critters';
  if (!DATA || !ctx || !ctx.scene) return group;
  const markers = markerList(world);
  const S = opts.scale || 1;
  markers.forEach((m, mi) => {
    const names = DATA.kinds[m.kind];
    if (!names || !names.length) return;
    const rnd = rng(1000 + mi * 7919);
    const disc = (f) => { const a = rnd() * Math.PI * 2, r = Math.sqrt(rnd()) * m.radius * f; return [m.x + Math.cos(a) * r, m.z + Math.sin(a) * r]; };
    const flockA = rnd() * Math.PI * 2;
    let prev = null;
    for (let i = 0; i < m.count; i++) {
      const name = names[i % names.length];
      let [x, z] = disc(0.75);
      let y = m.y, yaw = rnd() * Math.PI * 2, pitch = 0, roll = 0;
      const pose = { ...(POSES[name] || {}) };
      switch (m.kind) {
        case 'Birds': {
          const a = flockA - i * 0.16, R = m.radius * 0.6 + (i % 3) * 3;
          x = m.x + R * Math.cos(a); z = m.z + R * Math.sin(a); y = m.y + (rnd() - 0.5) * 4;
          yaw = Math.atan2(R * Math.sin(a), -R * Math.cos(a)); roll = -0.3;
          pose.WingL = pose.WingR = (i % 2) ? 0.5 : -0.2; break;
        }
        case 'Butterflies': case 'Bees': case 'Fireflies': y = m.y + (rnd() - 0.3) * 0.8; break;
        case 'Ducks': {
          // preview only: the preview draws pond / brook water flush at y ~ 0 while the game's water (and the marker)
          // sit at y -0.6, so float the ducks on the preview water plane; the gap follows the body lengths like in game
          y = Math.max(m.y, 0);
          const len = (n) => (DATA.models[n] ? DATA.models[n].size[2] : 1);
          if (prev && i > 0) {
            const gap = len(prev.name) * 0.5 + len(name) * 0.5 + 0.15;
            x = prev.x + Math.sin(prev.yaw) * gap; z = prev.z + Math.cos(prev.yaw) * gap; yaw = prev.yaw;
          } else [x, z] = disc(0.5);
          break;
        }
        case 'Fish': y = m.y + 0.9 + rnd() * 0.8; pitch = (rnd() - 0.5) * 1.2; pose.Tail = 0.5; break;
        case 'Leaves': y = m.y * (0.2 + rnd() * 0.8); roll = (rnd() - 0.5) * 1.2; [x, z] = disc(0.9); break;
        case 'Tumbleweed': y = m.y + 1.3 + rnd() * 1.4; [x, z] = disc(0.9); break;
        case 'LavaBubbles': y = m.y - 0.15; break;
        case 'Embers': y = m.y + 1 + rnd() * 8; [x, z] = disc(0.9); break;
        case 'SnowPuffs': y = m.y * (0.3 + rnd() * 0.6); break;
        case 'Penguins': if (i % 3 === 2) { pitch = -1.45; y = m.y + 0.5; pose.WingL = pose.WingR = 0.7; } break;
        default: break;
      }
      const g = buildCritter(name, { scale: S, pose, shadowY: m.kind === 'Tumbleweed' ? (m.y - y) / S + 0.03 : undefined });
      g.position.set(x, y, z);
      g.rotation.order = 'YXZ';
      g.rotation.set(pitch, yaw, roll);
      group.add(g);
      prev = { x, z, yaw, name };
    }
  });
  ctx.scene.add(group);
  return group;
}
