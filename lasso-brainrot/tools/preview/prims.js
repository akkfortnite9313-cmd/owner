// Builds the same primitives the Roblox game builds (see src/shared/CreatureBuilder.luau),
// so the preview matches the in-game model geometry 1:1.
import * as THREE from 'three';

const D2R = Math.PI / 180;

const geoCache = {};
function geo(kind) {
  if (geoCache[kind]) return geoCache[kind];
  let g;
  if (kind === 'E') g = new THREE.SphereGeometry(0.5, 32, 20);
  else if (kind === 'B') g = new THREE.BoxGeometry(1, 1, 1);
  else if (kind === 'C') { g = new THREE.CylinderGeometry(0.5, 0.5, 1, 32); g.rotateZ(Math.PI / 2); } // axis -> X like Roblox
  else if (kind === 'W') {
    // Roblox WedgePart: full back (+Z) and bottom, slope down toward the front (-Z)
    const s = new THREE.Shape();
    s.moveTo(-0.5, -0.5); s.lineTo(0.5, -0.5); s.lineTo(0.5, 0.5); s.closePath(); // (z, y)
    g = new THREE.ExtrudeGeometry(s, { depth: 1, bevelEnabled: false });
    g.translate(0, 0, -0.5);
    // shape x->z, shape y->y, extrude z->x
    const m = new THREE.Matrix4().set(0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1);
    g.applyMatrix4(m);
    // the mirror flipped the winding: swap two vertices of every triangle
    g = g.toNonIndexed();
    const pos = g.attributes.position;
    for (let i = 0; i < pos.count; i += 3) {
      for (let k = 0; k < 3; k++) {
        const a = pos.getComponent(i + 1, k), b = pos.getComponent(i + 2, k);
        pos.setComponent(i + 1, k, b); pos.setComponent(i + 2, k, a);
      }
    }
    g.deleteAttribute('normal'); g.deleteAttribute('uv');
    g.computeVertexNormals();
  }
  geoCache[kind] = g;
  return g;
}

const matCache = {};
export function material(rgb, matName, tr) {
  const key = rgb.join(',') + matName + tr;
  if (matCache[key]) return matCache[key];
  const color = new THREE.Color(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255);
  color.convertSRGBToLinear();
  let m;
  const base = { color, roughness: 0.55, metalness: 0 };
  switch (matName) {
    case 'Neon': m = new THREE.MeshStandardMaterial({ ...base, emissive: color, emissiveIntensity: 2.2 }); break;
    case 'Glass': m = new THREE.MeshPhysicalMaterial({ ...base, roughness: 0.08, clearcoat: 1, transmission: 0 }); break;
    case 'Metal': m = new THREE.MeshStandardMaterial({ ...base, metalness: 0.85, roughness: 0.3 }); break;
    case 'Foil': m = new THREE.MeshStandardMaterial({ ...base, metalness: 1, roughness: 0.18 }); break;
    case 'Wood': case 'WoodPlanks': m = new THREE.MeshStandardMaterial({ ...base, roughness: 0.85 }); break;
    case 'Grass': case 'Sand': case 'Slate': case 'Ground': case 'Rock': case 'Basalt':
      m = new THREE.MeshStandardMaterial({ ...base, roughness: 0.95 }); break;
    default: m = new THREE.MeshStandardMaterial(base);
  }
  if (tr > 0) { m.transparent = true; m.opacity = 1 - tr; m.depthWrite = tr < 0.5; }
  matCache[key] = m;
  return m;
}

// parts: [{t,s,p,r,c,m,tr}] in local space. Returns a Group.
export function buildParts(parts, scale = 1) {
  const g = new THREE.Group();
  for (const p of parts) {
    if (p.lid) continue; // blink eyelids are hidden in game except while blinking
    const mesh = new THREE.Mesh(geo(p.t), material(p.c, p.m, p.tr));
    mesh.scale.set(p.s[0] * scale, p.s[1] * scale, p.s[2] * scale);
    mesh.position.set(p.p[0] * scale, p.p[1] * scale, p.p[2] * scale);
    mesh.rotation.set(p.r[0] * D2R, p.r[1] * D2R, p.r[2] * D2R, 'XYZ');
    mesh.castShadow = p.m !== 'Neon' && !(p.tr > 0.6);
    mesh.receiveShadow = true;
    g.add(mesh);
  }
  return g;
}

export function buildCreature(models, id, scale = 1) {
  const d = models[id];
  const g = buildParts(d.parts, scale);
  g.userData.height = d.size[1] * scale;
  g.userData.size = d.size.map(v => v * scale);
  return g;
}

// one-liners for scene props
export const P = {
  E: (s, p, c, o = {}) => ({ t: 'E', s: Array.isArray(s) ? s : [s, s, s], p, c, r: o.r || [0, 0, 0], m: o.m || 'SmoothPlastic', tr: o.tr || 0 }),
  B: (s, p, c, o = {}) => ({ t: 'B', s, p, c, r: o.r || [0, 0, 0], m: o.m || 'SmoothPlastic', tr: o.tr || 0 }),
  C: (len, d, p, c, o = {}) => ({ t: 'C', s: [len, d, d], p, c, r: o.r || (o.axis === 'x' ? [0, 0, 0] : o.axis === 'z' ? [0, 90, 0] : [0, 0, 90]), m: o.m || 'SmoothPlastic', tr: o.tr || 0 }),
  W: (s, p, c, o = {}) => ({ t: 'W', s, p, c, r: o.r || [0, 0, 0], m: o.m || 'SmoothPlastic', tr: o.tr || 0 }),
};
