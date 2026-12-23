// slime3d.js — AAA WebGL2 PBR Translucent Soft-Body 3D Slime (Three.js + Real-Time Surface Wave Physics)

import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

export const SLIME_PRESETS = [
  {
    id: 'aqua',
    name: '深海凝膠',
    color: 0x7ef2ff,
    attenuationColor: 0x0088cc,
    causticColor: 0x22d3ee,
    rimColor: 0x38bdf8,
    dot: '#22d3ee'
  },
  {
    id: 'emerald',
    name: '翡翠史萊姆',
    color: 0x86ffbe,
    attenuationColor: 0x059669,
    causticColor: 0x34d399,
    rimColor: 0x4ade80,
    dot: '#10b981'
  },
  {
    id: 'lemon',
    name: '淺檸檬黃',
    color: 0xfff8c4,
    attenuationColor: 0xfde047,
    causticColor: 0xfef08a,
    rimColor: 0xfef08a,
    dot: '#fef08a'
  },
  {
    id: 'pink',
    name: '櫻花粉',
    color: 0xffd6e9,
    attenuationColor: 0xf472b6,
    causticColor: 0xf9a8d4,
    rimColor: 0xf9a8d4,
    dot: '#f9a8d4'
  },
  {
    id: 'amethyst',
    name: '紫晶凝膠',
    color: 0xd8b4fe,
    attenuationColor: 0x6d28d9,
    causticColor: 0xa855f7,
    rimColor: 0xc084fc,
    dot: '#a855f7'
  }
];

function createFloorTexture(isDay) {
  const size = 512;
  const c = document.createElement('canvas');
  c.width = size;
  c.height = size;
  const ctx = c.getContext('2d');

  if (isDay) {
    // Comfortable mid-tone architectural concrete grid floor (zero glare, strong shadow contrast)
    ctx.fillStyle = '#9aa8b8';
    ctx.fillRect(0, 0, size, size);

    const tile = 64;
    ctx.fillStyle = '#8f9eb0';
    for (let y = 0; y < size; y += tile) {
      for (let x = 0; x < size; x += tile) {
        if (((x / tile) + (y / tile)) % 2 === 0) {
          ctx.fillRect(x, y, tile, tile);
        }
      }
    }

    // Fine sub-grid lines
    ctx.strokeStyle = 'rgba(30, 41, 59, 0.22)';
    ctx.lineWidth = 1;
    for (let p = 0; p <= size; p += 32) {
      ctx.beginPath(); ctx.moveTo(p, 0); ctx.lineTo(p, size); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, p); ctx.lineTo(size, p); ctx.stroke();
    }

    // Crisp major modeling grid lines
    ctx.strokeStyle = 'rgba(15, 23, 42, 0.50)';
    ctx.lineWidth = 2;
    for (let p = 0; p <= size; p += 64) {
      ctx.beginPath(); ctx.moveTo(p, 0); ctx.lineTo(p, size); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, p); ctx.lineTo(size, p); ctx.stroke();
    }
  } else {
    // Deep dramatic dark-slate 3D modeling grid floor (high-contrast night studio)
    ctx.fillStyle = '#0c111d';
    ctx.fillRect(0, 0, size, size);

    const tile = 64;
    ctx.fillStyle = '#111827';
    for (let y = 0; y < size; y += tile) {
      for (let x = 0; x < size; x += tile) {
        if (((x / tile) + (y / tile)) % 2 === 0) {
          ctx.fillRect(x, y, tile, tile);
        }
      }
    }

    // Fine sub-grid lines
    ctx.strokeStyle = 'rgba(100, 116, 139, 0.16)';
    ctx.lineWidth = 1;
    for (let p = 0; p <= size; p += 32) {
      ctx.beginPath(); ctx.moveTo(p, 0); ctx.lineTo(p, size); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, p); ctx.lineTo(size, p); ctx.stroke();
    }

    // Clear, crisp major modeling grid lines visible in dark night mode
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.36)';
    ctx.lineWidth = 2;
    for (let p = 0; p <= size; p += 64) {
      ctx.beginPath(); ctx.moveTo(p, 0); ctx.lineTo(p, size); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, p); ctx.lineTo(size, p); ctx.stroke();
    }
  }

  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(14, 14);
  tex.anisotropy = 8;
  return tex;
}

function createCausticTexture() {
  const size = 256;
  const c = document.createElement('canvas');
  c.width = size;
  c.height = size;
  const ctx = c.getContext('2d');
  const cx = size * 0.5;
  const g = ctx.createRadialGradient(cx, cx, 8, cx, cx, cx);
  g.addColorStop(0, 'rgba(255, 255, 255, 0.72)');
  g.addColorStop(0.45, 'rgba(255, 255, 255, 0.28)');
  g.addColorStop(0.78, 'rgba(255, 255, 255, 0.08)');
  g.addColorStop(1, 'rgba(255, 255, 255, 0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, size, size);
  return new THREE.CanvasTexture(c);
}

export class RealisticSlime3D {
  constructor(canvas) {
    this.canvas = canvas;
    this.presetIndex = 0;

    // 1. WebGL2 Renderer tuned for high FPS (60-144fps) with ACES Filmic Tone Mapping
    this.renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      powerPreference: 'high-performance'
    });
    this.lowTierGPU = false;
    try {
      const gl = this.renderer.getContext();
      const ext = gl.getExtension('WEBGL_debug_renderer_info');
      const ren = ext ? String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) || '') : '';
      if (/swiftshader|llvmpipe|software|basic render|microsoft basic/i.test(ren) || /Android|iPhone|iPad|iPod/i.test(navigator.userAgent || '')) {
        this.lowTierGPU = true;
      }
    } catch (_) {}

    this.renderer.setPixelRatio(this.lowTierGPU ? 1.0 : Math.min(window.devicePixelRatio || 1, 1.25));
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.18;
    this.renderer.shadowMap.enabled = !this.lowTierGPU;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    // Lightweight transmission pass: visually glossy through curved gel, 6x faster GPU!
    this.renderer.transmissionResolutionScale = 0.35;
    this.slowFrames = 0;
    this.frameIdx = 0;

    // 2. Scene & Studio HDR Environment (gives crisp wet reflections on slime!)
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x060912);
    this.scene.fog = new THREE.FogExp2(0x060912, 0.044);

    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.035).texture;
    pmrem.dispose();

    // 3. Camera (auto-adapts distance for portrait mobile & desktop widescreen)
    this.camera = new THREE.PerspectiveCamera(38, window.innerWidth / window.innerHeight, 0.1, 60);
    this.updateCameraFraming();

    // 4. Dramatic Studio 3-Point Lighting (deep shadows + strong Day/Night contrast)
    this.isDayMode = false;
    this.ambientLight = new THREE.AmbientLight(0x93c5fd, 0.16);
    this.scene.add(this.ambientLight);

    this.keyLight = new THREE.SpotLight(0xfff7ed, 62, 24, Math.PI * 0.27, 0.55, 1.4);
    this.keyLight.position.set(3.8, 7.0, 4.0);
    this.keyLight.castShadow = true;
    this.keyLight.shadow.mapSize.set(512, 512);
    this.keyLight.shadow.bias = -0.0004;
    this.keyLight.shadow.radius = 3;
    this.scene.add(this.keyLight);

    this.rimLight = new THREE.DirectionalLight(0x38bdf8, 3.4);
    this.rimLight.position.set(-4.5, 3.6, -3.8);
    this.scene.add(this.rimLight);

    this.fillLight = new THREE.DirectionalLight(0xc7d2fe, 0.45);
    this.fillLight.position.set(-3.8, 1.8, 4.0);
    this.scene.add(this.fillLight);

    // 5. Reflective 3D Grid Studio Floor (pre-cached Day & Night grid textures)
    this.nightFloorTex = createFloorTexture(false);
    this.dayFloorTex = createFloorTexture(true);
    this.floorMat = new THREE.MeshStandardMaterial({
      map: this.nightFloorTex,
      roughness: 0.32,
      metalness: 0.14,
      envMapIntensity: 0.65
    });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), this.floorMat);
    floor.rotation.x = -Math.PI * 0.5;
    floor.receiveShadow = true;
    this.scene.add(floor);

    // 6. Dynamic Refractive Caustic Pool under the slime
    this.causticMat = new THREE.MeshBasicMaterial({
      map: createCausticTexture(),
      color: SLIME_PRESETS[0].causticColor,
      transparent: true,
      opacity: 0.52,
      blending: THREE.AdditiveBlending,
      depthWrite: false
    });
    this.causticMesh = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 3.4), this.causticMat);
    this.causticMesh.rotation.x = -Math.PI * 0.5;
    this.causticMesh.position.y = 0.008;
    this.scene.add(this.causticMesh);

    // 7. High-Resolution Soft-Body 3D Slime Mesh
    this.buildSlime();

    // 8. Interaction State (3D Raycasting + Drag Plane)
    this.raycaster = new THREE.Raycaster();
    this.ndc = new THREE.Vector2(99, 99);
    this.prevNdc = new THREE.Vector2(99, 99);
    this.pointerInside = false;
    this.dragPlane = new THREE.Plane();
    this.isDragging = false;
    this.dragStartScreen = new THREE.Vector2();
    this.dragMoved = false;
    this.grabLocalPoint = new THREE.Vector3();
    this.grabWorldTarget = new THREE.Vector3();
    this.lastHitWorld = new THREE.Vector3();
    this.tmpVec = new THREE.Vector3();
    this.tmpVec2 = new THREE.Vector3();
    this.tmpVec3 = new THREE.Vector3();
    this.centerRef = new THREE.Vector3(0, 0.72, 0);
    this.floorPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
    this.prevGrabWorld = new THREE.Vector3();
    this.flingVel = new THREE.Vector3();

    this.onInteract = null;
    this.bindEvents();

    this.time = 0;
    this.lastTime = performance.now();
    requestAnimationFrame((t) => this.animate(t));
  }

  buildSlime() {
    // Detail 3 merged icosahedron (642 vertices) -> 4x faster CPU physics & smooth PBR shading!
    const rawGeo = new THREE.IcosahedronGeometry(1.22, 3);
    rawGeo.deleteAttribute('uv');
    rawGeo.deleteAttribute('normal');
    const baseGeo = mergeVertices(rawGeo, 1e-4);
    rawGeo.dispose();

    const posAttr = baseGeo.attributes.position;
    const count = posAttr.count;

    // Shape into an organic, gravity-settled gelatinous dome resting flush at y = 0
    this.restPos = new Float32Array(count * 3);
    this.disp = new Float32Array(count * 3);
    this.vel = new Float32Array(count * 3);

    for (let i = 0; i < count; i++) {
      let x = posAttr.getX(i);
      let y = posAttr.getY(i);
      let z = posAttr.getZ(i);

      // Flatten bottom gently, widen skirt slightly, round dome top
      const ny = y / 1.22; // -1 to 1
      const skirt = ny < 0 ? 1.0 + Math.abs(ny) * 0.24 : 1.0 - ny * 0.06;
      x *= skirt;
      z *= skirt;
      if (ny < 0) {
        y = -Math.pow(Math.abs(ny), 0.72) * 0.76;
      } else {
        y = ny * 1.08;
      }
      // Shift so bottom sits at local y = 0
      y += 0.76;

      this.restPos[i * 3] = x;
      this.restPos[i * 3 + 1] = y;
      this.restPos[i * 3 + 2] = z;
      posAttr.setXYZ(i, x, y, z);
    }

    baseGeo.computeVertexNormals();

    // Build fast vertex adjacency list directly on indexed vertices (zero duplication!)
    this.neighbors = this.buildAdjacency(baseGeo);

    // Photorealistic PBR Wet Gelatin Material
    const preset = SLIME_PRESETS[this.presetIndex];
    this.slimeMat = new THREE.MeshPhysicalMaterial({
      color: preset.color,
      transmission: this.lowTierGPU ? 0.0 : 0.94,
      opacity: this.lowTierGPU ? 0.74 : 1,
      transparent: true,
      ior: 1.44,
      thickness: 2.6,
      attenuationColor: new THREE.Color(preset.attenuationColor),
      attenuationDistance: 1.65,
      roughness: 0.04,
      metalness: 0.0,
      clearcoat: 1.0,
      clearcoatRoughness: 0.02,
      iridescence: this.lowTierGPU ? 0.0 : 0.32,
      iridescenceIOR: 1.32,
      envMapIntensity: this.lowTierGPU ? 2.15 : 1.85
    });

    this.slimeGroup = new THREE.Group();
    this.slimeMesh = new THREE.Mesh(baseGeo, this.slimeMat);
    this.slimeMesh.castShadow = true;
    this.slimeMesh.receiveShadow = true;
    this.slimeGroup.add(this.slimeMesh);

    // Internal suspended glossy micro-bubbles anchored to live deformed gel (never escape body!)
    const bubbleCount = 36;
    const bubbleGeo = new THREE.SphereGeometry(1, 8, 8);
    const bubbleMat = new THREE.MeshStandardMaterial({
      color: 0xe0f7ff,
      emissive: 0x38bdf8,
      emissiveIntensity: 0.25,
      roughness: 0.05,
      metalness: 0.85,
      envMapIntensity: 2.0
    });
    this.bubbleMesh = new THREE.InstancedMesh(bubbleGeo, bubbleMat, bubbleCount);
    this.bubbleData = [];
    const coreY = 0.72;
    for (let i = 0; i < bubbleCount; i++) {
      // Pick a random surface vertex ray and place bubble safely inside (22%..66% along ray)
      const anchorIdx = Math.floor((i / bubbleCount) * this.uniqueCount + Math.random() * 17) % this.uniqueCount;
      const a3 = anchorIdx * 3;
      const dx = this.uRest[a3];
      const dy = this.uRest[a3 + 1] - coreY;
      const dz = this.uRest[a3 + 2];
      const frac = 0.22 + Math.cbrt(Math.random()) * 0.44;
      const bx = dx * frac;
      const by = Math.max(0.20, coreY + dy * frac);
      const bz = dz * frac;
      this.bubbleData.push({
        anchorIdx,
        frac,
        base: new THREE.Vector3(bx, by, bz),
        scale: 0.02 + Math.random() * 0.044,
        phase: Math.random() * Math.PI * 2,
        speed: 0.6 + Math.random() * 1.0
      });
    }
    this.slimeGroup.add(this.bubbleMesh);
    this.scene.add(this.slimeGroup);

    // Whole-body physics state
    this.bodyPos = new THREE.Vector3(0, 0, 0);
    this.bodyVel = new THREE.Vector3(0, 0, 0);
    this.squashY = 1.0;
    this.squashVel = 0.0;
    this.pendingBounce = 0.0;
    this.dummyObj = new THREE.Object3D();
  }

  buildAdjacency(geo) {
    const count = geo.attributes.position.count;
    const index = geo.index;

    this.uniqueCount = count;
    this.uRest = this.restPos;
    this.uDisp = this.disp;
    this.uVel = this.vel;

    const adjSets = Array.from({ length: count }, () => new Set());
    const triCount = index.count / 3;
    for (let t = 0; t < triCount; t++) {
      const i0 = index.getX(t * 3);
      const i1 = index.getX(t * 3 + 1);
      const i2 = index.getX(t * 3 + 2);
      adjSets[i0].add(i1); adjSets[i0].add(i2);
      adjSets[i1].add(i0); adjSets[i1].add(i2);
      adjSets[i2].add(i0); adjSets[i2].add(i1);
    }

    // Flatten into cache-friendly Int32Arrays (zero nested array overhead per frame!)
    let total = 0;
    for (let i = 0; i < count; i++) total += adjSets[i].size;
    this.nbOffsets = new Int32Array(count + 1);
    this.nbIndices = new Int32Array(total);
    let cursor = 0;
    for (let i = 0; i < count; i++) {
      this.nbOffsets[i] = cursor;
      for (const nb of adjSets[i]) {
        this.nbIndices[cursor++] = nb;
      }
    }
    this.nbOffsets[count] = cursor;
    return null;
  }

  setDayMode(isDay) {
    this.isDayMode = Boolean(isDay);
    if (this.isDayMode) {
      // Balanced, eye-comfortable sunlit concrete studio (no glare, rich shadow contrast)
      this.scene.background.setHex(0x8e9dad);
      this.scene.fog.color.setHex(0x8e9dad);
      this.scene.fog.density = 0.028;
      this.floorMat.map = this.dayFloorTex;
      this.floorMat.roughness = 0.52;
      this.floorMat.metalness = 0.04;
      this.floorMat.envMapIntensity = 0.32;
      this.floorMat.needsUpdate = true;

      this.ambientLight.color.setHex(0xf1f5f9);
      this.ambientLight.intensity = 0.28;
      this.keyLight.color.setHex(0xfff4e0);
      this.keyLight.intensity = 42;
      this.keyLight.position.set(4.6, 7.2, 4.2);
      this.rimLight.intensity = 1.45;
      this.fillLight.color.setHex(0x94a3b8);
      this.fillLight.intensity = 0.35;
      this.renderer.toneMappingExposure = 0.88;
      this.causticMat.blending = THREE.NormalBlending;
    } else {
      // Deep dramatic obsidian night studio with high-contrast rim lighting & crisp grid floor
      this.scene.background.setHex(0x060912);
      this.scene.fog.color.setHex(0x060912);
      this.scene.fog.density = 0.044;
      this.floorMat.map = this.nightFloorTex;
      this.floorMat.roughness = 0.32;
      this.floorMat.metalness = 0.14;
      this.floorMat.envMapIntensity = 0.65;
      this.floorMat.needsUpdate = true;

      this.ambientLight.color.setHex(0x93c5fd);
      this.ambientLight.intensity = 0.16;
      this.keyLight.color.setHex(0xfff7ed);
      this.keyLight.intensity = 62;
      this.keyLight.position.set(3.8, 7.0, 4.0);
      this.rimLight.intensity = 3.4;
      this.fillLight.color.setHex(0xc7d2fe);
      this.fillLight.intensity = 0.45;
      this.renderer.toneMappingExposure = 1.16;
      this.causticMat.blending = THREE.AdditiveBlending;
    }
    this.causticMat.needsUpdate = true;
    return this.isDayMode;
  }

  toggleDayMode() {
    return this.setDayMode(!this.isDayMode);
  }

  setPreset(index) {
    this.presetIndex = index % SLIME_PRESETS.length;
    const p = SLIME_PRESETS[this.presetIndex];
    this.slimeMat.color.setHex(p.color);
    this.slimeMat.attenuationColor.setHex(p.attenuationColor);
    this.causticMat.color.setHex(p.causticColor);
    this.rimLight.color.setHex(p.rimColor);
    // Gentle ripple on material change
    this.squashVel -= 2.2;
    return p;
  }

  dropBounce() {
    this.bodyPos.set(0, 2.2, 0);
    this.bodyVel.set(0, -0.5, 0);
    this.squashY = 1.08;
    this.squashVel = 0;
    this.pendingBounce = 0;
  }

  // Apply instant + elastic localized 3D Gaussian deformation at a local-space point
  applyLocalForce(localPt, forceVec, radius = 0.85, bulgeOutward = 0.0, directDispRatio = 0.0) {
    const r2 = radius * radius;
    const uCount = this.uniqueCount;
    for (let g = 0; g < uCount; g++) {
      const i3 = g * 3;
      const rx = this.uRest[i3];
      const ry = this.uRest[i3 + 1];
      const rz = this.uRest[i3 + 2];
      const dx = rx - localPt.x;
      const dy = ry - localPt.y;
      const dz = rz - localPt.z;
      const d2 = dx * dx + dy * dy + dz * dz;

      if (d2 < r2 * 2.5) {
        const w = Math.exp(-d2 / (r2 * 0.55));
        if (directDispRatio > 0) {
          // Immediate zero-lag surface response right under cursor!
          this.uDisp[i3] += (forceVec.x * w - this.uDisp[i3] * w) * directDispRatio;
          this.uDisp[i3 + 1] += (forceVec.y * w - this.uDisp[i3 + 1] * w) * directDispRatio;
          this.uDisp[i3 + 2] += (forceVec.z * w - this.uDisp[i3 + 2] * w) * directDispRatio;
          this.uVel[i3] += forceVec.x * w * 4.5;
          this.uVel[i3 + 1] += forceVec.y * w * 4.5;
          this.uVel[i3 + 2] += forceVec.z * w * 4.5;
        } else {
          this.uVel[i3] += forceVec.x * w;
          this.uVel[i3 + 1] += forceVec.y * w;
          this.uVel[i3 + 2] += forceVec.z * w;
        }
      } else if (bulgeOutward > 0.001) {
        const cx = rx;
        const cy = ry - 0.72;
        const cz = rz;
        const len = Math.hypot(cx, cy, cz) || 1;
        this.uVel[i3] += (cx / len) * bulgeOutward;
        this.uVel[i3 + 1] += (cy / len) * bulgeOutward * 0.6;
        this.uVel[i3 + 2] += (cz / len) * bulgeOutward;
      }
    }
  }

  updateCameraFraming() {
    const aspect = window.innerWidth / Math.max(1, window.innerHeight);
    this.camera.aspect = aspect;
    // Pull camera back on portrait phones so the full slime & bounce fit comfortably
    const zDist = aspect < 0.85 ? Math.min(9.5, 6.2 / Math.max(0.62, aspect * 1.12)) : 6.2;
    const yPos = aspect < 0.85 ? 2.85 : 2.55;
    this.camera.position.set(0, yPos, zDist);
    this.camera.lookAt(0, 0.85, 0);
    this.camera.updateProjectionMatrix();
  }

  bindEvents() {
    window.addEventListener('resize', () => {
      this.updateCameraFraming();
      this.renderer.setSize(window.innerWidth, window.innerHeight);
    });

    const updateNdc = (e) => {
      const rect = this.canvas.getBoundingClientRect();
      this.prevNdc.copy(this.ndc);
      this.ndc.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      this.ndc.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    };

    this.canvas.addEventListener('pointerenter', (e) => {
      this.pointerInside = true;
      updateNdc(e);
      this.prevNdc.copy(this.ndc);
    });

    this.canvas.addEventListener('pointerleave', () => {
      this.pointerInside = false;
    });

    this.canvas.addEventListener('pointerdown', (e) => {
      updateNdc(e);
      this.pointerInside = true;
      if (this.onInteract) this.onInteract();

      this.raycaster.setFromCamera(this.ndc, this.camera);
      const hits = this.raycaster.intersectObject(this.slimeMesh, false);
      if (hits.length > 0) {
        const hit = hits[0];
        this.isDragging = true;
        this.dragMoved = false;
        this.dragStartScreen.set(e.clientX, e.clientY);
        this.grabLocalPoint.copy(hit.point);
        this.slimeGroup.worldToLocal(this.grabLocalPoint);
        this.grabWorldTarget.copy(hit.point);
        this.prevGrabWorld.copy(hit.point);
        this.flingVel.set(0, 0, 0);

        // Create drag plane facing camera through hit point
        this.camera.getWorldDirection(this.tmpVec);
        this.dragPlane.setFromNormalAndCoplanarPoint(this.tmpVec.negate(), hit.point);
        this.canvas.setPointerCapture(e.pointerId);
      } else {
        // Click studio floor -> bouncy slime hop toward that spot!
        if (this.raycaster.ray.intersectPlane(this.floorPlane, this.tmpVec)) {
          this.tmpVec.x = Math.max(-2.6, Math.min(2.6, this.tmpVec.x));
          this.tmpVec.z = Math.max(-1.8, Math.min(1.8, this.tmpVec.z));
          const dx = this.tmpVec.x - this.bodyPos.x;
          const dz = this.tmpVec.z - this.bodyPos.z;
          this.bodyVel.x = dx * 2.5;
          this.bodyVel.z = dz * 2.5;
          this.bodyVel.y = 6.2;
          this.squashVel += 7.5;
        }
      }
    });

    this.canvas.addEventListener('pointermove', (e) => {
      updateNdc(e);
      this.pointerInside = true;

      if (this.isDragging) {
        if (Math.hypot(e.clientX - this.dragStartScreen.x, e.clientY - this.dragStartScreen.y) > 5) {
          this.dragMoved = true;
        }
        this.raycaster.setFromCamera(this.ndc, this.camera);
        this.raycaster.ray.intersectPlane(this.dragPlane, this.grabWorldTarget);
        this.grabWorldTarget.y = Math.max(0.08, Math.min(3.4, this.grabWorldTarget.y));
        this.grabWorldTarget.x = Math.max(-3.2, Math.min(3.2, this.grabWorldTarget.x));
        this.grabWorldTarget.z = Math.max(-2.4, Math.min(2.4, this.grabWorldTarget.z));
      }
    });

    const onUp = (e) => {
      if (this.isDragging) {
        if (!this.dragMoved) {
          // Instant snappy poke dent right where user tapped!
          this.tmpVec.copy(this.grabLocalPoint).sub(this.centerRef).normalize().multiplyScalar(-0.42);
          this.applyLocalForce(this.grabLocalPoint, this.tmpVec, 0.82, 1.4, 0.55);
          this.squashVel -= 5.4;
        } else {
          // Elastic snap-back & fling momentum!
          this.bodyVel.addScaledVector(this.flingVel, 0.52);
          this.squashVel += 4.8;
        }
        this.isDragging = false;
        try { this.canvas.releasePointerCapture(e.pointerId); } catch (_) {}
      }
    };

    this.canvas.addEventListener('pointerup', onUp);
    this.canvas.addEventListener('pointercancel', onUp);
  }

  updatePhysics(dt) {
    // 1. Whole-body gravity, two-phase contact compression -> elastic rebound
    const gravity = -15.5;
    if (this.isDragging) {
      this.pendingBounce = 0;
      this.flingVel.subVectors(this.grabWorldTarget, this.prevGrabWorld).divideScalar(Math.max(dt, 0.008));
      this.flingVel.clampLength(0, 11);
      this.prevGrabWorld.copy(this.grabWorldTarget);

      const desiredX = this.grabWorldTarget.x - this.grabLocalPoint.x;
      const desiredY = Math.max(0, this.grabWorldTarget.y - this.grabLocalPoint.y);
      const desiredZ = this.grabWorldTarget.z - this.grabLocalPoint.z;
      this.bodyVel.x += (desiredX - this.bodyPos.x) * 38 * dt;
      this.bodyVel.y += (desiredY - this.bodyPos.y) * 38 * dt;
      this.bodyVel.z += (desiredZ - this.bodyPos.z) * 38 * dt;
      this.bodyVel.multiplyScalar(Math.pow(0.03, dt));
    } else {
      // Only apply gravity when airborne (not during floor compression phase)
      if (this.bodyPos.y > 0 || this.bodyVel.y > 0) {
        this.bodyVel.y += gravity * dt;
      }
      const drag = this.bodyPos.y <= 0.001 ? 0.08 : 0.45;
      this.bodyVel.x *= Math.pow(drag, dt);
      this.bodyVel.z *= Math.pow(drag, dt);
    }

    this.bodyPos.addScaledVector(this.bodyVel, dt);

    // Phase 1: Floor impact -> stick & compress smoothly, storing elastic rebound energy
    if (this.bodyPos.y < 0) {
      const impact = -this.bodyVel.y;
      this.bodyPos.y = 0;
      this.bodyVel.y = 0;
      if (impact > 1.1) {
        // Proportional smooth compression (never slams violently into clamp)
        this.squashVel = -Math.min(6.8, impact * 0.78);
        // Natural gelatin restitution: ~46% velocity rebound (first bounce ~21% height, then settles into wobble)
        this.pendingBounce = impact > 1.9 ? Math.min(5.2, impact * 0.46) : 0;
        // Subtle radial surface ripple at base on impact
        this.tmpVec.set(0, 0.15, 0);
        this.tmpVec2.set(0, -Math.min(4.2, impact * 0.42), 0);
        this.applyLocalForce(this.tmpVec, this.tmpVec2, 1.15, Math.min(0.9, impact * 0.1));
      }
    }

    // Bouncy invisible stage walls
    if (this.bodyPos.x < -2.8) { this.bodyPos.x = -2.8; this.bodyVel.x = Math.abs(this.bodyVel.x) * 0.55; this.squashVel += 1.6; }
    else if (this.bodyPos.x > 2.8) { this.bodyPos.x = 2.8; this.bodyVel.x = -Math.abs(this.bodyVel.x) * 0.55; this.squashVel += 1.6; }
    if (this.bodyPos.z < -2.0) { this.bodyPos.z = -2.0; this.bodyVel.z = Math.abs(this.bodyVel.z) * 0.55; this.squashVel += 1.6; }
    else if (this.bodyPos.z > 2.0) { this.bodyPos.z = 2.0; this.bodyVel.z = -Math.abs(this.bodyVel.z) * 0.55; this.squashVel += 1.6; }

    // Natural spring-damper for squashY (airborne gently elongates with fall/rise speed)
    const airborneTarget = this.bodyPos.y > 0.04
      ? 1.0 + Math.min(0.16, Math.abs(this.bodyVel.y) * 0.02)
      : 1.0;
    const squashStiff = 92;
    const squashDamp = 3.1;
    const squashForce = (airborneTarget - this.squashY) * squashStiff - this.squashVel * squashDamp;
    this.squashVel += squashForce * dt;
    this.squashY = Math.max(0.56, Math.min(1.28, this.squashY + this.squashVel * dt));

    // Phase 2: Release stored elastic bounce right as the slime springs back up off the floor!
    if (this.pendingBounce > 0 && this.bodyPos.y <= 0.001 && this.squashVel > 0 && this.squashY >= 0.90) {
      this.bodyVel.y = this.pendingBounce;
      this.pendingBounce = 0;
      this.squashVel = Math.min(this.squashVel, 3.6);
    }

    // Volume preservation: V = sx * sy * sz = 1 => sx = sz = 1 / sqrt(sy)
    const invSqrtY = 1.0 / Math.sqrt(this.squashY);
    this.slimeGroup.position.copy(this.bodyPos);
    this.slimeGroup.scale.set(invSqrtY, this.squashY, invSqrtY);

    // 2. Instant Zero-Lag 3D Surface Interaction (Hover Rub OR Pinch-Stretch!)
    if (this.isDragging) {
      this.tmpVec.copy(this.grabWorldTarget);
      this.slimeGroup.worldToLocal(this.tmpVec);
      const pullVec = this.tmpVec2.subVectors(this.tmpVec, this.grabLocalPoint);
      const maxStretch = 1.45;
      if (pullVec.length() > maxStretch) pullVec.setLength(maxStretch);
      // Direct position follow (0.45) + velocity -> instant, zero-lag elastic stretch!
      this.applyLocalForce(this.grabLocalPoint, pullVec, 0.85, 0.0, 0.45);
    } else if (this.pointerInside) {
      const moveSpeed = this.ndc.distanceTo(this.prevNdc) / Math.max(dt, 0.008);
      if (moveSpeed > 0.02) {
        this.raycaster.setFromCamera(this.ndc, this.camera);
        const hits = this.raycaster.intersectObject(this.slimeMesh, false);
        if (hits.length > 0) {
          const hit = hits[0];
          this.tmpVec.copy(hit.point);
          this.slimeGroup.worldToLocal(this.tmpVec);

          // Immediate localized dent directly under cursor + lively gel wave!
          const dentDepth = Math.min(0.32, 0.14 + moveSpeed * 0.04);
          this.tmpVec2.copy(hit.face.normal).multiplyScalar(-dentDepth);
          this.tmpVec2.x += (this.ndc.x - this.prevNdc.x) * 1.4;
          this.tmpVec2.y += (this.ndc.y - this.prevNdc.y) * 1.4;
          this.applyLocalForce(this.tmpVec, this.tmpVec2, 0.72, Math.min(1.0, moveSpeed * 0.18) * dt * 28, 0.42);
        }
      }
      this.prevNdc.copy(this.ndc);
    }

    // 3. Cache-Friendly Flat-Array Spring + Fast, Snappy Gelatinous Surface Waves
    const uCount = this.uniqueCount;
    const uDisp = this.uDisp;
    const uVel = this.uVel;
    const uRest = this.uRest;
    const nbOffsets = this.nbOffsets;
    const nbIndices = this.nbIndices;

    // Snappy, immediate spring response + lively jelly wobble!
    const stiffness = 78.0;
    const neighborK = 92.0;
    const damping = 2.05;

    for (let g = 0; g < uCount; g++) {
      const i3 = g * 3;
      const dx = uDisp[i3];
      const dy = uDisp[i3 + 1];
      const dz = uDisp[i3 + 2];

      const start = nbOffsets[g];
      const end = nbOffsets[g + 1];
      const nbLen = end - start;
      let ax = 0, ay = 0, az = 0;
      for (let k = start; k < end; k++) {
        const n3 = nbIndices[k] * 3;
        ax += uDisp[n3];
        ay += uDisp[n3 + 1];
        az += uDisp[n3 + 2];
      }
      if (nbLen > 0) {
        const inv = 1 / nbLen;
        ax = ax * inv - dx;
        ay = ay * inv - dy;
        az = az * inv - dz;
      }

      uVel[i3] += (-dx * stiffness + ax * neighborK - uVel[i3] * damping) * dt;
      uVel[i3 + 1] += (-dy * stiffness + ay * neighborK - uVel[i3 + 1] * damping) * dt;
      uVel[i3 + 2] += (-dz * stiffness + az * neighborK - uVel[i3 + 2] * damping) * dt;
    }

    // Integrate vertex displacements directly on indexed mesh & keep flush above floor
    const posAttr = this.slimeMesh.geometry.attributes.position;
    const posArr = posAttr.array;
    const breath = Math.sin(this.time * 2.1) * 0.022;
    const localFloor = -this.bodyPos.y / this.squashY;
    const bXZ = 1 - breath * 0.5;
    const bY = 1 + breath;

    for (let g = 0; g < uCount; g++) {
      const i3 = g * 3;
      uDisp[i3] += uVel[i3] * dt;
      uDisp[i3 + 1] += uVel[i3 + 1] * dt;
      uDisp[i3 + 2] += uVel[i3 + 2] * dt;

      // Soft displacement clamp so extreme snap-backs stay organic and never invert
      const dLenSq = uDisp[i3] * uDisp[i3] + uDisp[i3 + 1] * uDisp[i3 + 1] + uDisp[i3 + 2] * uDisp[i3 + 2];
      if (dLenSq > 0.64) {
        const s = 0.8 / Math.sqrt(dLenSq);
        uDisp[i3] *= s;
        uDisp[i3 + 1] *= s;
        uDisp[i3 + 2] *= s;
      }

      const fx = uRest[i3] * bXZ + uDisp[i3];
      let fy = uRest[i3 + 1] * bY + uDisp[i3 + 1];
      const fz = uRest[i3 + 2] * bXZ + uDisp[i3 + 2];

      if (fy < localFloor) {
        fy = localFloor;
        if (uVel[i3 + 1] < 0) uVel[i3 + 1] *= -0.45;
        uDisp[i3 + 1] = fy - uRest[i3 + 1];
      }

      posArr[i3] = fx;
      posArr[i3 + 1] = fy;
      posArr[i3 + 2] = fz;
    }

    posAttr.needsUpdate = true;
    if (!this.lowTierGPU || (this.frameIdx % 2 === 0)) {
      this.slimeMesh.geometry.computeVertexNormals();
    }

    // 4. Update Internal Suspended Micro-Bubbles (strictly contained inside live deformed gel!)
    const coreY = 0.72 * bY;
    for (let i = 0; i < this.bubbleData.length; i++) {
      const b = this.bubbleData[i];
      const a3 = b.anchorIdx * 3;
      // Live deformed surface point along this bubble's ray
      const sx = posArr[a3];
      const sy = posArr[a3 + 1];
      const sz = posArr[a3 + 2];

      // Position bubble along the live core -> surface ray + tiny internal drift
      const driftX = Math.sin(this.time * b.speed + b.phase) * 0.025;
      const driftY = Math.cos(this.time * b.speed * 0.8 + b.phase) * 0.025;
      const driftZ = Math.sin(this.time * b.speed * 0.6 + b.phase) * 0.025;

      let rx = sx * b.frac + driftX;
      let ry = (sy - coreY) * b.frac + driftY;
      let rz = sz * b.frac + driftZ;

      // Hard radial containment: never exceed (live surface radius - bubble radius - margin)
      const surfDist = Math.hypot(sx, sy - coreY, sz);
      const maxDist = Math.max(0.05, surfDist - b.scale - 0.16);
      const curDist = Math.hypot(rx, ry, rz);
      if (curDist > maxDist && curDist > 0.0001) {
        const k = maxDist / curDist;
        rx *= k;
        ry *= k;
        rz *= k;
      }

      const by = Math.max(localFloor + b.scale + 0.08, coreY + ry);
      this.dummyObj.position.set(rx, by, rz);
      this.dummyObj.scale.setScalar(b.scale);
      this.dummyObj.updateMatrix();
      this.bubbleMesh.setMatrixAt(i, this.dummyObj.matrix);
    }
    this.bubbleMesh.instanceMatrix.needsUpdate = true;

    // 5. Update Dynamic Floor Caustic Pool
    const heightFactor = Math.max(0.25, 1.0 - this.bodyPos.y * 0.25);
    this.causticMesh.position.x = this.bodyPos.x;
    this.causticMesh.position.z = this.bodyPos.z;
    const cScale = invSqrtY * (0.95 + Math.sin(this.time * 2.4) * 0.03) * (1.15 - heightFactor * 0.15);
    this.causticMesh.scale.set(cScale, cScale, 1);
    this.causticMat.opacity = (this.isDayMode ? 0.30 : 0.48) * heightFactor;
  }

  enableFastGelMode() {
    if (this.lowTierGPU) return;
    this.lowTierGPU = true;
    this.renderer.setPixelRatio(1.0);
    this.renderer.shadowMap.enabled = false;
    if (this.slimeMat) {
      this.slimeMat.transmission = 0.0;
      this.slimeMat.opacity = 0.74;
      this.slimeMat.iridescence = 0.0;
      this.slimeMat.envMapIntensity = 2.15;
      this.slimeMat.needsUpdate = true;
    }
  }

  animate(now) {
    const rawMs = now - this.lastTime;
    const dt = Math.min(0.025, rawMs / 1000);
    this.lastTime = now;
    this.time += dt;
    this.frameIdx++;

    // Adaptive GPU watchdog: if sustained < 35 FPS on an office PC or phone, auto-switch to fast glossy gel!
    if (!this.lowTierGPU && this.frameIdx > 15) {
      if (rawMs > 29) {
        this.slowFrames++;
        if (this.slowFrames >= 14) this.enableFastGelMode();
      } else if (rawMs < 20 && this.slowFrames > 0) {
        this.slowFrames--;
      }
    }

    this.updatePhysics(dt);

    this.renderer.render(this.scene, this.camera);
    requestAnimationFrame((t) => this.animate(t));
  }
}
