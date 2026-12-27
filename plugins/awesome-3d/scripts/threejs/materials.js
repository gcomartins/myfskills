// Library materials for three.js, at their real size.
//
//   import * as THREE from 'three';
//   import { library } from './materials.js';
//   const lib = await library(THREE, '/3d/library', renderer);
//   mesh.material = await lib.get('oak', { size: [1.2, 0.6], turn: 90 });
//
// size is how large the surface covered by the 0..1 texture space is, in metres. The number of repeats follows from
// the real width in catalog.json. Fetch 1k or 2k maps for the web (`r3d.py get ... --res 1k`): 4k maps freeze phones.
// Serve the folder over http; file:// blocks textures. Give the scene an environment: without one, metal is black.

export async function library(THREE, base, renderer = null) {
  const res = await fetch(`${base}/catalog.json`);
  if (!res.ok) throw new Error(`no catalog.json at ${base}`);
  const catalog = await res.json();
  const loader = new THREE.TextureLoader();
  const sharp = renderer ? Math.min(8, renderer.capabilities.getMaxAnisotropy()) : 1;
  const slots = { color: 'map', normal: 'normalMap', roughness: 'roughnessMap', metalness: 'metalnessMap', ao: 'aoMap', opacity: 'alphaMap', emission: 'emissiveMap' };

  async function get(name, { size = null, width = null, turn = 0, tint = null, normal = 1, roughness = 1, physical = {} } = {}) {
    const m = catalog[name];
    if (!m || m.type !== 'material') throw new Error(`${name} is not a material in the library`);
    const real = width ?? m.width_m;
    if (size && !real) throw new Error(`${name}: the source gives no real width, pass { width } in metres`);
    const mat = new THREE.MeshPhysicalMaterial({ roughness, metalness: m.maps.metalness ? 1 : 0, ...physical });
    await Promise.all(Object.entries(slots).filter(([k]) => m.maps[k]).map(async ([k, slot]) => {
      const t = await loader.loadAsync(`${base}/${name}/${m.maps[k]}`);
      t.colorSpace = k === 'color' || k === 'emission' ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.anisotropy = sharp;
      t.center.set(0.5, 0.5);
      t.rotation = (turn * Math.PI) / 180;
      if (size) t.repeat.set(size[0] / real, size[1] / real);
      mat[slot] = t;
    }));
    if (mat.normalMap) mat.normalScale.set(normal, normal); // OpenGL normals: never flip green
    if (mat.emissiveMap) mat.emissive.set(0xffffff);
    if (mat.alphaMap) mat.transparent = true;
    if (tint) mat.color.set(tint);
    return mat;
  }
  return { catalog, get, names: Object.keys(catalog) };
}

// Colours that match the brand: call once, before the first render.
export function faithful(THREE, renderer) {
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.setPixelRatio(Math.min(globalThis.devicePixelRatio ?? 1, 1.8));
}
