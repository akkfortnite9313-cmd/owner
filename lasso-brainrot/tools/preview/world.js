// Preview of the map, built from tools/preview/world.json (same data as src/server/WorldData.luau)
// plus the functional pieces from WorldBuilder.luau (arches, gates, signpost; plot lawns/pads/signs follow the
// plot list in world.json the same way WorldBuilder builds them).
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { buildParts, material, P } from './prims.js';
import { place, tagHtml, RARITY } from './scenes.js';

const D2R = Math.PI / 180;
// NOTE: THREE.Color(h) already linearises '#rrggbb' and prims.material() linearises again, so colours given through
// hex() come out darker and more saturated than the raw value. The world scenes are tuned around that: it stands in
// for Roblox's textured terrain/part materials, which also read darker than their flat colour.
const hex = (h) => { const c = new THREE.Color(h); return [Math.round(c.r * 255), Math.round(c.g * 255), Math.round(c.b * 255)]; };

const ZONE_NAMES = ['Meme Meadow', 'Desert of Drip  -  Power 10', 'Neon Volcano  -  Power 25', 'Frosty Peaks  -  Power 45'];
const ZONE_COLS = ['#5aaa46', '#d79646', '#963cc8', '#5fafe6'];
const SIGN_NAMES = ['Meme Meadow', 'Desert of Drip', 'Neon Volcano', 'Frosty Peaks'];

// Terrain look in the preview. Roblox terrain materials carry their own texture and shading, so the flat colours
// read much brighter here: white snow under the sun + the room environment map went past the bloom threshold and
// washed the whole frame out. The preview therefore draws snowy ground a touch darker/bluer and with less
// environment light (the game data is unchanged).
// color: the colour as displayed (sRGB, used as is); without one the game colour goes through hex() like before.
const PREVIEW_TERRAIN = {
  Snow: { color: '#cad9ee', env: 0.5 },
  Glacier: { color: '#7fb0de', env: 0.6, rough: 0.5 },
  Ice: { color: '#6aa6dc', env: 0.6, rough: 0.3 },
  Rock: { color: '#9cadd2', env: 0.7 }, // icy lavender-blue (game '#aebfe3')
};
const terrainMats = {};
let waterColor = '#3fbcff';
function terrainMaterial(matName, tc) {
  if (matName === 'CrackedLava') return material(hex(tc[matName] || '#ff7a1a'), 'Neon', 0);
  if (matName === 'Water') {
    if (!terrainMats.Water) {
      terrainMats.Water = new THREE.MeshStandardMaterial({ color: new THREE.Color(waterColor).convertSRGBToLinear(),
        roughness: 0.3, metalness: 0.05, transparent: true, opacity: 0.9, envMapIntensity: 0.9 });
      // rough enough that a brook seen at a grazing angle (overview) does not flare into a white streak in the bloom
    }
    return terrainMats.Water;
  }
  if (terrainMats[matName]) return terrainMats[matName];
  const o = PREVIEW_TERRAIN[matName] || {};
  const rgb = o.color ? [1, 3, 5].map(i => parseInt(o.color.slice(i, i + 2), 16)) : hex(tc[matName] || '#888888');
  const color = new THREE.Color(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255).convertSRGBToLinear();
  const m = new THREE.MeshStandardMaterial({ color, roughness: o.rough || 0.95, metalness: 0, envMapIntensity: o.env ?? 1 });
  terrainMats[matName] = m;
  return m;
}

// Snow-white props (drifts, caps, snowmen, igloo) are the brightest things in a winter frame: draw them with less
// environment light so they keep their shape instead of blooming. Copies, because prims caches materials per colour
// and the creatures share that cache.
const softened = new Map();
function softenWhites(group, env) {
  group.traverse((o) => {
    const mat = o.material;
    if (!o.isMesh || !mat || Array.isArray(mat) || mat.map || !mat.color) return;
    if (mat.emissive && mat.emissive.r + mat.emissive.g + mat.emissive.b > 0) return; // neon glows on purpose
    const c = mat.color;
    if (c.r + c.g + c.b < 2.2) return; // linear: only near-white
    let m = softened.get(mat);
    if (!m) { m = mat.clone(); m.envMapIntensity = env; m.color.multiplyScalar(0.86); softened.set(mat, m); }
    o.material = m;
  });
}

// Scene mood: sky gradient, hemisphere fill, sun, fog and exposure. The sky mesh and the hemisphere light are made in
// index.html; the exposure is set through scene.onBeforeRender (it runs before the composer's OutputPass reads it).
function mood(ctx, o) {
  for (const c of ctx.scene.children) {
    if (c.isHemisphereLight) {
      if (o.hemi !== undefined) c.intensity = o.hemi;
      if (o.hemiSky) c.color.set(o.hemiSky);
      if (o.hemiGround) c.groundColor.set(o.hemiGround);
    } else if (c.isMesh && c.material && c.material.uniforms && c.material.uniforms.top) {
      if (o.skyTop) c.material.uniforms.top.value.set(o.skyTop);
      if (o.skyBot) c.material.uniforms.bot.value.set(o.skyBot);
    }
  }
  if (o.sun !== undefined) ctx.sun.intensity = o.sun;
  if (o.sunColor) ctx.sun.color.set(o.sunColor);
  if (o.fog) ctx.scene.fog = new THREE.Fog(o.fog[0], o.fog[1], o.fog[2]);
  if (o.exposure !== undefined) ctx.scene.onBeforeRender = (renderer) => { renderer.toneMappingExposure = o.exposure; };
}

// consecutive small balls of one material that overlap their neighbour, starting at index i
function ballChain(ops, i) {
  const out = [ops[i]];
  const small = (o) => o && o[0] === 'ball' && o[4] <= 8;
  if (!small(ops[i])) return out;
  for (let j = i + 1; small(ops[j]) && ops[j][5] === ops[i][5]; j++) {
    const a = ops[j - 1], b = ops[j];
    if (Math.hypot(a[1] - b[1], a[2] - b[2], a[3] - b[3]) > 1.5 * Math.max(a[4], b[4])) break;
    out.push(b);
  }
  return out;
}

// a flat terrain layer drawn over the floor: a copy of the material pushed toward the camera in depth, so stacked
// layers (lanes under the square, water over the sand) keep their order without lifting them visibly
const layerMats = new Map();
function layerMaterial(mat, rank) {
  const key = mat.uuid + ':' + rank;
  if (layerMats.has(key)) return layerMats.get(key);
  const m = mat.clone();
  // each level also steepens the slope factor: coplanar layers seen at a grazing angle stay apart
  m.polygonOffset = true; m.polygonOffsetFactor = -1 - 0.5 * rank; m.polygonOffsetUnits = -6 * (rank + 1);
  layerMats.set(key, m);
  return m;
}

// Draw order of the flat terrain layers, as the game paints them: a layer gets one level above every earlier layer of
// another material that it really overlaps (shapes as capsules: discs, lane polylines, blocks along their long side),
// and the same level as an overlapping earlier layer of its own material. Overlaps are rare, so the levels stay small
// (a shared polygon offset per level; one level per op made far-away water draw over the hills).
function segDist(a, b) {
  // distance between segments a = [x1, z1, x2, z2] and b
  const d = (px, pz, s) => {
    const dx = s[2] - s[0], dz = s[3] - s[1], L2 = dx * dx + dz * dz;
    const t = L2 ? Math.max(0, Math.min(1, ((px - s[0]) * dx + (pz - s[1]) * dz) / L2)) : 0;
    return Math.hypot(px - (s[0] + dx * t), pz - (s[1] + dz * t));
  };
  const cross = (ax, az, bx, bz, cx, cz) => (bx - ax) * (cz - az) - (bz - az) * (cx - ax);
  const d1 = cross(a[0], a[1], a[2], a[3], b[0], b[1]), d2 = cross(a[0], a[1], a[2], a[3], b[2], b[3]);
  const d3 = cross(b[0], b[1], b[2], b[3], a[0], a[1]), d4 = cross(b[0], b[1], b[2], b[3], a[2], a[3]);
  if (((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) && ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0))) return 0;
  return Math.min(d(b[0], b[1], a), d(b[2], b[3], a), d(a[0], a[1], b), d(a[2], a[3], b));
}
function layerShape(op) {
  // -> { caps: [[x1, z1, x2, z2, r], ...], box: [x0, x1, z0, z1] }
  const caps = [];
  const along = (cx, cz, sx, sz, yawDeg) => {
    const a = yawDeg * D2R, c = Math.cos(a), s = Math.sin(a);
    const long = sx >= sz, h = (long ? sx - sz : sz - sx) / 2, r = (long ? sz : sx) / 2;
    const ux = long ? c : s, uz = long ? -s : c; // local X -> (cos, -sin), local Z -> (sin, cos)
    caps.push([cx - ux * h, cz - uz * h, cx + ux * h, cz + uz * h, r]);
  };
  if (op[0] === 'path') {
    const p = op[5];
    for (let i = 0; i + 3 < p.length; i += 2) caps.push([p[i], p[i + 1], p[i + 2], p[i + 3], op[1]]);
    if (p.length === 2) caps.push([p[0], p[1], p[0], p[1], op[1]]);
  } else if (op[0] === 'cyl') caps.push([op[1], op[3], op[1], op[3], op[5]]);
  else if (op[0] === 'block') along(op[1], op[3], op[4], op[6], 0);
  else if (op[0] === 'rblock') along(op[1], op[3], op[4], op[6], op[7]);
  const box = [Infinity, -Infinity, Infinity, -Infinity];
  for (const c of caps) {
    box[0] = Math.min(box[0], c[0] - c[4], c[2] - c[4]); box[1] = Math.max(box[1], c[0] + c[4], c[2] + c[4]);
    box[2] = Math.min(box[2], c[1] - c[4], c[3] - c[4]); box[3] = Math.max(box[3], c[1] + c[4], c[3] + c[4]);
  }
  return { caps, box };
}
function layerLevels(ops, isLayer) {
  const levels = new Map(), done = [];
  ops.forEach((op, i) => {
    if (!isLayer(op)) return;
    const mat = op[0] === 'path' ? op[4] : op[op.length - 1];
    const sh = layerShape(op);
    let lv = 1;
    for (const o of done) {
      if (o.box[0] > sh.box[1] || o.box[1] < sh.box[0] || o.box[2] > sh.box[3] || o.box[3] < sh.box[2]) continue;
      const need = o.mat === mat ? o.lv : o.lv + 1;
      if (need <= lv) continue;
      let hit = false;
      for (const a of sh.caps) {
        for (const b of o.caps) { if (segDist(a, b) < a[4] + b[4] - 0.05) { hit = true; break; } }
        if (hit) break;
      }
      if (hit) lv = need;
    }
    levels.set(i, lv);
    done.push({ box: sh.box, caps: sh.caps, mat, lv });
  });
  return levels;
}

// lanes / brook: discs of radius r stamped along the polyline, merged into one flat mesh (like stampPath in game)
// discs beyond the side walls lie under the outer hills: in game they carve the hillside, here the flat ribbon would
// show through the hills from far away (layer polygon offset), so they are left out
const insideWalls = (x, z) => Math.abs(x) <= (z < 10 ? 172 : 122) + 1;
function pathMesh(r, pts, y, mat) {
  const geos = [];
  const disc = new THREE.CircleGeometry(r, 20); disc.rotateX(-Math.PI / 2);
  for (let i = 0; i + 3 < pts.length; i += 2) {
    const [x1, z1, x2, z2] = [pts[i], pts[i + 1], pts[i + 2], pts[i + 3]];
    const n = Math.max(1, Math.ceil(Math.hypot(x2 - x1, z2 - z1) / 1.5));
    for (let k = i === 0 ? 0 : 1; k <= n; k++) {
      const x = x1 + (x2 - x1) * k / n, z = z1 + (z2 - z1) * k / n;
      if (!insideWalls(x, z)) continue;
      const g = disc.clone(); g.translate(x, y, z); geos.push(g);
    }
  }
  if (!geos.length) return new THREE.Group();
  const mesh = new THREE.Mesh(mergeGeometries(geos), mat);
  mesh.receiveShadow = true;
  return mesh;
}

function terrain(ctx, world) {
  const tc = world.terrainColors;
  if (world.water) waterColor = world.water.Color;
  let nBlock = 0, nLayer = 0, chainSkip = 0;
  // first op of the v4 village terrain (grass patches, lanes, square, water): flat layers from there on are ordered
  // by polygon offset
  const firstPath = world.layerStart ?? world.terrain.findIndex(o => o[0] === 'path');
  // flat layers keep the game's paint order through a small level per layer (layerLevels above)
  const topOf = (op) => op[0] === 'path' ? op[2] : op[0] === 'ball' ? op[2] + op[4] : op[2] + (op[0] === 'cyl' ? op[4] : op[5]) / 2;
  const isLayer = (op) => {
    const mat = op[0] === 'path' ? op[4] : op[op.length - 1];
    if (mat === 'Air' || op[0] === 'ball') return false;
    if (mat === 'Water') return true;
    if (op[0] === 'path') return op[2] >= -0.01 && op[5].length > 0;
    if (op[0] === 'block' && op[4] >= 200) return false; // zone ground slabs
    return Math.abs(topOf(op)) < 0.05;
  };
  const LEVEL = layerLevels(world.terrain, isLayer);
  let maxLevel = 0; for (const v of LEVEL.values()) maxLevel = Math.max(maxLevel, v);
  console.log('preview: terrain layer levels ' + LEVEL.size + ' layers, max level ' + maxLevel);
  const nextLayer = (i, matName) => { nLayer++; return LEVEL.get(i) ?? 1; };
  world.terrain.forEach((op, i) => {
    const matName = op[0] === 'path' ? op[4] : op[op.length - 1];
    if (matName === 'Air') return;
    // v4 village layers: lanes, brook, farmyard dirt, ponds. Buried fills (pond / brook beds) are not drawn;
    // water is drawn flush with the ground (the preview floor is one box, it cannot be carved)
    const water = matName === 'Water';
    if (op[0] === 'path') {
      const [, r, top] = op;
      if (top < -0.01 && !water) return;
      if (!op[5].length) return;
      ctx.scene.add(pathMesh(r, op[5], 0.03, layerMaterial(terrainMaterial(matName, tc), nextLayer(i, matName))));
      return;
    }
    if (op[0] === 'rblock') {
      const m = new THREE.Mesh(new THREE.BoxGeometry(op[4], 0.1, op[6]), layerMaterial(terrainMaterial(matName, tc), nextLayer(i, matName)));
      m.position.set(op[1], 0.0, op[3]); m.rotation.y = op[7] * D2R; m.receiveShadow = true; ctx.scene.add(m);
      return;
    }
    if (op[0] === 'cyl' && (water || (op[2] + op[4] / 2 < -0.01 && op[2] + op[4] / 2 > -6 && op[5] < 30))) {
      if (!water) return;
      const m = new THREE.Mesh(new THREE.CylinderGeometry(op[5], op[5], 0.1, 48), layerMaterial(terrainMaterial(matName, tc), nextLayer(i, matName)));
      m.position.set(op[1], 0.0, op[3]); m.receiveShadow = true; ctx.scene.add(m);
      return;
    }
    // flat ground layers share y = 0 with the floor: lift them a hair so they don't z-fight (the v4 village layers,
    // after the first path op, keep their order through polygon offset instead)
    const flat = op[0] === 'block' || (op[0] === 'cyl' && Math.abs(op[2] + op[4] / 2) < 0.01);
    // flat layers on the ground slabs (zone paths, lava cracks, the frozen pond, village patches) all go through the
    // material ranks; only the big zone ground slabs keep a plain small lift (a growing lift raised the pond ice
    // above the props lying on it)
    const slab = op[0] === 'block' && op[4] >= 200;
    const v4layer = flat && !slab && (op[0] === 'cyl' || op[4] < 200);
    const lift = v4layer ? 0.03 : flat ? 0.02 + (nBlock++) * 0.004 : 0;
    let mesh;
    let mat = terrainMaterial(matName, tc);
    if (v4layer) mat = layerMaterial(mat, nextLayer(i, matName));
    if (op[0] === 'block') {
      mesh = new THREE.Mesh(new THREE.BoxGeometry(op[4], op[5], op[6]), mat);
      mesh.position.set(op[1], op[2] + lift, op[3]);
    } else if (op[0] === 'ball') {
      if (chainSkip > 0) { chainSkip--; return; } // part of a ridge/lava chain drawn as one tube below
      const chain = ballChain(world.terrain, i);
      if (chain.length >= 3) {
        // a run of small overlapping balls (rock ridges, lava streams): Roblox terrain merges them into one
        // continuous ridge, so draw a tube through their centres instead of a string of beads
        const pts = chain.map(o => new THREE.Vector3(o[1], o[2], o[3]));
        const rAvg = chain.reduce((a, o) => a + o[4], 0) / chain.length;
        const tube = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), chain.length * 3, rAvg * 0.9, 12), mat);
        tube.castShadow = true; tube.receiveShadow = true; ctx.scene.add(tube);
        for (const end of [chain[0], chain[chain.length - 1]]) {
          const cap = new THREE.Mesh(new THREE.SphereGeometry(rAvg * 0.9, 16, 12), mat);
          cap.position.set(end[1], end[2], end[3]); ctx.scene.add(cap);
        }
        chainSkip = chain.length - 1;
        return;
      }
      mesh = new THREE.Mesh(new THREE.SphereGeometry(op[4], 40, 24), mat);
      mesh.position.set(op[1], op[2], op[3]);
    } else {
      // stacked cylinders (volcano, mountains) are smoothed by Roblox terrain: draw each layer as a frustum
      // that meets the next layer's radius
      const nx = world.terrain[i + 1];
      const stacked = nx && nx[0] === 'cyl' && Math.abs(nx[2] - (op[2] + op[4])) < 0.5 &&
        Math.hypot(nx[1] - op[1], nx[3] - op[3]) < op[5] * 0.2 && nx[5] < op[5];
      const rTop = stacked ? nx[5] : op[5];
      mesh = new THREE.Mesh(new THREE.CylinderGeometry(rTop, op[5], op[4], 48), mat);
      mesh.position.set(op[1], op[2] + lift, op[3]);
    }
    mesh.receiveShadow = true; mesh.castShadow = op[0] !== 'block';
    ctx.scene.add(mesh);
  });
}

const visibleParts = {};
function prop(ctx, world, name, x, y, z, yaw, scale, parent) {
  const t = world.templates[name];
  if (!t) return;
  // fully transparent parts are collision helpers in game (igloo): not drawn
  if (!visibleParts[name]) visibleParts[name] = t.parts.filter(p => p.tr < 0.99);
  const g = buildParts(visibleParts[name], scale);
  g.position.set(x, y, z);
  g.rotation.y = yaw * D2R;
  // fx 'lamp' has no PointLight in game any more (the Neon lantern reads as lit by day)
  const lit = t.fx.find(f => f === 'lava' || f === 'geyser' || f === 'glow');
  // the game puts lights and emitters on the first Neon part
  const neon = t.parts.find(p => p.m === 'Neon');
  if (lit) {
    const warm = false;
    const col = lit === 'glow' && neon ? new THREE.Color(`rgb(${neon.c[0]},${neon.c[1]},${neon.c[2]})`) : (warm ? 0xffd696 : 0xff7a20);
    const l = new THREE.PointLight(col, lit === 'glow' ? 9 : 12, (warm ? 22 : lit === 'glow' ? 16 : 18) * scale, 2);
    if (neon) l.position.set(neon.p[0] * scale, neon.p[1] * scale, neon.p[2] * scale);
    else l.position.set(0, 6.9 * scale, 0);
    g.add(l);
  }
  if (t.fx.includes('steam') && neon) {
    // stand-in for the steam ParticleEmitter: a few soft puffs rising and widening
    for (let k = 0; k < 5; k++) {
      const puff = new THREE.Mesh(new THREE.SphereGeometry(0.6 + k * 0.7, 16, 12),
        new THREE.MeshBasicMaterial({ color: 0xf6f2ff, transparent: true, opacity: 0.2 - k * 0.032, depthWrite: false }));
      puff.position.set(neon.p[0] * scale + k * 0.5, (neon.p[1] + 0.8 + k * 2.1) * scale, neon.p[2] * scale);
      puff.scale.y = 0.8;
      g.add(puff);
    }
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
  x.lineJoin = 'round'; // miter joins drew spikes off the corners of M and W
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

// ranch plots: the same list WorldBuilder reads (world.json "plots": x, z, yaw, variant), each built in its own
// frame (local +Z = gate / owner sign) like buildPlot() in WorldBuilder.luau. Returns, per plot, the pad tops in
// world space and the plot yaw (radians), so scenes can stand brainrots on them facing the gate.
function plots(ctx, world, owner) {
  const SLOT_COLS = [-15, -7.5, 0, 7.5, 15], SLOT_ROWS = [16, 7, -2, -11];
  const out = [];
  world.plots.forEach((pd, i) => {
    const g = new THREE.Group();
    g.position.set(pd.x, 0, pd.z); g.rotation.y = pd.yaw * D2R; ctx.scene.add(g);
    const add = (m) => { g.add(m); return m; };
    const lbox = (size, pos, color, matName, opts) => { const m = box(ctx, size, pos, color, matName, opts); ctx.scene.remove(m); return add(m); };
    const lcyl = (h, d, pos, color, matName, tr) => { const m = vcyl(ctx, h, d, pos, color, matName, tr); ctx.scene.remove(m); return add(m); };
    lbox([50, 1.2, 50], [0, 0, 0], '#80d65c', 'Grass');
    for (const [ex, ez] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) {
      const alongX = ex === 0;
      lbox(alongX ? [51, 1.5, 1] : [1, 1.5, 51], [ex * 25, 0.15, ez * 25], '#d6be96', 'Cobblestone');
    }
    for (const pl of world.plotProps[pd.variant] || []) prop(ctx, world, pl[0], pl[1], pl[2], pl[3], pl[4], pl[5], g);
    // over-the-gate ranch arch (WorldBuilder buildPlot): posts, crossbeam and frame in the farm colour, board up high
    const accent = (world.plotColors || {})[pd.variant] || '#6e4628';
    for (const sx of [-9, 9]) lbox([0.8, 13.2, 0.8], [sx, 6.6, 26.2], '#7a5030', 'Wood');  // ground (y 0) to beam
    lbox([21, 0.6, 0.9], [0, 13.5, 26.2], accent, 'WoodPlanks');
    lbox([19.8, 4.4, 0.3], [0, 11.2, 26.2], accent, 'WoodPlanks');
    const name = i === 0 ? (owner || 'Empty Ranch') : (i % 3 === 1 ? 'xX_Lasso_Xx\'s Ranch' : 'Empty Ranch');
    const sign = new THREE.Mesh(new THREE.BoxGeometry(19, 3.6, 0.5), [
      material(hex('#f0cd8c'), 'Wood', 0), material(hex('#f0cd8c'), 'Wood', 0), material(hex('#f0cd8c'), 'Wood', 0),
      material(hex('#f0cd8c'), 'Wood', 0),
      new THREE.MeshStandardMaterial({ map: textSprite(name, 760, 144, '#f0cd8c'), roughness: 0.8 }),
      new THREE.MeshStandardMaterial({ map: textSprite(name, 760, 144, '#f0cd8c'), roughness: 0.8 })]);
    sign.position.set(0, 11.2, 26.2); sign.castShadow = true; add(sign);
    const pads = [];
    let n = 0;
    for (const sz of SLOT_ROWS) for (const sx of SLOT_COLS) {
      n++;
      lcyl(0.7, 5.6, [sx, 0.6 + 0.35, sz], '#ebe8e1', 'SmoothPlastic');
      const unlocked = i === 0 ? n <= 12 : n <= 6;
      lcyl(0.16, 4.8, [sx, 0.6 + 0.74, sz], unlocked ? '#6effaa' : '#ded6c4', unlocked ? 'Neon' : 'SmoothPlastic', unlocked ? 0.25 : 0);
      g.updateMatrixWorld(true);
      const w = new THREE.Vector3(sx, 0.6 + 0.82, sz).applyMatrix4(g.matrixWorld);
      pads.push([w.x, w.y, w.z]);
    }
    out.push({ pads, yaw: pd.yaw * D2R, group: g });
  });
  return out;
}

// the zone colour lightened toward white (WorldBuilder arch(): posts and beam)
const tint = (h, k) => '#' + [1, 3, 5].map(i => Math.round(parseInt(h.slice(i, i + 2), 16) * (1 - k) + 255 * k).toString(16).padStart(2, '0')).join('');
// Back face (+Z, seen from inside the zone): the way back
const ZONE_BACK = ['\u{1F3E0} Ranches', '\u2B05 Meme Meadow', '\u2B05 Desert of Drip', '\u2B05 Neon Volcano'];

function arches(ctx, world) {
  const names = ZONE_NAMES, cols = ZONE_COLS;
  world.zones.forEach(([z0], i) => {
    const post = tint(cols[i], 0.38);
    for (const x of [-14, 14]) {
      vcyl(ctx, 17, 2.2, [x, 8.5, z0], post, 'Wood');
      vcyl(ctx, 1.2, 3, [x, 0.6, z0], '#d6be96', 'Cobblestone');
      for (const y of [3.4, 11.4]) vcyl(ctx, 0.3, 2.5, [x, y, z0], '#fff4de', 'SmoothPlastic');
      box(ctx, [1, 1.3, 1], [x, 13.5, z0 - 1.6], '#ffd68c', 'Neon');
    }
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.9, 0.9, 32, 24), material(hex(post), 'Wood', 0));
    beam.rotation.z = Math.PI / 2; beam.position.set(0, 17, z0); beam.castShadow = true; ctx.scene.add(beam);
    for (const x of [-10.5, 10.5]) {
      const b = new THREE.Mesh(new THREE.CylinderGeometry(1.05, 1.05, 0.3, 24), material(hex('#fff4de'), 'SmoothPlastic', 0));
      b.rotation.z = Math.PI / 2; b.position.set(x, 17, z0); ctx.scene.add(b);
    }
    box(ctx, [25, 5.8, 0.4], [0, 14.2, z0], '#462d1c', 'Wood');
    const tex = textSprite(names[i], 1200, 250, cols[i], '#fff0c8', 96);
    const back = textSprite(ZONE_BACK[i] || names[i], 1200, 250, cols[i], '#fff0c8', 96);
    const faces = [0, 0, 0, 0, 2, 1]; // +x -x +y -y +z(back) -z(front: title)
    const board = new THREE.Mesh(new THREE.BoxGeometry(24, 5, 0.6), faces.map(k => k === 1 ? new THREE.MeshStandardMaterial({ map: tex, roughness: 0.8 })
      : k === 2 ? new THREE.MeshStandardMaterial({ map: back, roughness: 0.8 }) : material(hex(cols[i]), 'Wood', 0)));
    board.position.set(0, 14.2, z0); ctx.scene.add(board);
    if (i > 0) {
      const gate = new THREE.Mesh(new THREE.BoxGeometry(240, 40, 1), new THREE.MeshBasicMaterial({ color: 0xff4040, transparent: true, opacity: 0.18 }));
      gate.position.set(0, 20, z0 - 2); ctx.scene.add(gate);
    }
  });
}

// signpost near the ranch exit (mirrors signpost() in WorldBuilder.luau)
function signposts(ctx, world) {
  for (const [sx, sy, sz, syaw] of world.signposts || []) {
    const g = new THREE.Group();
    g.position.set(sx, sy, sz); g.rotation.y = syaw * D2R; ctx.scene.add(g);
    const entries = SIGN_NAMES.slice(0, world.zones.length).map((t, i) => ({ text: t, col: ZONE_COLS[i] }));
    entries.push({ text: 'Ranches', col: '#c8463c', back: true });
    const top = 2.2 + entries.length * 1.3;
    const parts = [
      P.C(top + 0.6, 0.7, [0, (top + 0.6) / 2, 0], hex('#7a5030'), { m: 'Wood' }),
      P.B([1, 0.5, 1], [0, top + 0.85, 0], hex('#5a3a22'), { r: [0, 45, 0], m: 'Wood' }),
    ];
    entries.forEach((e, i) => {
      const y = top - 0.4 - i * 1.3, dir = e.back ? -1 : 1, tipZ = dir * 5.3;
      parts.push(P.W([0.3, 0.55, 0.8], [-0.55, y + 0.275, tipZ], hex(e.col), { r: e.back ? [0, 0, 0] : [0, 180, 0], m: 'WoodPlanks' }));
      parts.push(P.W([0.3, 0.55, 0.8], [-0.55, y - 0.275, tipZ], hex(e.col), { r: e.back ? [0, 0, 180] : [180, 0, 0], m: 'WoodPlanks' }));
      const tex = textSprite(e.text, 640, 126, e.col, '#fff8e1', 76);
      const texFlip = tex.clone(); texFlip.wrapS = THREE.RepeatWrapping; texFlip.repeat.x = -1; texFlip.needsUpdate = true;
      const plain = material(hex(e.col), 'WoodPlanks', 0);
      const board = new THREE.Mesh(new THREE.BoxGeometry(0.3, 1.1, 5.6), [
        new THREE.MeshStandardMaterial({ map: tex, roughness: 0.8 }), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.8 }),
        plain, plain, plain, plain]);
      board.position.set(-0.55, y, dir * 2.1); board.castShadow = true; g.add(board);
    });
    g.add(buildParts(parts));
  }
}

// round soft sprite for the particle points (plain points are squares)
let dotTex = null;
function softDot() {
  if (dotTex) return dotTex;
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const x = c.getContext('2d');
  const g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.45, 'rgba(255,255,255,0.85)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g; x.fillRect(0, 0, 64, 64);
  dotTex = new THREE.CanvasTexture(c); dotTex.colorSpace = THREE.SRGBColorSpace;
  return dotTex;
}

// a cheap stand-in for the in-game particle volumes (snow, dust, embers, haze, butterflies, volcano plume)
function ambient(ctx, world, onlyNear) {
  const rand = (a, b) => a + Math.random() * (b - a);
  for (const [kind, cx, cy, cz, sx, sy, sz, rate] of world.ambient || []) {
    if (onlyNear && Math.abs(cz - onlyNear) > 200) continue;
    if (kind === 'plume') {
      for (let i = 0; i < 9; i++) {
        const r = 6 + i * 2.2;
        const m = new THREE.Mesh(new THREE.SphereGeometry(r, 16, 12),
          new THREE.MeshStandardMaterial({ color: 0x4a4250, transparent: true, opacity: 0.32 - i * 0.025, depthWrite: false }));
        m.position.set(cx + i * 2.5, cy + 4 + i * 9, cz + i * 1.2); ctx.scene.add(m);
      }
      continue;
    }
    const cfg = {
      snow: { n: rate * 30, color: 0xffffff, size: 0.45, y0: 0, y1: cy + sy / 2, opacity: 0.9 },
      embers: { n: rate * 10, color: 0xffa040, size: 0.35, y0: 0.2, y1: 6, opacity: 0.95 },
      butterflies: { n: rate * 8, color: null, size: 0.55, y0: 1, y1: 6, opacity: 0.95 },
      dust: { n: rate * 25, color: 0xf0d6a0, size: 0.8, y0: 0.5, y1: 6, opacity: 0.45 },
      haze: { n: rate * 6, color: 0xffa060, size: 4, y0: 0.5, y1: 8, opacity: 0.12 },
    }[kind];
    if (!cfg) continue;
    const pos = new Float32Array(cfg.n * 3), col = new Float32Array(cfg.n * 3);
    const pal = [new THREE.Color(0xff78c3), new THREE.Color(0xffd646), new THREE.Color(0x7dc3ff)];
    for (let i = 0; i < cfg.n; i++) {
      pos[i * 3] = cx + rand(-sx / 2, sx / 2); pos[i * 3 + 1] = rand(cfg.y0, cfg.y1); pos[i * 3 + 2] = cz + rand(-sz / 2, sz / 2);
      const c = cfg.color === null ? pal[i % 3] : new THREE.Color(cfg.color);
      col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    ctx.scene.add(new THREE.Points(geo, new THREE.PointsMaterial({ size: cfg.size, map: softDot(), vertexColors: true,
      transparent: true, opacity: cfg.opacity, depthWrite: false })));
  }
}

// ambient critters at the world.json "life" markers (tools/preview/critters.js, if it is there)
let critterMod = null;

function buildMap(ctx, world, opts = {}) {
  terrain(ctx, world);
  for (const pl of world.place) prop(ctx, world, pl[0], pl[1], pl[2], pl[3], pl[4], pl[5]);
  arches(ctx, world);
  signposts(ctx, world);
  if (opts.ambient !== false) ambient(ctx, world, opts.ambientNear);
  if (critterMod && opts.critters !== false) {
    try { critterMod.addCritters(ctx, world); } catch (e) { console.log('preview: critters skipped: ' + e.message); }
  }
  return plots(ctx, world, opts.owner);
}

// wild brainrots; ids that are not designed yet (missing from models.json) are skipped
function wild(ctx, list) {
  for (const [id, x, z, yaw, mut] of list) {
    if (!ctx.models[id]) { console.log('preview: no model for ' + id + ' yet, skipped'); continue; }
    place(ctx, id, x, z, yaw, { fs: 13, mutation: mut, scale: (ctx.models[id].meta || {}).scale || 1 });
  }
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
  try { critterMod = await import('./critters.js'); } catch (e) { critterMod = null; }
  ctx.scene.fog = new THREE.Fog(0xcfe6ff, 160, 620);
  ctx.sun.shadow.camera.left = -160; ctx.sun.shadow.camera.right = 160;
  ctx.sun.shadow.camera.top = 160; ctx.sun.shadow.camera.bottom = -160;
  ctx.sun.shadow.camera.updateProjectionMatrix();

  // plot-local point -> world (same frame as WorldBuilder: CFrame.new(x, 0, z) * CFrame.Angles(0, yaw, 0))
  const plotPoint = (pd, lx, ly, lz) => new THREE.Vector3(lx, ly, lz).applyAxisAngle(new THREE.Vector3(0, 1, 0), pd.yaw * D2R)
    .add(new THREE.Vector3(pd.x, 0, pd.z));
  if (mode === 'ranch') {
    // your ranch (Plot1), seen from the lane outside its gate
    const pd = world.plots[0];
    const sunAt = plotPoint(pd, 0, 0, 0);
    ctx.sun.position.set(sunAt.x + 40, 140, sunAt.z + 60); ctx.sun.target.position.copy(sunAt); ctx.scene.add(ctx.sun.target);
    ctx.sun.shadow.camera.left = -110; ctx.sun.shadow.camera.right = 110; ctx.sun.shadow.camera.top = 110; ctx.sun.shadow.camera.bottom = -110;
    ctx.sun.shadow.camera.updateProjectionMatrix();
    const plotsOut = buildMap(ctx, world, { owner: "Your Ranch" });
    const mine = ['Bonkus', 'PebblePete', 'SirQuackers', 'NoodleMoo', 'Toastoad', 'WobblePug', 'Cactoni', 'Sharkwich', 'LlamaDrama', 'BurritoBandito', 'Chonkadillo', 'PharaohPigeon'];
    const muts = { 2: 'Gold', 9: 'Gold' };
    mine.forEach((id, k) => {
      const [x, y, z] = plotsOut[0].pads[k];
      const g = ctx.buildCreature(ctx.models, id, ctx.models[id].meta.scale);
      // Ranch.luau: CFrame.Angles(0, plot.Yaw + math.pi, 0) -> the brainrot looks out of the gate
      g.position.set(x, y + g.userData.height / 2, z); g.rotation.y = plotsOut[0].yaw + Math.PI; ctx.scene.add(g);
      ctx.tags.push({ obj: g, lift: g.userData.height / 2 + 0.4, html: tagHtml(ctx.models[id].meta, 12, muts[k]) });
    });
    const me = plotPoint(pd, -3, 0, 33);
    avatar(ctx, me.x, me.z, pd.yaw * D2R - 0.25);
    ctx.camera.fov = 50; ctx.camera.updateProjectionMatrix();
    const cam = plotPoint(pd, -16, 27, 60), look = plotPoint(pd, 0, 0, -8);
    ctx.camera.position.copy(cam); ctx.camera.lookAt(look);
    hud(ctx, { cash: '$48.2K', income: '$612' });
  } else if (mode === 'village' || mode === 'square' || mode === 'backcountry') {
    // the ranch village: 'village' = from above the meadow looking over the square to the farms,
    // 'square' = what a new player sees from the spawn pad, 'backcountry' = from the south-east over the farm loop
    ctx.sun.position.set(-90, 180, 40); ctx.sun.target.position.set(0, 0, -110); ctx.scene.add(ctx.sun.target);
    ctx.sun.shadow.camera.left = -200; ctx.sun.shadow.camera.right = 200; ctx.sun.shadow.camera.top = 200; ctx.sun.shadow.camera.bottom = -200;
    ctx.sun.shadow.camera.far = 700; ctx.sun.shadow.camera.updateProjectionMatrix();
    mood(ctx, { fog: [0xcfe6ff, 260, 900] });
    const plotsOut = buildMap(ctx, world, { owner: 'Your Ranch' });
    // a few brainrots on every farm so the village reads as lived in
    const pool = ['Bonkus', 'PebblePete', 'SirQuackers', 'NoodleMoo', 'Toastoad', 'WobblePug', 'Breadcat', 'Snailcopter'];
    plotsOut.forEach((po, pi) => {
      for (let k = 0; k < (pi === 0 ? 8 : 3 + (pi % 3)); k++) {
        const id = pool[(pi * 3 + k) % pool.length];
        if (!ctx.models[id]) continue;
        const [x, y, z] = po.pads[k];
        const g = ctx.buildCreature(ctx.models, id, ctx.models[id].meta.scale);
        g.position.set(x, y + g.userData.height / 2, z); g.rotation.y = po.yaw + Math.PI; ctx.scene.add(g);
      }
    });
    if (mode === 'square') {
      avatar(ctx, 2, -9, Math.PI * 0.95);
      ctx.camera.fov = 60; ctx.camera.updateProjectionMatrix();
      ctx.camera.position.set(0, 7.5, -22); ctx.camera.lookAt(0, 4, 20);
      hud(ctx, {});
    } else if (mode === 'backcountry') {
      ctx.camera.fov = 55; ctx.camera.updateProjectionMatrix();
      ctx.camera.position.set(150, 70, -265); ctx.camera.lookAt(10, 0, -170);
    } else {
      ctx.camera.fov = 55; ctx.camera.updateProjectionMatrix();
      ctx.camera.position.set(0, 105, 62); ctx.camera.lookAt(0, 0, -95);
    }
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
    ctx.sun.position.set(-160, 320, 160); ctx.sun.target.position.set(0, 0, 250); ctx.scene.add(ctx.sun.target);
    ctx.sun.shadow.camera.left = -420; ctx.sun.shadow.camera.right = 420; ctx.sun.shadow.camera.top = 680; ctx.sun.shadow.camera.bottom = -680;
    ctx.sun.shadow.camera.far = 1400; ctx.sun.shadow.camera.updateProjectionMatrix();
    // seen from high up the void around the map shows the lower sky: a clear blue there (instead of near-white haze)
    // frames the snowfields and mountains so they don't dissolve into the background
    mood(ctx, { fog: [0xa9c8ec, 800, 2200], skyTop: 0x3f86e0, skyBot: 0x9cc2ea, hemi: 0.45, hemiSky: 0xd6e8ff,
      hemiGround: 0x7d8f9f, exposure: 0.97 });
    buildMap(ctx, world, { ambient: false });
    softenWhites(ctx.scene, 0.5);
    // far camera: a larger near plane keeps the depth precision the flat terrain layers need (flower-field soil, oasis)
    ctx.camera.fov = 50; ctx.camera.near = 4; ctx.camera.updateProjectionMatrix();
    // the whole map, ranch village (z -240..10) to Frosty Peaks
    ctx.camera.position.set(360, 420, -420);
    ctx.camera.lookAt(-10, 0, 250);
  } else if (mode === 'frosty') {
    const z0 = 560;
    buildMap(ctx, world, { ambientNear: z0 + 80 });
    // crisp winter day: deep blue sky, warm sun, cool blue fill so the white snow keeps its shading
    mood(ctx, { fog: [0xb9d3f0, 150, 640], skyTop: 0x3478d6, skyBot: 0xbdd8f6, hemi: 0.42, hemiSky: 0xcfe2ff,
      hemiGround: 0x7d8faa, sun: 2.3, sunColor: 0xfff0d8, exposure: 0.95 });
    softenWhites(ctx.scene, 0.45); // before the creatures are added: only the world's props
    ctx.sun.target.position.set(0, 0, z0 + 70); ctx.scene.add(ctx.sun.target); ctx.sun.position.set(-60, 150, z0 - 30);
    ctx.sun.shadow.camera.left = -130; ctx.sun.shadow.camera.right = 130; ctx.sun.shadow.camera.top = 130; ctx.sun.shadow.camera.bottom = -130;
    ctx.sun.shadow.camera.updateProjectionMatrix();
    wild(ctx, [['PancakePenguin', 8, z0 + 24, 0.3], ['YetiSpaghetti', -14, z0 + 32, 0.6], ['FrostieNarwhal', 22, z0 + 42, -0.7],
      ['SnowglobeOwl', -4, z0 + 54, 0.2], ['PolarPizzaBear', -30, z0 + 48, 0.9], ['AuroraAxolotl', 30, z0 + 64, -0.4, 'Diamond'],
      ['Popsiclezilla', -10, z0 + 76, 0.1]]);
    ctx.camera.fov = 55; ctx.camera.updateProjectionMatrix();
    ctx.camera.position.set(-2, 14, z0 - 6); ctx.camera.lookAt(2, 2, z0 + 45);
    hud(ctx, { toast: '❄️ Welcome to Frosty Peaks!' });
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
  // debug: &cam=x,y,z&look=x,y,z overrides the camera of any world scene (&hud=0 hides the HUD)
  if (params && params.get('cam')) {
    const c = params.get('cam').split(',').map(Number), l = (params.get('look') || '0,0,0').split(',').map(Number);
    ctx.camera.position.set(...c); ctx.camera.lookAt(...l);
    ctx.tags.length = 0;
  }
  if (params && params.get('hud') === '0') ctx.ui = '';
}

// shared with the plug-in scenes (ranchup.js, auction.js; docs/SPEC_v4.md)
export { buildMap, prop, plots, terrain, mood, avatar, hud, box, vcyl, textSprite, softenWhites, D2R };
