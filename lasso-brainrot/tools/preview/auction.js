// Preview of the Sky Auction island and the village balloon station (docs/SPEC_v4.md section 4), built from
// tools/preview/auction.json (same data as src/server/AuctionData.luau, written by tools/design_auction.py) the way
// src/server/AuctionWorld.luau builds it.
//   mode=auction      the island from the air (north-east, the village side)  [&view=north|south|west|under|top]
//   mode=auctionhall  a player's view of the stage from the seats: a lot on the pedestal, the auctioneer, NPC bidders
//                     [&lot=<CreatureId>&mega=1] [&view=seat|stage|plaza|dock]
//   mode=station      the village balloon station by the square  [&view=spawn|close|top]
//   any mode: &cam=x,y,z&look=x,y,z (world) overrides the camera, &hud=0 hides the HUD, &debug=1 shows the rail,
//   the walls and the hall zone
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { buildMap, prop, mood, avatar, hud, D2R } from './world.js';
import { buildParts, material } from './prims.js';

// world.js draws terrain through a double sRGB conversion (it stands in for Roblox's textured terrain): same here
const hexD = (h) => { const c = new THREE.Color(h); return [Math.round(c.r * 255), Math.round(c.g * 255), Math.round(c.b * 255)]; };
const toHex = (rgb) => '#' + rgb.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');

const terrainMats = {};
function terrainMat(A, mat, layer = 0) {
  const key = mat + ':' + layer;
  if (terrainMats[key]) return terrainMats[key];
  const m = material(hexD(A.terrainColors[mat] || '#888888'), mat === 'Grass' || mat === 'LeafyGrass' ? 'Grass' : 'Slate', 0).clone();
  if (layer) { m.polygonOffset = true; m.polygonOffsetFactor = -1 - layer; m.polygonOffsetUnits = -4 * layer; }
  terrainMats[key] = m;
  return m;
}

// terrain: grass top discs, the stacked cone (drawn as frustums: Roblox smooths the voxels), lumps and spikes
// (spheres), flat paint on the top row (leafy patches, cobblestone paths) as discs pushed forward in depth
function terrain(ctx, A) {
  const top = A.top;
  const ops = A.terrain;
  const flat = { LeafyGrass: [], Cobblestone: [] };
  ops.forEach((op, i) => {
    if (op[0] === 'cyl') {
      const [, x, y, z, h, r, mat] = op;
      const topRow = Math.abs(y + h / 2 - top) < 0.01 && Math.abs(z - A.center[2]) < 200;
      if (topRow && flat[mat]) { flat[mat].push([x, z, r]); return; }
      const nx = ops[i + 1];
      const stacked = nx && nx[0] === 'cyl' && Math.abs(nx[2] + nx[4] / 2 - (y - h / 2)) < 0.05 && Math.hypot(nx[1] - x, nx[3] - z) < 2 && nx[5] < r;
      const lastCone = !stacked && y + h / 2 < top - 40 && r < 12;
      const rb = stacked ? nx[5] : lastCone ? r * 0.35 : r;
      const mesh = new THREE.Mesh(new THREE.CylinderGeometry(r, rb, h, 72), terrainMat(A, mat));
      mesh.position.set(x, y, z); mesh.castShadow = true; mesh.receiveShadow = true; ctx.scene.add(mesh);
    } else if (op[0] === 'ball') {
      const [, x, y, z, r, mat] = op;
      const mesh = new THREE.Mesh(new THREE.SphereGeometry(r, 40, 24), terrainMat(A, mat));
      mesh.position.set(x, y, z); mesh.castShadow = true; mesh.receiveShadow = true; ctx.scene.add(mesh);
    }
  });
  let layer = 1;
  for (const mat of ['LeafyGrass', 'Cobblestone']) {
    if (!flat[mat].length) continue;
    const geos = flat[mat].map(([x, z, r]) => { const g = new THREE.CircleGeometry(r, 32); g.rotateX(-Math.PI / 2); g.translate(x, top + 0.02, z); return g; });
    const mesh = new THREE.Mesh(mergeGeometries(geos), terrainMat(A, mat, layer++));
    mesh.receiveShadow = true; ctx.scene.add(mesh);
  }
}

function cframe(obj, cf) {
  obj.position.set(cf[0], cf[1], cf[2]);
  obj.rotation.set(cf[3] * D2R, cf[4] * D2R, cf[5] * D2R, 'XYZ');
}

function anchors(ctx, A, which) {
  for (const a of A.anchors) {
    if ((a.Parent === 'BalloonStation') !== (which === 'Station')) continue;
    if (a.Transparency >= 0.99) continue;
    const g = buildParts([{ t: a.Shape === 'Cylinder' ? 'C' : 'B', s: a.Size, p: [0, 0, 0], r: [0, 0, 0], c: a.Color, m: a.Material, tr: a.Transparency }]);
    cframe(g, a.CFrame);
    g.userData.anchor = a.Key;
    ctx.scene.add(g);
  }
}

// a sign face like the game's TextScaled label: the text shrinks to fit the board (8% side / 20% top+bottom padding)
function fitText(text, w, h, bg, fg) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const x = c.getContext('2d');
  x.fillStyle = bg; x.fillRect(0, 0, w, h);
  let size = Math.round(h * 0.8);
  x.font = `700 ${size}px Fredoka, Arial Rounded MT Bold, Arial`;
  const fit = x.measureText(text).width;
  if (fit > w * 0.92) size = Math.floor(size * w * 0.92 / fit);
  x.font = `700 ${size}px Fredoka, Arial Rounded MT Bold, Arial`;
  x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineJoin = 'round';
  x.lineWidth = Math.max(2, size / 7); x.strokeStyle = '#28190f'; x.strokeText(text, w / 2, h / 2 + 2);
  x.fillStyle = fg; x.fillText(text, w / 2, h / 2 + 2);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function signs(ctx, A, which) {
  for (const s of A.signs) {
    if ((s.Group === 'Station') !== (which === 'Station')) continue;
    const bg = toHex(s.Color), fg = toHex(s.Text);
    const px = Math.round(s.Size[0] * 56), py = Math.round(s.Size[1] * 56);
    const face = (t) => t ? new THREE.MeshStandardMaterial({ map: fitText(t, px, py, bg, fg), roughness: 0.7 }) : material(s.Color, s.Material, 0);
    const plain = material(s.Color, s.Material, 0);
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(...s.Size), [plain, plain, plain, plain, face(s.Back), face(s.Front)]);
    cframe(mesh, s.CFrame); mesh.castShadow = true; ctx.scene.add(mesh);
  }
}

// floating labels (AuctionWorld: a BillboardGui sized in studs + pixels on an invisible holder; unlit, not fogged,
// depth tested): a sprite; its StudsOffset (camera space, +Z toward the camera) and the pixel part of its size are
// applied once the camera is placed (placeBillboards)
function roundRect(x, x0, y0, w, h, r) {
  x.beginPath(); x.moveTo(x0 + r, y0); x.arcTo(x0 + w, y0, x0 + w, y0 + h, r); x.arcTo(x0 + w, y0 + h, x0, y0 + h, r);
  x.arcTo(x0, y0 + h, x0, y0, r); x.arcTo(x0, y0, x0 + w, y0, r); x.closePath();
}
function labelTexture(b, ws, hs) {
  const ppu = 64, W = Math.round(ws * ppu), H = Math.round(hs * ppu);
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const x = c.getContext('2d');
  for (const ln of b.Lines) {
    const [bx, by, bw, bh] = [ln.Box[0] * W, ln.Box[1] * H, ln.Box[2] * W, ln.Box[3] * H];
    roundRect(x, bx, by, bw, bh, Math.min(bw, bh) * 0.25); x.fillStyle = toHex(ln.Bg); x.fill();
    // TextScaled inside the UIPadding (4% sides, 10% top / bottom)
    const iw = bw * 0.92, ih = bh * 0.8;
    let size = Math.round(ih * 0.92);
    x.font = `700 ${size}px Fredoka, Arial Rounded MT Bold, Arial`;
    const fit = x.measureText(ln.Text).width;
    if (fit > iw) size = Math.floor(size * iw / fit);
    x.font = `700 ${size}px Fredoka, Arial Rounded MT Bold, Arial`;
    x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineJoin = 'round';
    x.lineWidth = Math.max(2, size / 9); x.strokeStyle = toHex(ln.Stroke); x.strokeText(ln.Text, bx + bw / 2, by + bh / 2 + 2);
    x.fillStyle = toHex(ln.Color); x.fillText(ln.Text, bx + bw / 2, by + bh / 2 + 2);
  }
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}
function billboards(ctx, A, which) {
  ctx.billboards = ctx.billboards || [];
  for (const b of A.billboards || []) {
    if ((b.Group === 'Station') !== (which === 'Station')) continue;
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ fog: false, toneMapped: false, transparent: true }));
    sp.position.set(...b.Pos);
    sp.userData.billboard = b;
    ctx.scene.add(sp); ctx.billboards.push(sp);
  }
}
function placeBillboards(ctx) {
  ctx.camera.updateMatrixWorld(true);
  const e = ctx.camera.matrixWorld.elements;
  const right = new THREE.Vector3(e[0], e[1], e[2]), up = new THREE.Vector3(e[4], e[5], e[6]), back = new THREE.Vector3(e[8], e[9], e[10]);
  const cam = new THREE.Vector3().setFromMatrixPosition(ctx.camera.matrixWorld);
  for (const sp of ctx.billboards || []) {
    const b = sp.userData.billboard, px = b.SizePx || [0, 0];
    sp.position.set(...b.Pos).addScaledVector(right, b.Offset[0]).addScaledVector(up, b.Offset[1]).addScaledVector(back, b.Offset[2]);
    // the pixel part stays the same on screen: convert it to studs at the label's depth (the text re-fits, like TextScaled)
    const depth = Math.max(0.5, -sp.position.clone().sub(cam).dot(back));
    const pxPerStud = ctx.H / (2 * depth * Math.tan(ctx.camera.fov * D2R / 2));
    const ws = b.Size[0] + px[0] / pxPerStud, hs = b.Size[1] + px[1] / pxPerStud;
    sp.scale.set(ws, hs, 1);
    sp.material.map = labelTexture(b, ws, hs); sp.material.needsUpdate = true;
  }
}

function props(ctx, A, groups) {
  const T = { templates: A.templates };
  const out = [];
  for (const pl of A.place) {
    if (!groups.includes(pl[7])) continue;
    const g = prop(ctx, T, pl[0], pl[1], pl[2], pl[3], pl[4], pl[5]);
    if (g && pl[0].startsWith('cloud')) g.traverse((o) => { if (o.isMesh) o.castShadow = false; });
    out.push(g);
  }
  return out;
}

function beams(ctx, A) {
  for (const b of A.beams) {
    const from = new THREE.Vector3(...b.From), to = new THREE.Vector3(...b.To);
    const L = from.distanceTo(to);
    const geo = new THREE.CylinderGeometry(b.Width0 / 2, b.Width1 / 2, L, 32, 1, true);
    const mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(toHex(b.Color)), transparent: true, opacity: (1 - b.T0) * 0.5,
      blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
    const m = new THREE.Mesh(geo, mat);
    m.position.copy(from).lerp(to, 0.5);
    m.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), to.clone().sub(from).normalize());
    ctx.scene.add(m);
  }
}

function lights(ctx, A, which) {
  for (const l of A.lights) {
    const station = Math.abs(l.Pos[2] - A.center[2]) > 200;
    if (station !== (which === 'Station')) continue;
    const col = new THREE.Color(toHex(l.Color));
    if (l.Kind === 'Spot') {
      const s = new THREE.SpotLight(col, l.Brightness * 60, l.Range * 1.5, l.Angle * D2R * 0.6, 0.5, 1.4);
      s.position.set(...l.Pos); s.target.position.set(...l.Target);
      ctx.scene.add(s); ctx.scene.add(s.target);
    } else {
      const p = new THREE.PointLight(col, l.Brightness * 10, l.Range * 1.4, 2);
      p.position.set(...l.Pos); ctx.scene.add(p);
    }
  }
}

function debug(ctx, A) {
  const pts = A.rail.map(([x, z]) => new THREE.Vector3(x, A.top + 0.6, z));
  pts.push(pts[0].clone());
  ctx.scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0xff00ff })));
  for (const w of A.walls) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w[3], w[4], w[5]), new THREE.MeshBasicMaterial({ color: 0x00ffff, transparent: true, opacity: 0.12, depthWrite: false }));
    m.position.set(w[0], w[1], w[2]); m.rotation.y = w[6] * D2R; ctx.scene.add(m);
  }
  const hz = A.anchors.find(a => a.Name === 'HallZone');
  const m = new THREE.Mesh(new THREE.BoxGeometry(...hz.Size), new THREE.MeshBasicMaterial({ color: 0xffff00, wireframe: true }));
  cframe(m, hz.CFrame); ctx.scene.add(m);
}

function buildIsland(ctx, A, params) {
  terrain(ctx, A);
  props(ctx, A, ['Island', 'Sky']);
  anchors(ctx, A, 'Island');
  signs(ctx, A, 'Island');
  billboards(ctx, A, 'Island');
  beams(ctx, A);
  lights(ctx, A, 'Island');
  if (params.get('debug') === '1') debug(ctx, A);
}

// the stage cast: auctioneer, lot, six NPC bidders with paddles and name tags (Auction.luau builds these in game)
const BIDDERS = ['Bonkus', 'PebblePete', 'SirQuackers', 'NoodleMoo', 'Snailcopter', 'Bonkus'];
const NAMES = ['Bidder Bob', 'Lady Moneybags', 'Skibidi Sam', 'Grandma Gold', 'Sir Spendalot', 'Rich Rizzler'];
function topOf(a) {
  const g = new THREE.Object3D(); cframe(g, a.CFrame); g.updateMatrixWorld(true);
  return new THREE.Vector3(0, a.Size[1] / 2, 0).applyMatrix4(g.matrixWorld);
}
function facing(obj, from, to) { obj.rotation.y = Math.atan2(-(to.x - from.x), -(to.z - from.z)) + Math.PI; }
function cast(ctx, A, params) {
  const anchor = (k) => A.anchors.find(a => a.Key === k);
  const lotId = params.get('lot') || 'DiscoDino';
  const key = lotId + (params.get('mega') === '1' ? '_Mega' : '');
  const seats = A.anchors.filter(a => a.Parent === 'BidderSeats');
  const seatC = seats.reduce((s, a) => s.add(new THREE.Vector3(a.CFrame[0], a.CFrame[1], a.CFrame[2])), new THREE.Vector3()).divideScalar(seats.length);
  const stage = topOf(anchor('LotStage'));
  if (ctx.models[key]) {
    const meta = ctx.models[key].meta;
    const lot = ctx.buildCreature(ctx.models, key, meta.scale);
    // mirror of Auction.luau: lots taller than 8 studs are shown at 8 (ScaleTo), and the lot has no name tag
    let h = lot.userData.height;
    if (h > 8) { lot.scale.multiplyScalar(8 / h); h = 8; }
    lot.position.set(stage.x, stage.y + h / 2 + 0.1, stage.z);
    facing(lot, stage, seatC); lot.rotation.y += 0.35;
    ctx.scene.add(lot);
  }
  const spot = topOf(anchor('AuctioneerSpot'));
  if (ctx.models.Bonkfather) {
    const b = ctx.buildCreature(ctx.models, 'Bonkfather', ctx.models.Bonkfather.meta.scale);
    b.position.set(spot.x, spot.y + b.userData.height / 2 + 0.05, spot.z);
    facing(b, spot, seatC); ctx.scene.add(b);
    // gavel in its hand (Auction.luau: a Model named Gavel)
    const gv = buildParts([{ t: 'C', s: [2.2, 0.3, 0.3], p: [0, 0, 0], r: [0, 0, 70], c: [122, 80, 48], m: 'Wood', tr: 0 },
      { t: 'C', s: [1.2, 0.75, 0.75], p: [0.35, 1.0, 0], r: [0, 90, 0], c: [122, 80, 48], m: 'Wood', tr: 0 }]);
    gv.position.set(spot.x + 3.2, spot.y + 4.2, spot.z + 3.2); ctx.scene.add(gv);
    ctx.tags.push({ obj: b, lift: b.userData.height / 2 + 0.5, html: '<div style="font-size:14px;color:#ffd84a">Auctioneer</div>' });
  }
  seats.forEach((a, i) => {
    const id = BIDDERS[i % BIDDERS.length];
    if (!ctx.models[id]) return;
    const top = topOf(a);
    const c = ctx.buildCreature(ctx.models, id, ctx.models[id].meta.scale * 0.8);
    c.position.set(top.x, top.y + c.userData.height / 2 + 0.05, top.z);
    facing(c, top, stage); ctx.scene.add(c);
    const paddle = buildParts([{ t: 'B', s: [1.3, 1.6, 0.18], p: [0, 0, 0], r: [0, 0, 0], c: [255, 248, 236], m: 'SmoothPlastic', tr: 0 },
      { t: 'C', s: [1.4, 0.2, 0.2], p: [0, -1.4, 0], r: [0, 0, 90], c: [122, 80, 48], m: 'Wood', tr: 0 }]);
    const side = new THREE.Vector3(c.userData.size[0] / 2 + 0.7, i === 2 ? c.userData.height * 0.45 : -c.userData.height * 0.1, -0.2).applyEuler(c.rotation);
    paddle.position.copy(c.position).add(side); paddle.rotation.y = c.rotation.y; ctx.scene.add(paddle);
    ctx.tags.push({ obj: c, lift: c.userData.height / 2 + 1.1, html: `<div style="font-size:13px;color:#fff0c8">${NAMES[i]}</div>` });
  });
  return { stage, seatC };
}

// what the client's SurfaceGui on the Board shows (the preview only mimics it)
function boardFace(ctx, A, params) {
  const b = A.anchors.find(a => a.Name === 'Board');
  const c = document.createElement('canvas'); c.width = 960; c.height = 400;
  const x = c.getContext('2d');
  x.fillStyle = '#1b2246'; x.fillRect(0, 0, 960, 400);
  x.textAlign = 'center'; x.lineJoin = 'round';
  const line = (t, y, size, col) => { x.font = `700 ${size}px Fredoka, Arial`; x.lineWidth = size / 7; x.strokeStyle = '#0b0f24'; x.strokeText(t, 480, y); x.fillStyle = col; x.fillText(t, 480, y); };
  const lotId = params.get('lot') || 'DiscoDino';
  const meta = (ctx.models[lotId] || {}).meta || { name: lotId, rarity: 'Legendary' };
  line('LOT #12', 62, 44, '#9fb3ff');
  line((params.get('mega') === '1' ? 'Mega ' : '') + meta.name, 140, 72, '#ffcf3d');
  line('$48.2K', 250, 108, '#62ff78');
  line('Top: Lady Moneybags  •  0:14', 345, 46, '#ffffff');
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(b.Size[0] - 0.2, b.Size[1] - 0.2), new THREE.MeshBasicMaterial({ map: tex }));
  const g = new THREE.Object3D(); cframe(g, b.CFrame); g.add(m);
  m.position.z = -b.Size[2] / 2 - 0.02; m.rotation.y = Math.PI;      // the Front face (-Z)
  ctx.scene.add(g);
}

function islandMood(ctx, A, near) {
  const [cx, cy, cz] = A.center;
  // far from the ground the void round the island shows the lower sky: a clear blue keeps the island from washing out
  if (near) mood(ctx, { fog: [0xcfe6ff, 260, 900] });
  else mood(ctx, { fog: [0xb4d2f2, 700, 2400], skyTop: 0x3f86e0, skyBot: 0xa6cdf0, hemi: 0.5, hemiSky: 0xdcebff, hemiGround: 0x8a9a8a, exposure: 1.0 });
  ctx.sun.position.set(cx - 90, cy + 170, cz + 70); ctx.sun.target.position.set(cx, cy - 10, cz); ctx.scene.add(ctx.sun.target);
  Object.assign(ctx.sun.shadow.camera, { left: -110, right: 110, top: 110, bottom: -110, near: 1, far: 600 });
  ctx.sun.shadow.camera.updateProjectionMatrix();
}

function islandHud(ctx, params) {
  if (params.get('hud') === '0') { ctx.ui = ''; return; }
  hud(ctx, { cash: '$61.5K', income: '$740' });
  ctx.ui += `<div style="position:absolute;right:16px;top:90px;width:300px;border-radius:16px;border:3px solid #1b1b2b;
    background:linear-gradient(180deg,rgba(52,48,96,.95),rgba(30,28,60,.95));box-shadow:0 5px 0 #1b1b2b;padding:10px 14px;color:#fff;
    font-weight:700;text-shadow:0 2px 0 #111">
    <div style="font-size:15px;color:#9fb3ff">🔨 SKY AUCTION · LOT #12</div>
    <div style="font-size:24px;color:#ffcf3d">Disco Dino</div>
    <div style="font-size:15px;color:#ffbe28">Legendary · $210/s</div>
    <div style="margin:6px 0;font-size:28px;color:#62ff78">$48.2K <span style="font-size:15px;color:#fff">Lady Moneybags</span></div>
    <div style="display:flex;gap:8px;margin-top:6px">
      <div style="flex:1;text-align:center;border-radius:10px;border:3px solid #1b1b2b;background:linear-gradient(180deg,#7cf08a,#2fbf4f);padding:6px 0;font-size:18px">BID $53K</div>
      <div style="width:70px;text-align:center;border-radius:10px;border:3px solid #1b1b2b;background:linear-gradient(180deg,#ffd36b,#ff9a1c);padding:6px 0;font-size:18px">+25%</div>
    </div></div>`;
}

function islandScene(ctx, A, mode, params) {
  const [cx, cy, cz] = A.center;
  const F = A.F;
  const L = (x, y, z) => new THREE.Vector3(cx + x, cy + y, cz + z);
  islandMood(ctx, A, mode === 'auctionhall');
  buildIsland(ctx, A, params);
  ctx.camera.near = 0.5; ctx.camera.far = 4000;
  if (mode === 'auction') {
    const views = {
      ne: [L(150, 70, 170), L(-2, -14, -8), 42],
      north: [L(0, 48, 205), L(0, -4, 0), 40],
      south: [L(-40, 60, -190), L(0, -6, 0), 42],
      west: [L(-200, 30, 30), L(0, -10, 0), 40],
      under: [L(110, -95, 120), L(0, -30, 0), 45],
      top: [L(0, 210, 30), L(0, 0, 0), 45],
    };
    const [cam, look, fov] = views[params.get('view') || 'ne'] || views.ne;
    ctx.camera.fov = fov; ctx.camera.position.copy(cam); ctx.camera.lookAt(look);
    if (params.get('hud') === '1') islandHud(ctx, params); else ctx.ui = '';
  } else {
    const { stage } = cast(ctx, A, params);
    boardFace(ctx, A, params);
    const me = params.get('view') || 'seat';
    if (me === 'seat') {
      // a player standing in the third row, central aisle side; the camera a little behind and above
      const p = L(F[0] + 5.5, 2.4, F[1] + 20.5);
      avatar(ctx, p.x, p.z, Math.PI, '#e04848').position.y = p.y;
      ctx.camera.fov = 62; ctx.camera.position.copy(L(F[0] + 7.5, 11.0, F[1] + 31.5)); ctx.camera.lookAt(L(F[0], 9.0, F[1] - 6));
    } else if (me === 'stage') {
      ctx.camera.fov = 55; ctx.camera.position.copy(L(F[0] - 6, 9, F[1] - 4)); ctx.camera.lookAt(L(F[0] + 4, 2, F[1] + 18));
    } else if (me === 'plaza') {
      const p = L(4, 0, 36);
      avatar(ctx, p.x, p.z, Math.PI * 0.95, '#3b6fe0').position.y = p.y;
      ctx.camera.fov = 60; ctx.camera.position.copy(L(8, 11, 52)); ctx.camera.lookAt(L(0, 7, 6));
    } else if (me === 'dock') {
      // just arrived by balloon: standing on the pier, looking at the plaza and the hall
      const sp = A.spawn, yaw = sp[3] * D2R;
      const look = new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw));      // the spawn's LookVector
      avatar(ctx, sp[0], sp[2], yaw + Math.PI, '#3b6fe0').position.y = sp[1];
      ctx.camera.fov = 62;
      ctx.camera.position.set(sp[0] - look.x * 13, sp[1] + 8, sp[2] - look.z * 13);
      ctx.camera.lookAt(sp[0] + look.x * 30, sp[1] + 5, sp[2] + look.z * 30);
    }
    islandHud(ctx, params);
  }
}

async function stationScene(ctx, A, params) {
  const world = await (await fetch('./world.json')).json();
  const [sx, sz, syaw] = A.station;
  // the island hangs ~500 studs out: a longer fog than the village scenes so it reads like Roblox's thin Atmosphere
  ctx.scene.fog = new THREE.Fog(0xcfe6ff, 260, 1500);
  ctx.sun.position.set(sx - 60, 150, sz + 60); ctx.sun.target.position.set(sx, 0, sz); ctx.scene.add(ctx.sun.target);
  Object.assign(ctx.sun.shadow.camera, { left: -120, right: 120, top: 120, bottom: -120, far: 600 });
  ctx.sun.shadow.camera.updateProjectionMatrix();
  buildMap(ctx, world, { owner: 'Your Ranch' });
  props(ctx, A, ['Station']);
  anchors(ctx, A, 'Station');
  signs(ctx, A, 'Station');
  billboards(ctx, A, 'Station');
  lights(ctx, A, 'Station');
  if (params.get('island') !== '0') {        // the island far behind the village
    terrain(ctx, A);
    props(ctx, A, ['Island', 'Sky']);
    anchors(ctx, A, 'Island');
    signs(ctx, A, 'Island');
  }
  ctx.camera.near = 0.5; ctx.camera.far = 4000;
  const v = params.get('view') || 'spawn';
  const ss = A.stationSpawn;
  if (v === 'spawn') {
    // a new player on the spawn pad (0, -12) turning toward the station
    avatar(ctx, 1, -10, Math.atan2(-(sx - 1), -(sz + 10)) + Math.PI, '#3b6fe0');
    ctx.camera.fov = 60; ctx.camera.position.set(-9, 9, -22); ctx.camera.lookAt(sx, 9, sz);
  } else if (v === 'close') {
    // from the arrival spot side, a few steps back: deck, sign, balloon
    avatar(ctx, ss[0], ss[2], ss[3] * D2R + Math.PI, '#e04848');
    const dx = ss[0] - sx, dz = ss[2] - sz, L = Math.hypot(dx, dz);
    ctx.camera.fov = 55; ctx.camera.position.set(sx + dx / L * 27, 8, sz + dz / L * 27 - 4); ctx.camera.lookAt(sx, 10, sz);
  } else if (v === 'top') {
    ctx.camera.fov = 50; ctx.camera.position.set(sx + 10, 70, sz + 30); ctx.camera.lookAt(sx - 10, 0, sz - 14);
  } else if (v === 'home') {
    // carrying a brainrot home from the meadow: the island hangs over the village
    avatar(ctx, 3, 40, 0, '#e04848');
    ctx.camera.fov = 62; ctx.camera.position.set(4, 13, 58); ctx.camera.lookAt(0, 34, -120);
  }
  if (params.get('hud') !== '0') hud(ctx, {});
  else ctx.ui = '';
}

export async function buildScene(mode, ctx, params) {
  const A = await (await fetch('./auction.json')).json();
  if (mode.startsWith('station')) await stationScene(ctx, A, params);
  else islandScene(ctx, A, mode, params);
  if (params.get('cam')) {
    const c = params.get('cam').split(',').map(Number), l = (params.get('look') || '0,0,0').split(',').map(Number);
    ctx.camera.position.set(...c); ctx.camera.lookAt(...l);
  }
  if (params.get('fov')) ctx.camera.fov = Number(params.get('fov'));
  ctx.camera.updateProjectionMatrix();
  placeBillboards(ctx);
}
