/* NOX · nxs — ядро «чёрное солнце» на three.js (корона Френеля + пепел), общий для экранов */
import * as THREE from '../../vendor/three/three.module.js';
import { reduced } from './core.js';
export function core3d(P, box, { ash = 500, orbit = [] } = {}) {
  let gl; try { gl = new THREE.WebGLRenderer({ antialias: true, alpha: true }); } catch { box.classList.add('nogl'); box.style.cssText += 'background:radial-gradient(circle,#050302 0 22%,#e8a254 23%,#e8a25433 34%,transparent 55%)'; return; }
  const sc = new THREE.Scene(), cam = new THREE.PerspectiveCamera(45, 1, .1, 60); cam.position.set(0, .35, 6);
  gl.setPixelRatio(Math.min(devicePixelRatio, 1.5)); box.append(gl.domElement); gl.domElement.setAttribute('aria-hidden', 'true');
  const sun = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 48), new THREE.MeshBasicMaterial({ color: 0x030201 })); sc.add(sun);
  const corona = new THREE.Mesh(new THREE.SphereGeometry(1.5, 64, 64), new THREE.ShaderMaterial({
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, uniforms: { t: { value: 0 } },
    vertexShader: 'varying vec3 n,p,v;void main(){n=normalize(normalMatrix*normal);p=position;vec4 m=modelViewMatrix*vec4(position,1.);v=-normalize(m.xyz);gl_Position=projectionMatrix*m;}',
    fragmentShader: 'uniform float t;varying vec3 n,p,v;void main(){float d=max(dot(n,v),0.);float r=smoothstep(0.,.75,d)*pow(1.-smoothstep(.70,.80,d),1.)+pow(d,3.)*.25*(1.-smoothstep(.72,.76,d));float a=atan(p.y,p.x);float f=.75+.25*sin(a*5.+t*.6+sin(a*3.-t*.37)*2.)*sin(a*11.-t*.23);gl_FragColor=vec4(vec3(1.,.62,.28)*r*f*1.5,r*f);}' }));
  sc.add(corona);
  const pos = new Float32Array(ash * 3); for (let i = 0; i < ash; i++) { const a = Math.random() * 6.283, r = 1.7 + Math.random() ** 2 * 2.6; pos.set([Math.cos(a) * r, (Math.random() - .5) * .35 * r, Math.sin(a) * r], i * 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const dust = new THREE.Points(g, new THREE.PointsMaterial({ color: 0xf3c77a, size: .022, transparent: true, opacity: .75 })); dust.rotation.x = .22; sc.add(dust);
  const moons = orbit.map((s, i) => { const m = new THREE.Mesh(new THREE.SphereGeometry(s, 20, 20), new THREE.MeshBasicMaterial({ color: i % 2 ? 0x8f4a1f : 0xe8a254 })); sc.add(m); return m; });
  const size = () => { const w = box.clientWidth || 300, ht = box.clientHeight || 300; gl.setSize(w, ht, false); gl.domElement.style.cssText = 'width:100%;height:100%;display:block;position:absolute;inset:0'; cam.aspect = w / ht; cam.position.z = w < ht ? 6 * ht / w * .8 : 6; cam.updateProjectionMatrix(); gl.render(sc, cam); };
  const ro = new ResizeObserver(size); ro.observe(box);
  P.raf((t) => { corona.material.uniforms.t.value = t; dust.rotation.y = t * .05; moons.forEach((m, i) => { const a = t * (.18 - i * .02) + i * 2.1, r = 2 + i * .4; m.position.set(Math.cos(a) * r, Math.sin(a) * .35, Math.sin(a) * r); }); gl.render(sc, cam); });
  if (reduced()) size();
  P.off(() => { ro.disconnect(); sc.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); }); gl.dispose(); gl.forceContextLoss(); gl.domElement.remove(); });
}
export { THREE };
