// Preview of the ranch upgrades (docs/SPEC_v4.md section 3), built from tools/preview/ranch.json (same data as
// src/server/RanchData.luau, written by tools/design_ranch.py) the way src/server/RanchStyle.luau applies it.
//   mode=ranchup&fence=1..5&barn=1..5&pads=1..5&garden=1..5&paint=<paintId>&decor=<id,id,...|all>
//        [&plot=1..8] [&statue=<CreatureId>&mega=1] [&view=gate|barn|top|side|front] [&pets=0] [&hud=0]
//        [&lcam=x,y,z&llook=x,y,z  camera in plot-local coordinates]
//   mode=decor [&rows=2]: the 15 decoration items in a row with labels
import * as THREE from 'three';
import { buildMap, prop, mood, avatar, hud, textSprite, D2R } from './world.js';
import { tagHtml } from './scenes.js';

// same double conversion world.js uses for the lawn / podium / sign boxes (see the note in world.js)
const hexD = (h) => { const c = new THREE.Color(h); return [Math.round(c.r * 255), Math.round(c.g * 255), Math.round(c.b * 255)]; };
const toHex = (rgb) => '#' + rgb.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
const fromHex = (h) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));

// RanchStyle's shade rule: k < 1 darkens, k > 1 lightens toward white
function shade(c, k) {
  if (!k || Math.abs(k - 1) < 1e-6) return c.slice();
  if (k <= 1) return c.map(v => Math.round(v * k));
  const t = Math.min(1, k - 1);
  return c.map(v => Math.round(v + (255 - v) * t));
}

function hsv(h, s, v) {
  const i = Math.floor(h * 6), f = h * 6 - i, p = v * (1 - s), q = v * (1 - f * s), t = v * (1 - (1 - f) * s);
  const [r, g, b] = [[v, t, p], [q, v, p], [p, v, t], [p, q, v], [t, p, v], [v, p, q]][i % 6];
  return [r * 255, g * 255, b * 255];
}

// the paint colours of a plot (Classic = the farm colour + cream trim)
function paintOf(ranch, world, variant, id) {
  const p = ranch.paints.find(q => q.Id === id) || ranch.paints[0];
  if (p.Id === 'Classic' || !p.Main) return { id: 'Classic', main: fromHex(world.plotColors[variant]), trim: ranch.cream.slice() };
  return { id: p.Id, main: p.Main, trim: p.Trim, material: p.Material, trimNeon: p.TrimNeon, rainbow: p.Rainbow };
}

// a part is "small" (gets the Neon trim of Neon Night) when its largest face is at most 8 square studs
function smallPart(p) {
  const s = p.s.slice().sort((a, b) => b - a);
  return s[0] * s[1] <= 8;
}

// recoloured copy of a template's parts for this paint (RanchStyle.paintPart)
function painted(t, paint, hueAt) {
  return { fx: t.fx, parts: t.parts.map((p) => {
    const f = p.flags || 0;
    const role = f & 16 ? 1 : f & 32 ? 2 : 0;
    if (!role) return p;
    let c = role === 1 ? paint.main : paint.trim;
    if (paint.rainbow && hueAt) c = hsv(hueAt(p), role === 1 ? 0.62 : 0.25, 1);
    const q = { ...p, c: shade(c, p.k) };
    const keep = p.m === 'Glass' || p.m === 'Neon';
    if (role === 1 && paint.material && !keep) q.m = paint.material;
    if (role === 2 && paint.trimNeon && !keep && smallPart(p)) q.m = 'Neon';
    return q;
  }) };
}

const resolve = (name, fence, barn) => name.replace('{fence}', fence).replace('{barn}', barn);

// golden statue of a brainrot (RanchStyle: every part gold Metal, scaled to fit the pedestal)
function statue(ctx, ranch, id, mega) {
  const key = id + (mega ? '_Mega' : '');
  const d = ctx.models[key] || ctx.models[id];
  if (!d) return null;
  const meta = d.meta || {};
  const s = (meta.scale || 1);
  const size = d.size.map(v => v * s);
  const k = Math.min(ranch.statue.Height / size[1], ranch.statue.Width / Math.max(size[0], size[2]));
  const g = ctx.buildCreature(ctx.models, key, s * k);
  const gold = new THREE.MeshStandardMaterial({ color: new THREE.Color(255 / 255, 200 / 255, 60 / 255).convertSRGBToLinear(), metalness: 0.85, roughness: 0.3 });
  g.traverse((o) => {
    if (!o.isMesh) return;
    const tr = o.material.transparent ? o.material.opacity : 1;
    o.material = tr < 1 ? Object.assign(gold.clone(), { transparent: true, opacity: tr }) : gold;
  });
  g.userData.h = size[1] * k;
  return g;
}

function decorItem(ctx, ranch, did, parent, x, z, yaw, opts = {}) {
  const T = { templates: ranch.templates };
  const name = ranch.decor[did];
  const g = new THREE.Group();
  g.position.set(x, opts.y ?? 0.6, z); g.rotation.y = yaw * D2R;
  parent.add(g);
  prop(ctx, T, name, 0, 0, 0, 0, 1, g);
  for (const e of ranch.decorParts[did] || []) prop(ctx, T, e[0], e[1], e[2], e[3], e[4], e[5], g);
  if (did === 'Statue') {
    const st = statue(ctx, ranch, opts.statue || 'Bonkus', opts.mega);
    if (st) {
      st.position.set(0, ranch.statue.Top + st.userData.h / 2, 0); st.rotation.y = Math.PI;   // models face -Z
      g.add(st);
    } else {
      // empty pedestal: RanchStyle floats a "?" above it (BillboardGui)
      const q = new THREE.Sprite(new THREE.SpriteMaterial({ map: textSprite('?', 128, 128, null, '#ffd650', 110), transparent: true }));
      q.position.set(0, ranch.statue.Top + 1.6, 0); q.scale.set(2.4, 2.4, 1); g.add(q);
    }
  }
  return g;
}

function decorScene(ctx, ranch, params) {
  mood(ctx, { fog: [0xcfe6ff, 120, 400] });
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshStandardMaterial({ color: new THREE.Color('#7ccf5e').convertSRGBToLinear(), roughness: 1 }));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; ctx.scene.add(ground);
  const ids = Object.keys(ranch.decor);
  const rows = Number(params.get('rows') || 1);
  const per = Math.ceil(ids.length / rows);
  const gap = rows > 1 ? 7.5 : 6.2;
  const root = new THREE.Group(); ctx.scene.add(root);
  ids.forEach((did, i) => {
    const r = Math.floor(i / per), c = i % per;
    const n = Math.min(per, ids.length - r * per);
    const x = -((c - (n - 1) / 2) * gap);   // camera looks +Z: -x is screen right
    const z = r * 10;
    const g = decorItem(ctx, ranch, did, root, x, z, 180, { y: 0, statue: params.get('statue') || 'Bonkus', mega: params.get('mega') === '1' });
    const lift = { Lantern: 7.2, CrystalTree: 7.4, Arcade: 6.2, UFO: 6.6, DiscoBall: 5.6, Trophy: 6.0, Statue: 7.0 }[did] || 4.4;
    const anchor = new THREE.Object3D(); anchor.position.set(0, lift, 0); g.add(anchor);
    ctx.tags.push({ obj: anchor, lift: 0, html: `<div style="font-size:${rows > 1 ? 16 : 13}px">${did}</div>` });
  });
  ctx.sun.position.set(-40, 120, -80); ctx.sun.target.position.set(0, 0, 0); ctx.scene.add(ctx.sun.target);
  // frame the whole row: the horizontal half-angle of a 34 deg (vertical) camera at 16:9 is about 28 deg
  const width = per * gap;
  const dist = (width / 2 + 4) / Math.tan(26 * D2R);
  ctx.camera.fov = 34; ctx.camera.updateProjectionMatrix();
  const zc = (rows - 1) * 5;
  const up = rows > 1 ? 0.62 : 0.3;
  ctx.camera.position.set(0, 2 + dist * up, zc - dist * (rows > 1 ? 0.78 : 0.82));
  ctx.camera.lookAt(0, 1.5, zc + (rows > 1 ? 1 : 0));
}

async function ranchScene(ctx, world, ranch, params) {
  const lv = (k) => Math.max(1, Math.min(5, Number(params.get(k) || 1)));
  const L = { fence: lv('fence'), barn: lv('barn'), pads: lv('pads'), garden: lv('garden') };
  const plotIdx = Math.max(0, Math.min(7, Number(params.get('plot') || 1) - 1));
  const pd = world.plots[plotIdx];
  const variant = pd.variant;
  const fenceStyle = ranch.fenceStyle[variant], barnStyle = ranch.barnStyle[variant], side = ranch.barnSide[variant];
  const paint = paintOf(ranch, world, variant, params.get('paint') || 'Classic');

  // RanchStyle hides the default fence / barn props of an owned plot (and barn-roof riders once the barn is upgraded)
  const props = world.plotProps[variant];
  const barnDef = props.find(p => p[0].startsWith('farmbarn'));
  world.plotProps[variant] = props.filter((p) => {
    if (p[0].startsWith('picket') || p[0].startsWith('farmbarn')) return false;
    if (L.barn >= 2 && barnDef && p[2] > 4 && Math.abs(p[1] - barnDef[1]) < 9 && p[3] < -25 && p[3] > -38) return false;
    return true;
  });

  ctx.scene.fog = new THREE.Fog(0xcfe6ff, 160, 620);
  const plotPoint = (lx, ly, lz) => new THREE.Vector3(lx, ly, lz).applyAxisAngle(new THREE.Vector3(0, 1, 0), pd.yaw * D2R).add(new THREE.Vector3(pd.x, 0, pd.z));
  const sunAt = plotPoint(0, 0, 0);
  ctx.sun.position.set(sunAt.x + 40, 140, sunAt.z + 60); ctx.sun.target.position.copy(sunAt); ctx.scene.add(ctx.sun.target);
  Object.assign(ctx.sun.shadow.camera, { left: -110, right: 110, top: 110, bottom: -110 });
  ctx.sun.shadow.camera.updateProjectionMatrix();
  const owner = params.get('owner') || ('Your Ranch' + (Object.values(L).reduce((a, v) => a + v - 1, 1) > 1 ? '  ⭐' + Object.values(L).reduce((a, v) => a + v - 1, 1) : ''));
  const plotsOut = buildMap(ctx, world, { owner: plotIdx === 0 ? owner : undefined });
  const po = plotsOut[plotIdx];
  const g = po.group;

  // lawn, podiums, pad glow, sign frame: restyle the meshes plots() made
  const lawn = ranch.lawn[L.garden];
  const pl = ranch.padLevels[L.pads - 1];
  let padN = 0;
  for (const m of g.children) {
    const gp = m.geometry && m.geometry.parameters;
    if (!gp) continue;
    if (m.geometry.type === 'BoxGeometry' && gp.width === 50 && gp.depth === 50) {
      m.material = (await import('./prims.js')).material(hexD(toHex(lawn)), 'Grass', 0);
    } else if (m.geometry.type === 'CylinderGeometry' && Math.abs(gp.radiusTop - 2.8) < 1e-6) {
      m.material = (await import('./prims.js')).material(hexD(toHex(pl.Podium)), pl.Material, 0);
    } else if (m.geometry.type === 'CylinderGeometry' && Math.abs(gp.radiusTop - 2.4) < 1e-6) {
      padN++;
      const unlocked = padN <= (plotIdx === 0 ? 12 : 6);
      if (unlocked) {
        const c = L.pads === 5 ? hsv((padN * 0.13) % 1, 0.55, 1) : pl.Glow;
        m.material = (await import('./prims.js')).material(hexD(toHex(c)), 'Neon', 0.25);
      }
    } else if (m.geometry.type === 'BoxGeometry' && ((Math.abs(gp.width - 19.8) < 1e-6 && Math.abs(gp.height - 4.4) < 1e-6) || (Math.abs(gp.width - 21) < 1e-6 && Math.abs(gp.height - 0.6) < 1e-6))) {
      m.material = (await import('./prims.js')).material(hexD(toHex(paint.main)), 'WoodPlanks', 0);
    }
  }

  // the upgrade pieces, in plot-local space (the group carries the plot CFrame)
  const up = new THREE.Group(); g.add(up);
  const hueAt = (x, z) => (p) => ((x + (p.p[0] || 0) + z * 0.6) / 70 % 1 + 1) % 1;
  const T = {};
  let uid = 0;
  const place = (e, mirror) => {
    const name = resolve(e[0], fenceStyle, barnStyle);
    const x = mirror ? -e[1] : e[1], yaw = mirror ? -e[4] : e[4];
    // a unique key per placement: world.js prop() caches parts by template name, and Rainbow colours differ per piece
    const key = `${name}@${paint.id}@${uid++}`;
    T[key] = painted(ranch.templates[name], paint, paint.rainbow ? hueAt(x, e[3]) : null);
    prop(ctx, { templates: T }, key, x, e[2], e[3], yaw, e[5], up);
  };
  for (const e of ranch.fence[L.fence]) place(e, false);
  for (const e of ranch.barn[L.barn]) place(e, side > 0);
  for (const e of ranch.garden[L.garden]) place(e, false);
  for (const e of ranch.pads[L.pads]) place(e, false);

  // decor in the unlocked slots
  const dp = params.get('decor');
  const ids = !dp ? [] : dp === 'all' ? Object.keys(ranch.decor) : dp.split(',').filter(Boolean);
  const nSlots = params.get('slots') ? Number(params.get('slots')) : 10;
  ids.slice(0, Math.min(nSlots, ranch.slots.length)).forEach((did, i) => {
    if (!ranch.decor[did]) return;
    const [x, z, yaw] = ranch.slots[i];
    decorItem(ctx, ranch, did, up, x, z, yaw, { statue: params.get('statue') || 'Bonkus', mega: params.get('mega') === '1' });
  });
  if (params.get('slotmarks') === '1') {
    for (const [x, z, yaw] of ranch.slots) {
      const back = z < -15;
      const m = new THREE.Mesh(new THREE.BoxGeometry(back ? 8 : 5, 0.05, back ? 6 : 5), new THREE.MeshBasicMaterial({ color: 0xff00ff, transparent: true, opacity: 0.35 }));
      m.position.set(x, 0.65, z); m.rotation.y = back ? 0 : yaw * D2R; up.add(m);
    }
  }

  // brainrots on the pads (as mode=ranch)
  if (params.get('pets') !== '0' && plotIdx === 0) {
    const mine = ['Bonkus', 'PebblePete', 'SirQuackers', 'NoodleMoo', 'Toastoad', 'WobblePug', 'Cactoni', 'Sharkwich', 'LlamaDrama', 'BurritoBandito', 'Chonkadillo', 'PharaohPigeon'];
    mine.forEach((id, k) => {
      if (!ctx.models[id]) return;
      const [x, y, z] = po.pads[k];
      const c = ctx.buildCreature(ctx.models, id, ctx.models[id].meta.scale);
      c.position.set(x, y + c.userData.height / 2, z); c.rotation.y = po.yaw + Math.PI; ctx.scene.add(c);
      if (params.get('tags') === '1') ctx.tags.push({ obj: c, lift: c.userData.height / 2 + 0.4, html: tagHtml(ctx.models[id].meta, 12) });
    });
  }

  const me = plotPoint(-3, 0, 33);
  avatar(ctx, me.x, me.z, pd.yaw * D2R - 0.25);
  ctx.camera.fov = 50; ctx.camera.updateProjectionMatrix();
  const views = {
    gate: [[-16, 27, 60], [0, 0, -8]],
    barn: [[side > 0 ? 2 : -2, 16, 2], [side > 0 ? 14 : -14, 8, -32]],
    top: [[0, 95, 18], [0, 0, -4]],
    side: [[side > 0 ? -52 : 52, 22, 6], [0, 2, -6]],
    front: [[0, 9, 40], [0, 3, 6]],
    back: [[0, 30, -70], [0, 4, -20]],
  };
  let [cam, look] = views[params.get('view') || 'gate'] || views.gate;
  if (params.get('lcam')) { cam = params.get('lcam').split(',').map(Number); look = (params.get('llook') || '0,0,0').split(',').map(Number); }
  ctx.camera.position.copy(plotPoint(...cam)); ctx.camera.lookAt(plotPoint(...look));
  if (params.get('hud') !== '0') hud(ctx, { cash: '$48.2K', income: '$612' });
  else ctx.ui = '';
  if (params.get('label') !== '0') {
    ctx.ui = (ctx.ui || '') + `<div style="position:absolute;left:10px;bottom:8px;color:#fff;font:600 15px Arial;text-shadow:0 1px 3px #000">` +
      `fence ${L.fence} · barn ${L.barn} · pads ${L.pads} · garden ${L.garden} · paint ${paint.id} · plot ${plotIdx + 1} (${variant})${ids.length ? ' · decor ' + ids.length : ''}</div>`;
  }
}

export async function buildScene(mode, ctx, params) {
  const ranch = await (await fetch('./ranch.json')).json();
  if (mode.startsWith('decor')) return decorScene(ctx, ranch, params);
  const world = await (await fetch('./world.json')).json();
  return ranchScene(ctx, world, ranch, params);
}
