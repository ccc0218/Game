/**
 * Digital Crispy Squishy Studio — Photorealistic Dual-Work 3D Interactive Engine
 *
 * Works included:
 *  #01 `strawberry_cake` — Photorealistic 3-layer chiffon sponge + wavy cream + 10 rosettes + dimpled strawberry
 *  #02 `cream_macaron`   — Photorealistic glossy meringue domes + 3D lacy feet + swirled thick buttercream
 *
 * Features:
 *  - Custom Photo-Studio Softbox PMREM Environment (eliminates flat CG shadows -> luminous macro photography!)
 *  - Dynamic Style / Flavor / Color selector menu tailored per active work
 *  - Real-time localized Voronoi crispy shell fracturing, spiderweb propagation, & desk-mat flake tumbling
 *  - Viscoelastic soft-body QQ deformation (+ macaron top-shell squash & cream-bulge physics!)
 *  - Completely distinct binaural ASMR sound banks for Cake vs. Macaron
 */

import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { AsmrAudioEngine } from "./audio-engine.js";

// =============================================================================
// 1. WORK CATALOG & DYNAMIC STYLE / FLAVOR PRESETS
// =============================================================================

const WORKS_CONFIG = {
  strawberry_cake: {
    id: "strawberry_cake",
    edition: "#04",
    icon: "🍓",
    title: "草莓千層蛋糕",
    subtitle: "糖霜脆皮・海綿蛋糕",
    glbUrl: "../assets/models/strawberry_crispy_cake.glb",
    metaUrl: "../assets/models/cake_metadata.json",
    integrityLabel: "完整度",
    styleMenuHeading: "🍰 選擇口味",
    mixerTitle: "🎧 草莓蛋糕",
    crispyVolLabel: "脆皮",
    squishVolLabel: "內層",
    testCrispyLabel: "▶ 脆皮",
    testSquishLabel: "▶ 內層",
    cameraPos: [2.78, 2.38, 3.22],
    cameraTarget: [0, 0.56, 0],
    defaultStyle: "creamy_white",
    styles: [
      {
        id: "creamy_white",
        name: "白巧脆皮",
        desc: "牛奶白巧・金黃海綿",
        swatch: "linear-gradient(135deg, #fffdf7 0%, #f3e4c8 100%)",
        shell: { color: 0xfdf5e6, opacity: 0.96, roughness: 0.13, clearcoat: 1.0, sheenColor: 0xfff6e5 },
        spongeTint: 0xffffff,
        creamColor: 0xfffdf8,
        crumbColor: 0xfff6e6,
      },
      {
        id: "crystal_sugar",
        name: "透明冰糖霜",
        desc: "微透糖霜・焦糖海綿",
        swatch: "linear-gradient(135deg, #ffffff 0%, #f8e5b5 55%, #f5c9cf 100%)",
        shell: { color: 0xfffcf6, opacity: 0.42, roughness: 0.06, clearcoat: 1.0, sheenColor: 0xffffff },
        spongeTint: 0xffebc2,
        creamColor: 0xfff4dd,
        crumbColor: 0xfffdf8,
      },
      {
        id: "strawberry_choc",
        name: "草莓粉巧",
        desc: "草莓脆皮・粉紅莓果餡",
        swatch: "linear-gradient(135deg, #ffd4df 0%, #f69cb2 100%)",
        shell: { color: 0xffd2de, opacity: 0.96, roughness: 0.14, clearcoat: 1.0, sheenColor: 0xffeef2 },
        spongeTint: 0xffc6d4,
        creamColor: 0xffd9e4,
        crumbColor: 0xffd6e0,
      },
      {
        id: "uji_matcha",
        name: "宇治抹茶",
        desc: "抹茶脆殼・抹茶海綿餡",
        swatch: "linear-gradient(135deg, #d7e8b6 0%, #98be72 100%)",
        shell: { color: 0xc8dfa3, opacity: 0.96, roughness: 0.16, clearcoat: 0.95, sheenColor: 0xeaf5d8 },
        spongeTint: 0xbce08b,
        creamColor: 0xdcf0bd,
        crumbColor: 0xd0e4ad,
      },
    ],
  },

  cream_macaron: {
    id: "cream_macaron",
    edition: "#02",
    icon: "🩷",
    title: "奶油馬卡龍",
    subtitle: "蛋白酥殼・厚奶油",
    glbUrl: "../assets/models/cream_macaron.glb",
    metaUrl: "../assets/models/macaron_metadata.json",
    integrityLabel: "完整度",
    styleMenuHeading: "🩷 選擇口味",
    mixerTitle: "🎧 馬卡龍",
    crispyVolLabel: "脆皮",
    squishVolLabel: "內層",
    testCrispyLabel: "▶ 脆皮",
    testSquishLabel: "▶ 內層",
    cameraPos: [2.72, 1.98, 3.12],
    cameraTarget: [0, 0.58, 0],
    defaultStyle: "rose_raspberry",
    styles: [
      {
        id: "rose_raspberry",
        name: "玫瑰覆盆莓",
        desc: "粉紅酥殼・覆盆莓奶油",
        swatch: "linear-gradient(135deg, #fbc8d4 0%, #f19ab0 100%)",
        shellColor: 0xf7b9c8,
        footColor: 0xf1a1b5,
        crumbColor: 0xf5b1c2,
        creamColor: 0xffe0e9,
      },
      {
        id: "matcha_milk",
        name: "宇治抹茶",
        desc: "抹茶餅殼・濃抹奶霜",
        swatch: "linear-gradient(135deg, #cfe3ad 0%, #95bc72 100%)",
        shellColor: 0xb8d493,
        footColor: 0xa2c179,
        crumbColor: 0xb2cd8c,
        creamColor: 0xdcf0be,
      },
      {
        id: "seasalt_blueberry",
        name: "海鹽藍莓",
        desc: "粉藍外殼・藍莓紫奶霜",
        swatch: "linear-gradient(135deg, #c6e4fa 0%, #8bc2ed 100%)",
        shellColor: 0xaad4f5,
        footColor: 0x8ec0e8,
        crumbColor: 0x9ecbf0,
        creamColor: 0xd9d2ff,
      },
      {
        id: "lemon_passion",
        name: "檸檬百香",
        desc: "鵝黃酥殼・金黃檸檬凝乳",
        swatch: "linear-gradient(135deg, #fff0a8 0%, #f7d463 100%)",
        shellColor: 0xfce186,
        footColor: 0xf2cd5c,
        crumbColor: 0xf7d974,
        creamColor: 0xffe87a,
      },
      {
        id: "lavender_taro",
        name: "薰衣草芋泥",
        desc: "紫丁香殼・香濃芋泥餡",
        swatch: "linear-gradient(135deg, #e2d0f7 0%, #bfa0e6 100%)",
        shellColor: 0xd3b9f0,
        footColor: 0xbd9ce3,
        crumbColor: 0xc9ace8,
        creamColor: 0xdfcbff,
      },
      {
        id: "caramel_cocoa",
        name: "焦糖生巧",
        desc: "可可餅殼・濃黑巧內餡",
        swatch: "linear-gradient(135deg, #c79a79 0%, #8c5c3e 100%)",
        shellColor: 0xb88664,
        footColor: 0x9e6d4d,
        crumbColor: 0xaa7958,
        creamColor: 0x593422,
      },
    ],
  },

  tanghulu: {
    id: "tanghulu",
    edition: "#03",
    icon: "🍡",
    title: "冰糖葫蘆",
    subtitle: "玻璃糖衣・多汁鮮果",
    glbUrl: "../assets/models/tanghulu.glb",
    metaUrl: "../assets/models/tanghulu_metadata.json",
    integrityLabel: "完整度",
    styleMenuHeading: "🍡 選擇口味",
    mixerTitle: "🎧 冰糖葫蘆",
    crispyVolLabel: "脆皮",
    squishVolLabel: "內層",
    testCrispyLabel: "▶ 脆皮",
    testSquishLabel: "▶ 內層",
    cameraPos: [2.65, 1.55, 3.35],
    cameraTarget: [0, 0.96, 0],
    defaultStyle: "classic_strawberry",
    styles: [
      {
        id: "classic_strawberry",
        name: "經典草莓",
        desc: "紅寶石草莓・剔透糖衣",
        swatch: "linear-gradient(135deg, #ff5e6c 0%, #c71f37 65%, #fff5dc 100%)",
        fruitColors: [0xc41224, 0xcc1628, 0xbf1022, 0xd1182b],
        berryMask: [true, true, true, true],
        showCalyx: true,
        shellColor: 0xfffaf0,
        shellOpacity: 0.16,
        initialCrackRatio: 0.0,
        crumbColor: 0xfff8ea,
      },
      {
        id: "shine_muscat",
        name: "麝香葡萄",
        desc: "翡翠葡萄・水晶糖衣",
        swatch: "linear-gradient(135deg, #c7f07b 0%, #6eb83b 100%)",
        fruitColors: [0x82c946, 0x8cd14f, 0x7ec443, 0x91d656],
        berryMask: [false, false, false, false],
        showCalyx: false,
        shellColor: 0xf8fff0,
        shellOpacity: 0.26,
        initialCrackRatio: 0.0,
        crumbColor: 0xf5ffe8,
      },
      {
        id: "mixed_fruit",
        name: "綜合水果",
        desc: "草莓・橘・葡萄・藍莓",
        swatch: "linear-gradient(135deg, #e83b4a 0%, #ff9b26 36%, #83cc49 70%, #5852b5 100%)",
        fruitColors: [0x524fb0, 0x82ca47, 0xff9224, 0xe02b3c],
        berryMask: [false, false, false, true],
        showCalyx: true,
        shellColor: 0xfffcf5,
        shellOpacity: 0.27,
        initialCrackRatio: 0.0,
        crumbColor: 0xfff9ee,
      },
      {
        id: "classic_hawthorn",
        name: "古早紅山楂",
        desc: "深紅山楂・微冰裂紋",
        swatch: "linear-gradient(135deg, #c92a2a 0%, #8a1616 70%, #ffd88a 100%)",
        fruitColors: [0xb32024, 0xbd2428, 0xb01e22, 0xc2272c],
        berryMask: [false, false, false, false],
        showCalyx: false,
        shellColor: 0xffeec8,
        shellOpacity: 0.34,
        initialCrackRatio: 0.08,
        crumbColor: 0xffe8b8,
      },
      {
        id: "amber_caramel",
        name: "琥珀焦糖",
        desc: "焦糖草莓・自然裂紋",
        swatch: "linear-gradient(135deg, #f5b95b 0%, #c96f1a 100%)",
        fruitColors: [0xb81020, 0xc21426, 0xb50e1e, 0xc71628],
        berryMask: [true, true, true, true],
        showCalyx: true,
        shellColor: 0xf7b955,
        shellOpacity: 0.28,
        initialCrackRatio: 0.14,
        crumbColor: 0xf5c069,
      },
    ],
  },

  crispy_donut: {
    id: "crispy_donut",
    edition: "#01",
    icon: "🍩",
    title: "淋面甜甜圈",
    subtitle: "厚巧脆衣・蓬鬆麵包",
    glbUrl: "../assets/models/crispy_donut.glb",
    metaUrl: "../assets/models/donut_metadata.json",
    integrityLabel: "完整度",
    styleMenuHeading: "🍩 選擇口味",
    mixerTitle: "🎧 甜甜圈",
    crispyVolLabel: "脆皮",
    squishVolLabel: "內層",
    testCrispyLabel: "▶ 脆皮",
    testSquishLabel: "▶ 內層",
    cameraPos: [2.25, 2.22, 2.58],
    cameraTarget: [0, 0.30, 0],
    defaultStyle: "strawberry_sprinkle",
    styles: [
      {
        id: "strawberry_sprinkle",
        name: "草莓彩糖",
        desc: "草莓粉巧・原味布里歐",
        swatch: "linear-gradient(135deg, #ffc4d6 0%, #f58cab 100%)",
        shellColor: 0xf7adc2,
        doughTint: 0xffffff,
        sprinklePalette: [0xfffef8, 0xffe478, 0x9be2ff, 0xb8f0b8, 0xdab8ff, 0xff85a1],
        crumbColor: 0xf7b6c9,
      },
      {
        id: "dark_choco_crunch",
        name: "濃醇黑巧",
        desc: "70% 黑巧・可可麵團",
        swatch: "linear-gradient(135deg, #5c3726 0%, #2f180e 100%)",
        shellColor: 0x45261a,
        doughTint: 0x9c6b4e,
        sprinklePalette: [0xfff6e0, 0xf5cf72, 0xe8b058, 0xffffff, 0xd89f5c, 0xfff0cc],
        crumbColor: 0x522e20,
      },
      {
        id: "vanilla_sugar_glaze",
        name: "香草糖霜",
        desc: "純白糖霜・香草麵團",
        swatch: "linear-gradient(135deg, #ffffff 0%, #f3e8d6 100%)",
        shellColor: 0xfbf5ea,
        doughTint: 0xfff7e2,
        sprinklePalette: [0xff7b9c, 0xffd166, 0x70d6ff, 0x8be28b, 0xc99eff, 0xff9f68],
        crumbColor: 0xfaf2e4,
      },
      {
        id: "matcha_white_choc",
        name: "宇治抹茶",
        desc: "濃抹脆巧・抹茶麵團",
        swatch: "linear-gradient(135deg, #bad88d 0%, #6f9e49 100%)",
        shellColor: 0x8fb862,
        doughTint: 0xb7da84,
        sprinklePalette: [0xfffdf5, 0xffcad8, 0xe8f5cf, 0xf7e19c, 0xffffff, 0xffb3c6],
        crumbColor: 0x9ac26d,
      },
      {
        id: "caramel_maple",
        name: "焦糖楓糖",
        desc: "楓糖脆殼・肉桂麵團",
        swatch: "linear-gradient(135deg, #ebb068 0%, #b86c25 100%)",
        shellColor: 0xd9934c,
        doughTint: 0xebb980,
        sprinklePalette: [0xfff4d6, 0x7a4424, 0xf7cb72, 0xffffff, 0xc97b38, 0xffe9b5],
        crumbColor: 0xde9c58,
      },
    ],
  },

  honeycomb: {
    id: "honeycomb",
    edition: "#05",
    icon: "🍯",
    title: "蜂蜜蜂巢",
    subtitle: "結晶蜂蠟・流心金蜜",
    glbUrl: "../assets/models/crispy_honeycomb.glb",
    metaUrl: "../assets/models/honeycomb_metadata.json",
    integrityLabel: "完整度",
    styleMenuHeading: "🍯 選擇風味",
    mixerTitle: "🎧 蜂蜜蜂巢",
    crispyVolLabel: "脆皮",
    squishVolLabel: "內層",
    testCrispyLabel: "▶ 脆皮",
    testSquishLabel: "▶ 內層",
    cameraPos: [2.25, 2.15, 2.52],
    cameraTarget: [0, 0.42, 0],
    defaultStyle: "wildflower_gold",
    styles: [
      {
        id: "wildflower_gold",
        name: "百花金蜜",
        desc: "琥珀金蜜・霜金蜂蠟",
        swatch: "linear-gradient(135deg, #ffd56b 0%, #d97e08 100%)",
        capColor: 0xf2c155,
        waxColor: 0xd48415,
        honeyColor: 0xe68408,
        crumbColor: 0xf4c762,
      },
      {
        id: "acacia_crystal",
        name: "洋槐冰蜜",
        desc: "香檳金蜜・薄蠟封蓋",
        swatch: "linear-gradient(135deg, #ffe994 0%, #e5a928 100%)",
        capColor: 0xf8db7a,
        waxColor: 0xe0a22e,
        honeyColor: 0xeba81e,
        crumbColor: 0xfae18c,
      },
      {
        id: "manuka_amber",
        name: "麥蘆卡琥珀",
        desc: "深琥珀蜜・焦金厚蠟",
        swatch: "linear-gradient(135deg, #d98a2b 0%, #873a04 100%)",
        capColor: 0xd4923b,
        waxColor: 0xa65810,
        honeyColor: 0xb34c04,
        crumbColor: 0xcf8c36,
      },
      {
        id: "sakura_rose_honey",
        name: "櫻花玫瑰蜜",
        desc: "玫瑰花蜜・柔粉蜂蠟",
        swatch: "linear-gradient(135deg, #ffc2d4 0%, #e35d82 100%)",
        capColor: 0xf7b2c7,
        waxColor: 0xe07798,
        honeyColor: 0xd94871,
        crumbColor: 0xf7bccf,
      },
      {
        id: "matcha_yuzu_honey",
        name: "柚香青檸蜜",
        desc: "青柚花蜜・嫩綠蜂蠟",
        swatch: "linear-gradient(135deg, #d8ec84 0%, #7fb025 100%)",
        capColor: 0xd1e57e,
        waxColor: 0x99bd38,
        honeyColor: 0x86b31e,
        crumbColor: 0xcbe075,
      },
    ],
  },

  popsicle: {
    id: "popsicle",
    edition: "#06",
    icon: "🍦",
    title: "脆皮雪糕",
    subtitle: "冷凍冰殼・綿密雪酪",
    glbUrl: "../assets/models/crispy_popsicle.glb",
    metaUrl: "../assets/models/popsicle_metadata.json",
    integrityLabel: "完整度",
    styleMenuHeading: "🍦 選擇口味",
    mixerTitle: "🎧 脆皮雪糕",
    crispyVolLabel: "脆皮",
    squishVolLabel: "內層",
    testCrispyLabel: "▶ 脆皮",
    testSquishLabel: "▶ 內層",
    cameraPos: [1.85, 1.48, 3.08],
    cameraTarget: [0, 0.92, 0],
    defaultStyle: "magnum_almond",
    styles: [
      {
        id: "magnum_almond",
        name: "杏仁脆巧",
        desc: "牛奶巧殼・香草奶芯",
        swatch: "linear-gradient(135deg, #875234 0%, #4d2915 70%, #f0c98d 100%)",
        shellColor: 0x6b3e24,
        shellOpacity: 1.0,
        coreColor: 0xfff5d6,
        showNibs: true,
        nibColor: 0xe6be84,
        crumbColor: 0x7a492d,
      },
      {
        id: "strawberry_milk",
        name: "草莓牛奶",
        desc: "草莓白巧・粉紅莓果芯",
        swatch: "linear-gradient(135deg, #ffbed1 0%, #eb7597 100%)",
        shellColor: 0xf49bb6,
        shellOpacity: 1.0,
        coreColor: 0xffbfd0,
        showNibs: true,
        nibColor: 0xfff5e8,
        crumbColor: 0xf7acc2,
      },
      {
        id: "matcha_milk",
        name: "宇治抹茶",
        desc: "濃抹脆衣・濃抹綠雪糕",
        swatch: "linear-gradient(135deg, #a8cf7a 0%, #567d34 100%)",
        shellColor: 0x6d9444,
        shellOpacity: 1.0,
        coreColor: 0xb4d97e,
        showNibs: false,
        nibColor: 0xd6e8b5,
        crumbColor: 0x7ba152,
      },
      {
        id: "soda_ice_bar",
        name: "蘇打海鹽",
        desc: "半透蘇打・海鹽冰藍芯",
        swatch: "linear-gradient(135deg, #b8eaff 0%, #4eb6eb 100%)",
        shellColor: 0x7ed4fa,
        shellOpacity: 0.62,
        coreColor: 0xcceeff,
        showNibs: false,
        nibColor: 0xe3f6ff,
        crumbColor: 0x9ce0fc,
      },
      {
        id: "mango_passion",
        name: "芒果百香",
        desc: "芒果脆殼・金黃芒果芯",
        swatch: "linear-gradient(135deg, #ffe066 0%, #f2991d 100%)",
        shellColor: 0xfab938,
        shellOpacity: 1.0,
        coreColor: 0xffd966,
        showNibs: true,
        nibColor: 0xffeba8,
        crumbColor: 0xfcc658,
      },
    ],
  },
};

// =============================================================================
// 2. DOM REFERENCES
// =============================================================================

const container = document.getElementById("canvas-container");
const loadingOverlay = document.getElementById("loading-overlay");
const loadingIcon = document.getElementById("loading-icon");
const loadingTitle = document.getElementById("loading-title");
const loadingFill = document.getElementById("loading-fill");
const loadingStatus = document.getElementById("loading-status");
const integrityText = document.getElementById("integrity-text");
const integrityBar = document.getElementById("integrity-bar");
const soundToast = document.getElementById("sound-toast");

// =============================================================================
// 3. SCENE, CUSTOM PHOTO-STUDIO SOFTBOX ENVIRONMENT & RENDERER
// =============================================================================

const scene = new THREE.Scene();

const camera = new THREE.PerspectiveCamera(34, window.innerWidth / window.innerHeight, 0.1, 40);
camera.position.set(2.25, 2.22, 2.58);

function detectLowTierGPU(gl) {
  try {
    const ext = gl.getExtension("WEBGL_debug_renderer_info");
    const ren = ext ? String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) || "") : "";
    if (/swiftshader|llvmpipe|software|basic render|microsoft basic/i.test(ren)) return true;
    const isMobile = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent || "");
    if (isMobile) return true;
  } catch (_) {}
  return false;
}

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
let turboSmoothMode = detectLowTierGPU(renderer.getContext());
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(turboSmoothMode ? 1.0 : Math.min(window.devicePixelRatio || 1, 1.5));
renderer.shadowMap.enabled = !turboSmoothMode;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.shadowMap.autoUpdate = false;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.07;
renderer.outputColorSpace = THREE.SRGBColorSpace;
container.appendChild(renderer.domElement);

let shadowDirty = true;
let frameCounter = 0;
let needsRender = true;
let slowActiveFrames = 0;
function requestRender() {
  needsRender = true;
}

function enableTurboSmoothMode() {
  if (turboSmoothMode) return;
  turboSmoothMode = true;
  renderer.setPixelRatio(1.0);
  renderer.shadowMap.enabled = false;
  // Simplify heavy clearcoat/sheen on shards while keeping full glossy studio reflections
  if (activeMaterials.shell) {
    activeMaterials.shell.clearcoat = 0;
    activeMaterials.shell.sheen = 0;
    activeMaterials.shell.roughness = Math.min(0.18, activeMaterials.shell.roughness || 0.14);
    activeMaterials.shell.needsUpdate = true;
  }
  requestRender();
}

/**
 * Build a true Photo-Studio Light-Tent Environment for PMREM reflections!
 * Warm overhead softbox + left/right bounce reflectors + warm creamy cyclorama dome ->
 * produces luminous macro product photography highlights without muddy gray shadows!
 */
function createPhotoStudioEnvironment() {
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(0xf7eee3);

  // Warm cyclorama enclosure
  const dome = new THREE.Mesh(
    new THREE.SphereGeometry(14, 32, 24),
    new THREE.MeshBasicMaterial({ color: 0xf4e8da, side: THREE.BackSide })
  );
  envScene.add(dome);

  // Overhead giant creamy softbox (creates glossy elongated reflections on strawberry & macaron crown!)
  const topBox = new THREE.Mesh(
    new THREE.PlaneGeometry(9.5, 9.5),
    new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide })
  );
  topBox.position.set(0.8, 7.2, 1.2);
  topBox.rotation.x = Math.PI / 2;
  envScene.add(topBox);

  // Front-left studio key softbox strip
  const leftBox = new THREE.Mesh(
    new THREE.PlaneGeometry(6.5, 5.0),
    new THREE.MeshBasicMaterial({ color: 0xfff8ee, side: THREE.DoubleSide })
  );
  leftBox.position.set(-6.8, 3.6, 4.2);
  leftBox.lookAt(0, 0.6, 0);
  envScene.add(leftBox);

  // Front-right warm fill reflector card
  const rightBox = new THREE.Mesh(
    new THREE.PlaneGeometry(6.0, 4.8),
    new THREE.MeshBasicMaterial({ color: 0xfff1e2, side: THREE.DoubleSide })
  );
  rightBox.position.set(7.0, 3.2, 3.8);
  rightBox.lookAt(0, 0.6, 0);
  envScene.add(rightBox);

  // Subtle pastel-pink studio back-rim reflector
  const rimBox = new THREE.Mesh(
    new THREE.PlaneGeometry(7.0, 4.0),
    new THREE.MeshBasicMaterial({ color: 0xffeef2, side: THREE.DoubleSide })
  );
  rimBox.position.set(0, 3.5, -7.2);
  rimBox.lookAt(0, 0.6, 0);
  envScene.add(rimBox);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(envScene, 0.035).texture;
  pmrem.dispose();
  return envTex;
}

scene.environment = createPhotoStudioEnvironment();
scene.environmentIntensity = 0.92;

// Warm Macro Product Photography Lighting Rig
const hemiLight = new THREE.HemisphereLight(0xfffaf3, 0xead7c3, 0.92);
scene.add(hemiLight);

const keyLight = new THREE.DirectionalLight(0xfff7ed, 1.68);
keyLight.position.set(3.4, 5.8, 3.6);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
keyLight.shadow.camera.near = 1.0;
keyLight.shadow.camera.far = 14.0;
const sBound = 2.6;
keyLight.shadow.camera.left = -sBound;
keyLight.shadow.camera.right = sBound;
keyLight.shadow.camera.top = sBound;
keyLight.shadow.camera.bottom = -sBound;
keyLight.shadow.bias = -0.0005;
keyLight.shadow.normalBias = 0.014;
keyLight.shadow.radius = 3;
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight(0xffefe2, 0.72);
fillLight.position.set(-4.0, 3.2, 2.8);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight(0xffe9ef, 0.75);
rimLight.position.set(-1.5, 3.5, -4.2);
scene.add(rimLight);

// Warm backlit subsurface-style rim glow (makes strawberries, honey & glaze look appetizingly translucent!)
const sssBackLight = new THREE.DirectionalLight(0xff8468, 0.62);
sssBackLight.position.set(0.4, 2.2, -3.8);
scene.add(sssBackLight);

// Soft warm beige silicone/leather studio desk mat (exact match to Nano Banana concept renders!)
function buildStudioDeskMat() {
  const matCanvas = document.createElement("canvas");
  matCanvas.width = 512;
  matCanvas.height = 512;
  const ctx = matCanvas.getContext("2d");
  ctx.fillStyle = "#e8d8c5";
  ctx.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 8500; i++) {
    const x = Math.random() * 512;
    const y = Math.random() * 512;
    ctx.fillStyle = Math.random() > 0.5 ? "rgba(255,250,242,0.22)" : "rgba(155,124,96,0.11)";
    ctx.fillRect(x, y, 2, 2);
  }
  const tex = new THREE.CanvasTexture(matCanvas);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(9, 9);

  const floor = new THREE.Mesh(
    new THREE.CylinderGeometry(7.2, 7.2, 0.08, 64),
    new THREE.MeshStandardMaterial({ map: tex, color: 0xebd9c6, roughness: 0.90, metalness: 0.0 })
  );
  floor.position.y = -0.04;
  floor.receiveShadow = true;
  scene.add(floor);

  // Soft baked radial ambient occlusion shadow pad right beneath the toy (instant macro photo grounding!)
  const aoCanvas = document.createElement("canvas");
  aoCanvas.width = 256;
  aoCanvas.height = 256;
  const actx = aoCanvas.getContext("2d");
  const grad = actx.createRadialGradient(128, 128, 32, 128, 128, 120);
  grad.addColorStop(0.0, "rgba(102, 72, 48, 0.34)");
  grad.addColorStop(0.62, "rgba(112, 82, 56, 0.16)");
  grad.addColorStop(1.0, "rgba(112, 82, 56, 0.0)");
  actx.fillStyle = grad;
  actx.fillRect(0, 0, 256, 256);

  const aoTex = new THREE.CanvasTexture(aoCanvas);
  const aoDisc = new THREE.Mesh(
    new THREE.PlaneGeometry(2.9, 2.9),
    new THREE.MeshBasicMaterial({ map: aoTex, transparent: true, depthWrite: false })
  );
  aoDisc.rotation.x = -Math.PI / 2;
  aoDisc.position.y = 0.002;
  scene.add(aoDisc);
}
buildStudioDeskMat();

// OrbitControls
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 0.56, 0);
controls.enableDamping = true;
controls.dampingFactor = 0.07;
controls.minDistance = 1.95;
controls.maxDistance = 6.2;
controls.maxPolarAngle = Math.PI * 0.485;
controls.minPolarAngle = 0.10;
controls.mouseButtons = {
  LEFT: null,
  MIDDLE: THREE.MOUSE.DOLLY,
  RIGHT: THREE.MOUSE.ROTATE,
};
controls.addEventListener("change", requestRender);

// =============================================================================
// 4. INTERACTIVE ENGINE STATE (MULTI-WORK SUPPORT)
// =============================================================================

const audio = new AsmrAudioEngine();
const gltfLoader = new GLTFLoader();
const assetCache = new Map(); // workId -> { gltf, meta }

const state = {
  workId: "crispy_donut",
  styleByWork: {
    strawberry_cake: "creamy_white",
    cream_macaron: "rose_raspberry",
    tanghulu: "classic_strawberry",
    crispy_donut: "strawberry_sprinkle",
    honeycomb: "wildflower_gold",
    popsicle: "magnum_almond",
  },
  mode: "squish",
  forceMode: "deep",
  isPressing: false,
  pointerNDC: new THREE.Vector2(),
  lastHitPoint: null,
  lastHitNormal: null,
  lastPressTime: 0,
  recoatAnim: 0,
  macaronSquash: 0,
  targetMacaronSquash: 0,
};

const toyRoot = new THREE.Group();
scene.add(toyRoot);

// Active work runtime objects
let deformableMeshes = [];
let shards = [];
let strawberryGroup = new THREE.Group();
let activeMaterials = {}; // references for instant flavor/style live updates!

const strawberrySpring = {
  pos: new THREE.Vector3(),
  vel: new THREE.Vector3(),
  rot: new THREE.Vector3(),
  rotVel: new THREE.Vector3(),
};

const squishWells = [];

// Micro-crumbs bursting on cracks
const crumbs = [];
const crumbGeo = new THREE.OctahedronGeometry(0.017, 0);
const crumbMat = new THREE.MeshStandardMaterial({ color: 0xfff6e6, roughness: 0.25 });

function spawnCrispyCrumbs(origin, normal, count = 7) {
  for (let i = 0; i < count; i++) {
    const mesh = new THREE.Mesh(crumbGeo, crumbMat);
    const scale = 0.52 + Math.random() * 1.12;
    mesh.scale.set(scale * 1.35, scale * 0.42, scale);
    mesh.position.copy(origin).addScaledVector(normal, 0.02);
    mesh.castShadow = false;

    const vel = normal.clone().multiplyScalar(0.70 + Math.random() * 1.10);
    vel.x += (Math.random() - 0.5) * 1.25;
    vel.y += 0.45 + Math.random() * 0.95;
    vel.z += (Math.random() - 0.5) * 1.25;

    scene.add(mesh);
    crumbs.push({
      mesh,
      vel,
      rotVel: new THREE.Vector3(Math.random() * 13, Math.random() * 13, Math.random() * 13),
      settled: false,
    });
  }
  while (crumbs.length > 150) {
    const old = crumbs.shift();
    scene.remove(old.mesh);
  }
}

const pressIndicator = new THREE.Mesh(
  new THREE.RingGeometry(0.075, 0.118, 32),
  new THREE.MeshBasicMaterial({ color: 0xe84a5f, transparent: true, opacity: 0.0, side: THREE.DoubleSide, depthWrite: false })
);
scene.add(pressIndicator);

let toastTimer = null;
function showSoundToast(msg) {
  if (!msg) return;
  soundToast.textContent = msg;
  soundToast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => soundToast.classList.remove("show"), 1150);
}

function updateStatsUI() {
  const total = shards.length || 1;
  let intact = 0;
  for (const s of shards) {
    if (s.state === 0) intact++;
  }
  const pct = Math.round((intact / total) * 100);
  integrityText.textContent = `${pct}%`;
  integrityBar.style.width = `${pct}%`;
}

// =============================================================================
// 5. DYNAMIC STYLE / FLAVOR APPLICATION & MENU RENDERING
// =============================================================================

function applyStylePreset(styleId) {
  const work = WORKS_CONFIG[state.workId];
  const preset = work.styles.find((s) => s.id === styleId) || work.styles[0];
  state.styleByWork[state.workId] = preset.id;

  // Update minimal dock trigger pill
  document.getElementById("active-style-dot").style.background = preset.swatch;
  document.getElementById("active-style-label").textContent = preset.name;

  // Update active highlight inside menu
  document.querySelectorAll(".style-option-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.styleId === preset.id);
  });

  if (state.workId === "strawberry_cake") {
    const sh = activeMaterials.shell;
    if (sh) {
      sh.color.setHex(preset.shell.color);
      sh.opacity = preset.shell.opacity;
      sh.roughness = preset.shell.roughness;
      sh.clearcoat = preset.shell.clearcoat;
      sh.sheenColor.setHex(preset.shell.sheenColor);
      sh.needsUpdate = true;
    }
    if (activeMaterials.sponge) {
      activeMaterials.sponge.color.setHex(preset.spongeTint);
    }
    if (activeMaterials.cream) {
      activeMaterials.cream.color.setHex(preset.creamColor);
    }
    crumbMat.color.setHex(preset.crumbColor);
  } else if (state.workId === "cream_macaron") {
    if (activeMaterials.shell) {
      activeMaterials.shell.color.setHex(preset.shellColor);
      activeMaterials.shell.sheenColor.setHex(preset.shellColor).lerp(new THREE.Color(0xffffff), 0.55);
      activeMaterials.shell.needsUpdate = true;
    }
    if (activeMaterials.foot) {
      activeMaterials.foot.color.setHex(preset.footColor);
    }
    if (activeMaterials.crumb) {
      activeMaterials.crumb.color.setHex(preset.crumbColor);
    }
    if (activeMaterials.cream) {
      activeMaterials.cream.color.setHex(preset.creamColor);
    }
    crumbMat.color.setHex(preset.shellColor);
  } else if (state.workId === "tanghulu") {
    if (activeMaterials.shell) {
      activeMaterials.shell.color.setHex(preset.shellColor);
      activeMaterials.shell.opacity = preset.shellOpacity;
      activeMaterials.shell.needsUpdate = true;
    }
    if (activeMaterials.shellWall) {
      activeMaterials.shellWall.color.setHex(preset.shellColor);
      activeMaterials.shellWall.opacity = Math.min(0.82, preset.shellOpacity + 0.34);
      activeMaterials.shellWall.needsUpdate = true;
    }
    if (activeMaterials.fruits) {
      const mask = preset.berryMask || [false, false, false, false];
      preset.fruitColors.forEach((hex, idx) => {
        const fMat = activeMaterials.fruits[idx];
        if (fMat) {
          const isBerry = !!mask[idx];
          fMat.color.setHex(hex);
          fMat.map = isBerry ? (fMat.userData.origMap || null) : null;
          fMat.normalScale.set(isBerry ? 1.25 : 0.06, isBerry ? 1.25 : 0.06);
          fMat.emissive.setHex(isBerry ? 0x260407 : 0x000000);
          fMat.emissiveIntensity = isBerry ? 0.16 : 0.0;
          fMat.sheenColor.setHex(isBerry ? 0xff6b72 : hex).lerp(new THREE.Color(0xffffff), 0.35);
          fMat.needsUpdate = true;
        }
      });
    }
    if (activeMaterials.calyxMesh) activeMaterials.calyxMesh.visible = !!preset.showCalyx;
    crumbMat.color.setHex(preset.crumbColor);

    // Control whether intact Tanghulu shards show zero cracks (most styles) or sparse cooling crazing!
    const crackRatio = preset.initialCrackRatio || 0;
    for (const s of shards) {
      if (s.wallMesh && s.state === 0) {
        s.wallMesh.visible = crackRatio > 0 && ((s.id * 37 + 13) % 100) < Math.round(crackRatio * 100);
      }
    }
  } else if (state.workId === "crispy_donut") {
    if (activeMaterials.shell) {
      activeMaterials.shell.color.setHex(preset.shellColor);
      activeMaterials.shell.sheenColor.setHex(preset.shellColor).lerp(new THREE.Color(0xffffff), 0.42);
      activeMaterials.shell.needsUpdate = true;
    }
    if (activeMaterials.donutDough && preset.doughTint) {
      activeMaterials.donutDough.color.setHex(preset.doughTint);
      activeMaterials.donutDough.needsUpdate = true;
    }
    if (activeMaterials.sprinkleInst && activeMaterials.sprinkleColorIdxs && preset.sprinklePalette) {
      const c = new THREE.Color();
      for (let i = 0; i < activeMaterials.sprinkleColorIdxs.length; i++) {
        c.setHex(preset.sprinklePalette[activeMaterials.sprinkleColorIdxs[i] % preset.sprinklePalette.length]);
        activeMaterials.sprinkleInst.setColorAt(i, c);
      }
      if (activeMaterials.sprinkleInst.instanceColor) activeMaterials.sprinkleInst.instanceColor.needsUpdate = true;
    }
    crumbMat.color.setHex(preset.crumbColor);
  } else if (state.workId === "honeycomb") {
    if (activeMaterials.shell) {
      activeMaterials.shell.color.setHex(preset.capColor);
      activeMaterials.shell.sheenColor.setHex(preset.capColor).lerp(new THREE.Color(0xffffff), 0.5);
      activeMaterials.shell.needsUpdate = true;
    }
    if (activeMaterials.shellWall) {
      activeMaterials.shellWall.color.setHex(preset.capColor);
      activeMaterials.shellWall.needsUpdate = true;
    }
    if (activeMaterials.waxCore) {
      activeMaterials.waxCore.color.setHex(preset.waxColor);
    }
    if (activeMaterials.liquidHoney) {
      activeMaterials.liquidHoney.color.setHex(preset.honeyColor);
      activeMaterials.liquidHoney.emissive.setHex(preset.honeyColor);
      activeMaterials.liquidHoney.emissiveIntensity = 0.14;
    }
    // Intact Honeycomb must NEVER show cracks or inner fracture walls!
    for (const s of shards) {
      if (s.wallMesh && s.state === 0) s.wallMesh.visible = false;
    }
    crumbMat.color.setHex(preset.crumbColor);
  } else if (state.workId === "popsicle") {
    if (activeMaterials.shell) {
      activeMaterials.shell.color.setHex(preset.shellColor);
      activeMaterials.shell.opacity = preset.shellOpacity;
      activeMaterials.shell.transparent = preset.shellOpacity < 0.99;
      activeMaterials.shell.sheenColor.setHex(preset.shellColor).lerp(new THREE.Color(0xffffff), 0.38);
      activeMaterials.shell.needsUpdate = true;
    }
    if (activeMaterials.popsicleCore) {
      activeMaterials.popsicleCore.color.setHex(preset.coreColor);
    }
    if (activeMaterials.almondMat) {
      activeMaterials.almondMat.color.setHex(preset.nibColor);
    }
    if (activeMaterials.almondInst) {
      activeMaterials.almondInst.visible = !!preset.showNibs;
    }
    crumbMat.color.setHex(preset.crumbColor);
  }
  requestRender();
}

function renderStyleMenuForActiveWork() {
  const work = WORKS_CONFIG[state.workId];
  const activeStyleId = state.styleByWork[state.workId] || work.defaultStyle;
  document.getElementById("style-menu-heading").textContent = work.styleMenuHeading;

  const grid = document.getElementById("style-options-grid");
  grid.innerHTML = "";

  for (const st of work.styles) {
    const btn = document.createElement("button");
    btn.className = "style-option-btn" + (st.id === activeStyleId ? " active" : "");
    btn.dataset.styleId = st.id;
    btn.innerHTML = `
      <span class="style-swatch-ring" style="background: ${st.swatch}"></span>
      <span class="style-option-meta">
        <span class="style-option-name">${st.name}</span>
        <span class="style-option-desc">${st.desc}</span>
      </span>
    `;
    btn.addEventListener("click", () => {
      applyStylePreset(st.id);
      closeStyleMenu();
      showSoundToast(`🎨 已切換為「${st.name}」`);
    });
    grid.appendChild(btn);
  }
}

// =============================================================================
// 6. LOAD & SWITCH WORKS CLEANLY
// =============================================================================

function clearCurrentWorkFromScene() {
  while (toyRoot.children.length > 0) {
    toyRoot.remove(toyRoot.children[0]);
  }
  for (const c of crumbs) scene.remove(c.mesh);
  crumbs.length = 0;
  squishWells.length = 0;
  deformableMeshes = [];
  shards = [];
  activeMaterials = {};
  strawberryGroup = new THREE.Group();
  strawberrySpring.pos.set(0, 0, 0);
  strawberrySpring.vel.set(0, 0, 0);
  strawberrySpring.rot.set(0, 0, 0);
  strawberrySpring.rotVel.set(0, 0, 0);
  state.macaronSquash = 0;
  state.targetMacaronSquash = 0;
}

function base64ToArrayBuffer(b64) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes.buffer;
}

const portableBlobUrls = new Map();

async function fetchWorkAssets(workId) {
  if (assetCache.has(workId)) return assetCache.get(workId);
  const cfg = WORKS_CONFIG[workId];

  // Portable standalone HTML mode: parse GLB directly from embedded Base64 (zero fetch/CORS!)
  const portable = window.__PORTABLE_BUNDLE__;
  if (portable && portable.works && portable.works[workId]) {
    const pw = portable.works[workId];
    const ab = base64ToArrayBuffer(pw.glbBase64);
    if (!portableBlobUrls.has(workId)) {
      portableBlobUrls.set(workId, URL.createObjectURL(new Blob([ab], { type: "model/gltf-binary" })));
    }
    const gltf = await new Promise((resolve, reject) => gltfLoader.parse(ab.slice(0), "", resolve, reject));
    const bundle = { meta: pw.meta, gltf };
    assetCache.set(workId, bundle);
    return bundle;
  }

  const [meta, gltf] = await Promise.all([
    fetch(cfg.metaUrl).then((r) => r.json()),
    new Promise((resolve, reject) => gltfLoader.load(cfg.glbUrl, resolve, undefined, reject)),
  ]);
  const bundle = { meta, gltf };
  assetCache.set(workId, bundle);
  return bundle;
}

async function loadWork(workId, showLoader = false) {
  const cfg = WORKS_CONFIG[workId];
  state.workId = workId;
  state.isPressing = false;
  audio.setActiveWork(workId);

  if (showLoader) {
    loadingIcon.textContent = cfg.icon;
    loadingTitle.textContent = cfg.title;
    loadingStatus.textContent = "載入中…";
    loadingOverlay.classList.remove("hidden");
    loadingFill.style.width = "45%";
  }

  // Update top-center Work Picker trigger, active card highlight, mixer labels & download link
  document.getElementById("active-work-icon").textContent = cfg.icon;
  document.getElementById("active-work-name").textContent = cfg.title;
  document.querySelectorAll(".work-card-btn").forEach((c) => {
    c.classList.toggle("active", c.dataset.work === workId);
  });
  document.getElementById("mixer-title").textContent = cfg.mixerTitle;
  document.getElementById("lbl-crispy-vol").textContent = cfg.crispyVolLabel;
  document.getElementById("lbl-squish-vol").textContent = cfg.squishVolLabel;
  document.getElementById("test-crispy").textContent = cfg.testCrispyLabel;
  document.getElementById("test-qq").textContent = cfg.testSquishLabel;

  const { meta, gltf } = await fetchWorkAssets(workId);
  clearCurrentWorkFromScene();

  // Clone loaded scene cleanly so switching back & forth always starts fresh and crisp
  const sceneClone = gltf.scene.clone(true);
  const shardMetaByName = new Map(meta.shards.map((s) => [s.name, s]));

  // Shared photorealistic PBR materials per active work
  if (workId === "strawberry_cake") {
    toyRoot.add(strawberryGroup);
    activeMaterials.shell = new THREE.MeshPhysicalMaterial({
      color: 0xfdf5e6,
      roughness: 0.13,
      metalness: 0.0,
      clearcoat: 1.0,
      clearcoatRoughness: 0.06,
      sheen: 0.32,
      sheenRoughness: 0.35,
      sheenColor: new THREE.Color(0xfff6e5),
      transparent: true,
      opacity: 0.96,
      envMapIntensity: 1.05,
    });
    activeMaterials.cream = new THREE.MeshPhysicalMaterial({
      color: 0xfffdf8,
      roughness: 0.28,
      sheen: 0.65,
      sheenColor: new THREE.Color(0xfff6ea),
      clearcoat: 0.28,
      clearcoatRoughness: 0.32,
    });
  } else if (workId === "cream_macaron") {
    activeMaterials.shell = new THREE.MeshPhysicalMaterial({
      color: 0xf7b9c8,
      roughness: 0.24,
      metalness: 0.0,
      clearcoat: 0.85,
      clearcoatRoughness: 0.14,
      sheen: 0.42,
      sheenRoughness: 0.45,
      sheenColor: new THREE.Color(0xffeaf0),
      envMapIntensity: 0.98,
    });
    activeMaterials.cream = new THREE.MeshPhysicalMaterial({
      color: 0xfffcf6,
      roughness: 0.24,
      sheen: 0.72,
      sheenColor: new THREE.Color(0xfff7ee),
      clearcoat: 0.38,
      clearcoatRoughness: 0.25,
    });
  } else if (workId === "tanghulu") {
    // Work #03 Tanghulu: seamless mirror-clear crystal glass outer skin + sparkling fracture walls on crack!
    activeMaterials.shell = new THREE.MeshPhysicalMaterial({
      color: 0xfffaf0,
      roughness: 0.03,
      metalness: 0.0,
      clearcoat: 1.0,
      clearcoatRoughness: 0.02,
      ior: 1.52,
      iridescence: 0.24,
      iridescenceIOR: 1.38,
      transparent: true,
      opacity: 0.28,
      envMapIntensity: 1.65,
      depthWrite: false,
    });
    activeMaterials.shellWall = new THREE.MeshPhysicalMaterial({
      color: 0xfffaf0,
      roughness: 0.08,
      metalness: 0.0,
      clearcoat: 1.0,
      clearcoatRoughness: 0.04,
      transparent: true,
      opacity: 0.62,
      envMapIntensity: 1.8,
      depthWrite: false,
    });
    activeMaterials.fruits = [];
  } else if (workId === "crispy_donut") {
    // Work #04 Crispy Donut: thick glossy tempered chocolate / icing glaze!
    activeMaterials.shell = new THREE.MeshPhysicalMaterial({
      color: 0xf7adc2,
      roughness: 0.14,
      metalness: 0.0,
      clearcoat: 1.0,
      clearcoatRoughness: 0.07,
      sheen: 0.30,
      sheenRoughness: 0.38,
      sheenColor: new THREE.Color(0xffeaf0),
      envMapIntensity: 1.12,
    });
    activeMaterials.sprinkleMats = Array.from({ length: 6 }, () =>
      new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.22, clearcoat: 0.75 })
    );
  } else if (workId === "honeycomb") {
    // Work #05 Honeycomb: crystal-translucent golden beeswax glaze so all 37 hexagonal chambers shine right through (ZERO initial cracks!)
    activeMaterials.shell = new THREE.MeshPhysicalMaterial({
      color: 0xf7cf66,
      roughness: 0.14,
      metalness: 0.0,
      clearcoat: 1.0,
      clearcoatRoughness: 0.08,
      sheen: 0.35,
      sheenRoughness: 0.35,
      sheenColor: new THREE.Color(0xfff0b8),
      transparent: true,
      opacity: 0.34,
      depthWrite: false,
      envMapIntensity: 1.45,
    });
    activeMaterials.shellWall = new THREE.MeshPhysicalMaterial({
      color: 0xe6ad3e,
      roughness: 0.24,
      metalness: 0.0,
      clearcoat: 0.85,
      clearcoatRoughness: 0.14,
      transparent: true,
      opacity: 0.82,
      depthWrite: false,
      envMapIntensity: 1.25,
    });
  } else {
    // Work #06 Popsicle: chilled crisp Magnum chocolate / frosted soda ice shell!
    activeMaterials.shell = new THREE.MeshPhysicalMaterial({
      color: 0x6b3e24,
      roughness: 0.18,
      metalness: 0.0,
      clearcoat: 0.92,
      clearcoatRoughness: 0.12,
      sheen: 0.26,
      sheenRoughness: 0.40,
      sheenColor: new THREE.Color(0xc99c7e),
      envMapIntensity: 1.15,
    });
    activeMaterials.almondMat = new THREE.MeshStandardMaterial({
      color: 0xe6be84,
      roughness: 0.45,
    });
    activeMaterials.almondMeshes = [];
  }

  const meshes = [];
  sceneClone.traverse((obj) => {
    if (obj.isMesh) meshes.push(obj);
  });

  // Collect optional separate fracture wall meshes (`shell_wall_xxx`) for seamless-until-cracked Tanghulu!
  const wallMeshByName = new Map();
  for (const m of meshes) {
    const nm = m.name || m.parent?.name || "";
    if (nm.startsWith("shell_wall_")) {
      m.geometry = m.geometry.clone();
      m.material = activeMaterials.shellWall || activeMaterials.shell;
      m.castShadow = false;
      m.receiveShadow = false;
      wallMeshByName.set(nm, m);
    }
  }

  for (const origMesh of meshes) {
    const mesh = origMesh;
    const name = mesh.name || mesh.parent?.name || "";
    if (name.startsWith("shell_wall_")) continue;
    // Deep-clone geometry so real-time vertex deformation never mutates cached template!
    mesh.geometry = mesh.geometry.clone();

    if (name.startsWith("shell_shard_")) {
      const m = shardMetaByName.get(name);
      if (!m) continue;
      if (mesh.material?.map && !activeMaterials.shell.map) {
        activeMaterials.shell.map = mesh.material.map;
      }
      if (mesh.material?.normalMap && !activeMaterials.shell.normalMap) {
        activeMaterials.shell.normalMap = mesh.material.normalMap;
        activeMaterials.shell.normalScale = new THREE.Vector2(workId === "cream_macaron" ? 0.38 : 0.24, workId === "cream_macaron" ? 0.38 : 0.24);
      }
      mesh.material = activeMaterials.shell;
      mesh.castShadow = false;
      mesh.receiveShadow = false;
      toyRoot.attach(mesh);

      const restPos = new THREE.Vector3(...m.centroid);
      const normal = new THREE.Vector3(...m.normal).normalize();
      mesh.position.copy(restPos);

      // Attach fracture-edge wall child (starts hidden when intact -> ZERO spiderweb grid lines!)
      let wallMesh = null;
      if (m.wall_name && wallMeshByName.has(m.wall_name)) {
        wallMesh = wallMeshByName.get(m.wall_name);
        wallMesh.position.set(0, 0, 0);
        wallMesh.rotation.set(0, 0, 0);
        wallMesh.visible = false;
        mesh.add(wallMesh);
      }

      const randVec = new THREE.Vector3(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5);
      const tiltAxis = new THREE.Vector3().crossVectors(normal, randVec).normalize();
      if (tiltAxis.lengthSq() < 0.01) tiltAxis.set(0, 1, 0);

      shards.push({
        id: m.id,
        name,
        mesh,
        wallMesh,
        zone: m.zone,
        restPos,
        normal,
        neighbors: m.neighbors,
        state: 0,
        stress: 0,
        crackTilt: 0,
        targetCrackTilt: 0,
        crackPopOut: 0,
        targetCrackPopOut: 0,
        tiltAxis,
        vel: new THREE.Vector3(),
        rotVel: new THREE.Vector3(),
        hitFloor: false,
      });
    } else if (name.startsWith("strawberry_")) {
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      if (name === "strawberry_body") {
        const old = mesh.material;
        mesh.geometry.computeVertexNormals();
        mesh.material = new THREE.MeshPhysicalMaterial({
          map: old.map || null,
          normalMap: old.normalMap || null,
          normalScale: new THREE.Vector2(1.28, 1.28),
          color: 0xffffff,
          emissive: new THREE.Color(0x2b0406),
          emissiveIntensity: 0.16,
          roughness: 0.13,
          clearcoat: 1.0,
          clearcoatRoughness: 0.05,
          sheen: 0.42,
          sheenRoughness: 0.45,
          sheenColor: new THREE.Color(0xff5a5a),
          envMapIntensity: 1.25,
        });
      } else if (name === "strawberry_calyx") {
        mesh.geometry.computeVertexNormals();
        mesh.material = new THREE.MeshPhysicalMaterial({
          color: 0x3d8a2e,
          roughness: 0.36,
          clearcoat: 0.35,
          sheen: 0.25,
          sheenColor: new THREE.Color(0x9be06c),
        });
      }
      strawberryGroup.attach(mesh);
    } else {
      // Inner soft-body deformable parts (Cake sponge/cream OR Macaron crumb/feet/buttercream)
      mesh.castShadow = true;
      mesh.receiveShadow = true;

      if (name.startsWith("sponge_")) {
        if (!activeMaterials.sponge) {
          const old = mesh.material;
          activeMaterials.sponge = new THREE.MeshPhysicalMaterial({
            map: old.map || null,
            normalMap: old.normalMap || null,
            normalScale: new THREE.Vector2(1.35, 1.35),
            color: 0xffffff,
            roughness: 0.88,
            sheen: 0.38,
            sheenRoughness: 0.85,
            sheenColor: new THREE.Color(0xffe7a0),
          });
        }
        mesh.material = activeMaterials.sponge;
      } else if (name.startsWith("cream_") || name === "macaron_cream_filling") {
        mesh.material = activeMaterials.cream;
      } else if (name.startsWith("macaron_crumb_")) {
        if (!activeMaterials.crumb) {
          const old = mesh.material;
          activeMaterials.crumb = new THREE.MeshPhysicalMaterial({
            map: old.map || null,
            normalMap: old.normalMap || null,
            normalScale: new THREE.Vector2(1.35, 1.35),
            color: 0xf5b1c2,
            roughness: 0.84,
            sheen: 0.30,
          });
        }
        mesh.material = activeMaterials.crumb;
      } else if (name.startsWith("macaron_foot_")) {
        if (!activeMaterials.foot) {
          const old = mesh.material;
          activeMaterials.foot = new THREE.MeshPhysicalMaterial({
            map: old.map || null,
            normalMap: old.normalMap || null,
            normalScale: new THREE.Vector2(1.5, 1.5),
            color: 0xf1a1b5,
            roughness: 0.68,
            clearcoat: 0.18,
            sheen: 0.25,
          });
        }
        mesh.material = activeMaterials.foot;
      } else if (name.startsWith("fruit_")) {
        const fIdx = parseInt(name.split("_")[1], 10) || 0;
        const old = mesh.material;
        const fMat = new THREE.MeshPhysicalMaterial({
          map: old.map || null,
          normalMap: old.normalMap || null,
          normalScale: new THREE.Vector2(1.25, 1.25),
          color: 0xffffff,
          emissive: new THREE.Color(0x260407),
          emissiveIntensity: 0.16,
          roughness: 0.14,
          clearcoat: 1.0,
          clearcoatRoughness: 0.06,
          sheen: 0.38,
          sheenColor: new THREE.Color(0xff6b72),
          envMapIntensity: 1.25,
        });
        fMat.userData.origMap = old.map || null;
        activeMaterials.fruits[fIdx] = fMat;
        mesh.material = fMat;
      } else if (name === "tanghulu_calyx") {
        mesh.material = new THREE.MeshPhysicalMaterial({ color: 0x3b8a2c, roughness: 0.36, clearcoat: 0.35 });
        activeMaterials.calyxMesh = mesh;
        toyRoot.attach(mesh);
        continue;
      } else if (name === "bamboo_skewer") {
        const old = mesh.material;
        mesh.material = new THREE.MeshStandardMaterial({ map: old.map || null, color: 0xf4dfbe, roughness: 0.65 });
        toyRoot.attach(mesh);
        continue;
      } else if (name === "tanghulu_stand") {
        mesh.material = new THREE.MeshPhysicalMaterial({ color: 0xf7f1e8, roughness: 0.32, clearcoat: 0.45 });
        toyRoot.attach(mesh);
        continue;
      } else if (name === "donut_dough") {
        const old = mesh.material;
        activeMaterials.donutDough = new THREE.MeshPhysicalMaterial({
          map: old.map || null,
          normalMap: old.normalMap || null,
          normalScale: new THREE.Vector2(1.25, 1.25),
          color: 0xffffff,
          roughness: 0.85,
          sheen: 0.32,
          sheenRoughness: 0.85,
          sheenColor: new THREE.Color(0xffdfa8),
        });
        mesh.material = activeMaterials.donutDough;
      } else if (name === "honeycomb_wax_core") {
        const old = mesh.material;
        activeMaterials.waxCore = new THREE.MeshPhysicalMaterial({
          map: old.map || null,
          normalMap: old.normalMap || null,
          normalScale: new THREE.Vector2(1.35, 1.35),
          color: 0xe6ad3e,
          roughness: 0.44,
          clearcoat: 0.38,
          clearcoatRoughness: 0.24,
          sheen: 0.38,
          sheenColor: new THREE.Color(0xffe999),
        });
        mesh.material = activeMaterials.waxCore;
      } else if (name === "honeycomb_liquid_honey") {
        activeMaterials.liquidHoney = new THREE.MeshPhysicalMaterial({
          color: 0xf5a214,
          emissive: new THREE.Color(0xf5a214),
          emissiveIntensity: 0.14,
          roughness: 0.05,
          metalness: 0.0,
          clearcoat: 1.0,
          clearcoatRoughness: 0.03,
          transparent: true,
          opacity: 0.88,
          ior: 1.49,
          envMapIntensity: 1.55,
        });
        mesh.material = activeMaterials.liquidHoney;
      } else if (name === "popsicle_core") {
        const old = mesh.material;
        activeMaterials.popsicleCore = new THREE.MeshPhysicalMaterial({
          map: old.map || null,
          normalMap: old.normalMap || null,
          normalScale: new THREE.Vector2(1.0, 1.0),
          color: 0xfff7e2,
          roughness: 0.42,
          sheen: 0.55,
          sheenRoughness: 0.65,
          sheenColor: new THREE.Color(0xffffff),
          clearcoat: 0.18,
          clearcoatRoughness: 0.35,
        });
        mesh.material = activeMaterials.popsicleCore;
      } else if (name === "popsicle_stick") {
        const old = mesh.material;
        mesh.material = new THREE.MeshStandardMaterial({ map: old.map || null, color: 0xf4e0c2, roughness: 0.66 });
        toyRoot.attach(mesh);
        continue;
      } else if (name === "popsicle_stand") {
        mesh.material = new THREE.MeshPhysicalMaterial({ color: 0xf7f1e8, roughness: 0.32, clearcoat: 0.45 });
        toyRoot.attach(mesh);
        continue;
      }

      toyRoot.attach(mesh);

      const posAttr = mesh.geometry.attributes.position;
      const restArray = new Float32Array(posAttr.array.length);
      restArray.set(posAttr.array);
      const dispArray = new Float32Array(posAttr.array.length);
      deformableMeshes.push({
        name,
        mesh,
        posAttr,
        restArray,
        dispArray,
        hasDisp: false,
        isCream: name.includes("cream"),
        isMacaronTop: name.includes("_top"),
        isMacaronCream: name === "macaron_cream_filling",
      });
    }
  }

  shards.sort((a, b) => a.id - b.id);

  // Batch ALL 140+ 3D colorful candy sprinkles into 1 single InstancedMesh (140 draw calls -> 1 draw call!)
  if (workId === "crispy_donut" && meta.sprinkles && meta.sprinkles.length > 0) {
    const sprinkleGeo = new THREE.CapsuleGeometry(0.011, 0.044, 3, 6);
    const sprinkleMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.22 });
    const valid = meta.sprinkles.filter((sp) => shards[sp.shard_id]);
    const inst = new THREE.InstancedMesh(sprinkleGeo, sprinkleMat, valid.length);
    inst.castShadow = false;
    inst.receiveShadow = false;
    const yAxis = new THREE.Vector3(0, 1, 0);
    const q = new THREE.Quaternion();
    const pos = new THREE.Vector3();
    const scl = new THREE.Vector3(1, 1, 1);
    const localM = new THREE.Matrix4();
    const worldM = new THREE.Matrix4();
    const colorIdxs = [];
    valid.forEach((sp, i) => {
      const parentShard = shards[sp.shard_id];
      pos.set(...sp.local_pos);
      q.setFromUnitVectors(yAxis, new THREE.Vector3(...sp.dir).normalize());
      localM.compose(pos, q, scl);
      parentShard.mesh.updateMatrix();
      worldM.multiplyMatrices(parentShard.mesh.matrix, localM);
      inst.setMatrixAt(i, worldM);
      colorIdxs.push(sp.color_idx);
      if (!parentShard.instItems) parentShard.instItems = [];
      parentShard.instItems.push({ inst, idx: i, localMat: localM.clone() });
    });
    inst.instanceMatrix.needsUpdate = true;
    toyRoot.add(inst);
    activeMaterials.sprinkleInst = inst;
    activeMaterials.sprinkleColorIdxs = colorIdxs;
  }

  // Batch ALL 80+ 3D roasted almond nibs into 1 single InstancedMesh (80 draw calls -> 1 draw call!)
  if (workId === "popsicle" && meta.almonds && meta.almonds.length > 0 && activeMaterials.almondMat) {
    const nibGeo = new THREE.DodecahedronGeometry(0.022, 0);
    const valid = meta.almonds.filter((ab) => shards[ab.shard_id]);
    const inst = new THREE.InstancedMesh(nibGeo, activeMaterials.almondMat, valid.length);
    inst.castShadow = false;
    inst.receiveShadow = false;
    const q = new THREE.Quaternion();
    const eul = new THREE.Euler();
    const pos = new THREE.Vector3();
    const scl = new THREE.Vector3();
    const localM = new THREE.Matrix4();
    const worldM = new THREE.Matrix4();
    valid.forEach((ab, i) => {
      const parentShard = shards[ab.shard_id];
      pos.set(...ab.local_pos);
      eul.set(...ab.rot);
      q.setFromEuler(eul);
      scl.set(...ab.scale);
      localM.compose(pos, q, scl);
      parentShard.mesh.updateMatrix();
      worldM.multiplyMatrices(parentShard.mesh.matrix, localM);
      inst.setMatrixAt(i, worldM);
      if (!parentShard.instItems) parentShard.instItems = [];
      parentShard.instItems.push({ inst, idx: i, localMat: localM.clone() });
    });
    inst.instanceMatrix.needsUpdate = true;
    toyRoot.add(inst);
    activeMaterials.almondInst = inst;
  }

  if (turboSmoothMode && activeMaterials.shell) {
    activeMaterials.shell.clearcoat = 0;
    activeMaterials.shell.sheen = 0;
    activeMaterials.shell.needsUpdate = true;
  }

  // Smoothly frame camera for the selected work
  camera.position.set(...cfg.cameraPos);
  controls.target.set(...cfg.cameraTarget);
  controls.update();

  renderStyleMenuForActiveWork();
  applyStylePreset(state.styleByWork[workId] || cfg.defaultStyle);
  updateStatsUI();
  shadowDirty = true;
  requestRender();

  if (showLoader) {
    loadingFill.style.width = "100%";
    setTimeout(() => loadingOverlay.classList.add("hidden"), 180);
  }
}

// =============================================================================
// 7. INTERACTIVE RAYCASTING, LOCALIZED CRACKING & DUAL-WORK SQUISH PHYSICS
// =============================================================================

const raycaster = new THREE.Raycaster();

function getInteractiveMeshes() {
  const arr = [];
  for (const s of shards) if (s.state !== 2) arr.push(s.mesh);
  for (const d of deformableMeshes) arr.push(d.mesh);
  if (state.workId === "strawberry_cake") {
    strawberryGroup.traverse((c) => {
      if (c.isMesh) arr.push(c);
    });
  }
  return arr;
}

function updatePointerNDC(ev) {
  const rect = renderer.domElement.getBoundingClientRect();
  state.pointerNDC.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
  state.pointerNDC.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
}

function worldXToPan(x) {
  const v = new THREE.Vector3(x, 0.5, 0);
  v.project(camera);
  return Math.max(-0.85, Math.min(0.85, v.x * 1.15));
}

function detachShard(shard, impactPoint, impulseScale = 1.0) {
  if (shard.state === 2) return;
  shard.state = 2;
  shard.hitFloor = false;
  if (shard.wallMesh) shard.wallMesh.visible = true;

  const outDir = shard.normal.clone();
  const fromHit = shard.mesh.position.clone().sub(impactPoint).normalize();
  shard.vel.copy(outDir).multiplyScalar((0.72 + Math.random() * 0.65) * impulseScale);
  shard.vel.addScaledVector(fromHit, 0.42 * impulseScale);
  shard.vel.y += 0.52 + Math.random() * 0.55;
  shard.rotVel.set((Math.random() - 0.5) * 10, (Math.random() - 0.5) * 10, (Math.random() - 0.5) * 10);
  spawnCrispyCrumbs(shard.mesh.position, shard.normal, 6);
}

function crackShard(shard, strength = 1.0) {
  if (shard.state === 0) {
    shard.state = 1;
    shard.stress = 1.0;
    if (shard.wallMesh) shard.wallMesh.visible = true;
    const isMac = state.workId === "cream_macaron";
    shard.targetCrackTilt = (isMac ? 0.10 + Math.random() * 0.18 : 0.14 + Math.random() * 0.24) * strength;
    shard.targetCrackPopOut = (isMac ? 0.015 + Math.random() * 0.022 : 0.018 + Math.random() * 0.026) * strength;
    spawnCrispyCrumbs(shard.mesh.position, shard.normal, 4);
    return true;
  }
  return false;
}

function addOrUpdateSquishWell(hitPoint, hitNormal, isFreshClick) {
  const depth = state.forceMode === "deep" ? 0.24 : 0.135;
  const radius = state.forceMode === "deep" ? 0.43 : 0.33;

  let targetWell = null;
  for (const w of squishWells) {
    if (w.active && w.point.distanceTo(hitPoint) < 0.22) {
      targetWell = w;
      break;
    }
  }
  if (targetWell && !isFreshClick) {
    targetWell.point.lerp(hitPoint, 0.45);
    targetWell.normal.lerp(hitNormal, 0.45).normalize();
    targetWell.targetStrength = depth;
  } else {
    squishWells.push({
      point: hitPoint.clone(),
      normal: hitNormal.clone().normalize(),
      strength: 0.04,
      targetStrength: depth,
      radius,
      active: true,
    });
    if (squishWells.length > 6) squishWells.shift();
  }
}

function applyToyInteraction(isFreshClick) {
  raycaster.setFromCamera(state.pointerNDC, camera);
  const hits = raycaster.intersectObjects(getInteractiveMeshes(), false);
  if (hits.length === 0) {
    pressIndicator.material.opacity = 0;
    return;
  }

  const hit = hits[0];
  const hitPt = hit.point.clone();
  const hitNormal = hit.face
    ? hit.face.normal.clone().transformDirection(hit.object.matrixWorld).normalize()
    : new THREE.Vector3(0, 1, 0);
  const radial = new THREE.Vector3(hitPt.x, Math.max(-0.2, hitPt.y - 0.54), hitPt.z);
  if (hitNormal.dot(radial) < 0) hitNormal.negate();

  state.lastHitPoint = hitPt;
  state.lastHitNormal = hitNormal;

  pressIndicator.position.copy(hitPt).addScaledVector(hitNormal, 0.015);
  pressIndicator.lookAt(hitPt.clone().add(hitNormal));
  pressIndicator.material.opacity = 0.52;

  const pan = worldXToPan(hitPt.x);

  // Special Work #01 Strawberry Wobble
  if (state.workId === "strawberry_cake") {
    const hitStrawberry = hit.object.name.startsWith("strawberry_");
    const topFactor = hitStrawberry ? 1.5 : Math.max(0.25, hitPt.y / 1.15);
    strawberrySpring.vel.addScaledVector(hitNormal, -0.30 * topFactor);
    strawberrySpring.vel.y -= 0.38 * topFactor;
    strawberrySpring.rotVel.x += (hitPt.z * 2.1 + (Math.random() - 0.5) * 0.7) * topFactor;
    strawberrySpring.rotVel.z -= (hitPt.x * 2.1 + (Math.random() - 0.5) * 0.7) * topFactor;

    if (hitStrawberry) {
      if (isFreshClick) {
        const lbl = audio.playSquishInner(false, pan, 0.85);
        showSoundToast(lbl || "🍓 Q彈亮澤草莓晃動！");
      }
      addOrUpdateSquishWell(new THREE.Vector3(hitPt.x * 0.5, 1.02, hitPt.z * 0.5), new THREE.Vector3(0, 1, 0), isFreshClick);
      return;
    }
  } else if (state.workId === "cream_macaron") {
    // Special Work #02 Macaron Sandwich Compression (pushes top shell down -> buttercream oozes out!)
    if (hitPt.y > 0.56) {
      state.targetMacaronSquash = state.forceMode === "deep" ? 0.14 : 0.075;
    }
  }

  // Localized Voronoi shard cracking
  const isTan = state.workId === "tanghulu";
  const isMac = state.workId === "cream_macaron";
  const isDon = state.workId === "crispy_donut";
  const isHon = state.workId === "honeycomb";
  const isPop = state.workId === "popsicle";
  const crackRadius = (isTan || isPop)
    ? (state.forceMode === "deep" ? 0.27 : 0.18)
    : (isMac || isDon || isHon)
    ? (state.forceMode === "deep" ? 0.29 : 0.19)
    : (state.forceMode === "deep" ? 0.37 : 0.24);
  const detachRadius = (isTan || isPop)
    ? (state.forceMode === "deep" ? 0.21 : 0.13)
    : (isMac || isDon || isHon)
    ? (state.forceMode === "deep" ? 0.21 : 0.14)
    : (state.forceMode === "deep" ? 0.27 : 0.16);

  let newlyCracked = 0;
  let newlyDetached = 0;
  let clingingNearby = 0;

  for (const s of shards) {
    if (s.state === 2) continue;
    const dist = s.mesh.position.distanceTo(hitPt);
    if (dist < crackRadius) {
      if (s.state === 0) {
        if (crackShard(s, state.forceMode === "deep" ? 1.25 : 0.85)) {
          newlyCracked++;
          for (const nbId of s.neighbors) {
            const nb = shards[nbId];
            if (nb && nb.state === 0 && Math.random() < (state.forceMode === "deep" ? 0.48 : 0.22)) {
              if (crackShard(nb, 0.60)) newlyCracked++;
            }
          }
        }
      } else if (s.state === 1) {
        clingingNearby++;
        s.stress += isFreshClick ? (state.forceMode === "deep" ? 0.95 : 0.45) : 0.18;
        s.targetCrackTilt = Math.min(0.58, s.targetCrackTilt + 0.08);
        s.targetCrackPopOut = Math.min(0.072, s.targetCrackPopOut + 0.011);
        if (dist < detachRadius && s.stress > (state.forceMode === "deep" ? 1.50 : 2.30)) {
          detachShard(s, hitPt, state.forceMode === "deep" ? 1.15 : 0.78);
          newlyDetached++;
        }
      }
    }
  }

  addOrUpdateSquishWell(hitPt, hitNormal, isFreshClick);
  requestRender();

  if (newlyCracked > 0 || newlyDetached > 0) {
    const lbl = audio.playCrispyCrack(newlyCracked + newlyDetached, pan);
    if (lbl) showSoundToast(lbl);
    updateStatsUI();
  } else {
    const lbl = audio.playSquishInner(clingingNearby > 0, pan, state.forceMode === "deep" ? 1.0 : 0.72);
    if (lbl) showSoundToast(lbl);
  }
}

function releaseAllActiveWells() {
  let hadActive = false;
  for (const w of squishWells) {
    if (w.active) {
      w.active = false;
      w.targetStrength = 0.0;
      hadActive = true;
    }
  }
  state.targetMacaronSquash = 0;
  if (hadActive && state.lastHitPoint) {
    audio.playRebound(worldXToPan(state.lastHitPoint.x));
  }
  pressIndicator.material.opacity = 0;
  requestRender();
}

renderer.domElement.addEventListener("pointerdown", async (ev) => {
  // Synchronous AudioContext unlock on first user gesture (required by macOS/iOS Safari!)
  audio.ensureContext();
  const unlockPromise = audio.unlockAndDecode();
  if (ev.button !== 0 || state.mode !== "squish") return;
  closeStyleMenu();
  closeWorkPicker();
  state.isPressing = true;
  container.classList.add("pressing");
  updatePointerNDC(ev);
  await unlockPromise;
  applyToyInteraction(true);
});

window.addEventListener("pointermove", (ev) => {
  if (!state.isPressing || state.mode !== "squish") return;
  updatePointerNDC(ev);
  const now = performance.now();
  if (now - state.lastPressTime > 40) {
    state.lastPressTime = now;
    applyToyInteraction(false);
  }
});

window.addEventListener("pointerup", () => {
  if (!state.isPressing) return;
  state.isPressing = false;
  container.classList.remove("pressing");
  releaseAllActiveWells();
});

function resetAndRecoatCurrentWork() {
  audio.unlockAndDecode().then(() => audio.playRecoat());
  for (const s of shards) {
    s.state = 0;
    s.stress = 0;
    s.crackTilt = 0;
    s.targetCrackTilt = 0;
    s.crackPopOut = 0;
    s.targetCrackPopOut = 0;
    s.vel.set(0, 0, 0);
    s.rotVel.set(0, 0, 0);
    s.hitFloor = false;
    s.mesh.position.copy(s.restPos);
    s.mesh.rotation.set(0, 0, 0);
    if (s.wallMesh) s.wallMesh.visible = false;
    syncShardInstAttachments(s);
  }
  if (state.workId === "tanghulu") {
    applyStylePreset(state.styleByWork.tanghulu);
  }
  for (const c of crumbs) scene.remove(c.mesh);
  crumbs.length = 0;
  squishWells.length = 0;
  state.targetMacaronSquash = 0;
  state.recoatAnim = 1.0;
  updateStatsUI();
  showSoundToast("✨ 已重裹完整脆皮");
  shadowDirty = true;
  requestRender();
}

// =============================================================================
// 8. REAL-TIME PHYSICS & ANIMATION LOOP
// =============================================================================

const clock = new THREE.Clock();
const tmpVec = new THREE.Vector3();
const tmpQuat = new THREE.Quaternion();
const tmpMat4 = new THREE.Matrix4();

function syncShardInstAttachments(s) {
  if (!s.instItems) return;
  s.mesh.updateMatrix();
  for (let k = 0; k < s.instItems.length; k++) {
    const item = s.instItems[k];
    tmpMat4.multiplyMatrices(s.mesh.matrix, item.localMat);
    item.inst.setMatrixAt(item.idx, tmpMat4);
    item.inst.instanceMatrix.needsUpdate = true;
  }
}

function computeSquishDisplacementAt(x, y, z, outVec) {
  outVec.set(0, 0, 0);
  for (let i = 0; i < squishWells.length; i++) {
    const w = squishWells[i];
    if (w.strength < 0.001) continue;
    const dx = x - w.point.x;
    const dy = y - w.point.y;
    const dz = z - w.point.z;
    const d2 = dx * dx + dy * dy + dz * dz;
    const r2 = w.radius * w.radius;
    if (d2 > r2 * 4.5) continue;

    const g = Math.exp(-d2 / (r2 * 0.72));
    const rim = Math.exp(-Math.pow((Math.sqrt(d2) - w.radius * 0.95) / (w.radius * 0.45), 2)) * 0.24;
    const floorPin = Math.min(1.0, Math.max(0.0, y) / 0.14);
    const push = (g - rim) * w.strength * floorPin;
    outVec.x -= w.normal.x * push;
    outVec.y -= w.normal.y * push;
    outVec.z -= w.normal.z * push;
  }
  return outVec;
}

let pageHidden = false;
document.addEventListener("visibilitychange", () => {
  pageHidden = document.hidden;
  if (!pageHidden) {
    clock.getDelta();
    requestRender();
  }
});

function animate() {
  requestAnimationFrame(animate);
  if (pageHidden) return;
  const dt = Math.min(clock.getDelta(), 0.045);
  frameCounter++;

  // 1. Update viscoelastic squish wells & macaron sandwich squash
  for (let i = squishWells.length - 1; i >= 0; i--) {
    const w = squishWells[i];
    const rate = w.active ? 16.0 : 2.65;
    w.strength += (w.targetStrength - w.strength) * Math.min(1.0, dt * rate);
    if (!w.active && w.strength < 0.0015) squishWells.splice(i, 1);
  }
  const macRate = state.targetMacaronSquash > state.macaronSquash ? 14.0 : 3.2;
  state.macaronSquash += (state.targetMacaronSquash - state.macaronSquash) * Math.min(1.0, dt * macRate);

  // 2. Real-time soft-body deformation (0-cost skip when completely at rest!)
  const hasWells = squishWells.length > 0 || state.macaronSquash > 0.001;
  let anyDeformed = false;
  for (let m = 0; m < deformableMeshes.length; m++) {
    const dm = deformableMeshes[m];
    if (!hasWells && !dm.hasDisp) continue;

    const pos = dm.posAttr.array;
    const rest = dm.restArray;
    const disp = dm.dispArray;
    const creamSoftness = dm.isCream ? 1.18 : 1.0;
    const lerpK = Math.min(1.0, dt * 15.0);
    let dirty = false;
    let stillDisplaced = false;

    for (let i = 0; i < pos.length; i += 3) {
      let tx = 0, ty = 0, tz = 0;
      if (hasWells) {
        computeSquishDisplacementAt(rest[i], rest[i + 1], rest[i + 2], tmpVec);
        tx = tmpVec.x * creamSoftness;
        ty = tmpVec.y * creamSoftness;
        tz = tmpVec.z * creamSoftness;

        if (state.workId === "cream_macaron" && state.macaronSquash > 0.001) {
          if (dm.isMacaronTop) {
            ty -= state.macaronSquash;
          } else if (dm.isMacaronCream) {
            const sMid = Math.sin(Math.PI * Math.max(0, Math.min(1, (rest[i + 1] - 0.34) / 0.46)));
            const bulge = state.macaronSquash * 1.45 * sMid;
            tx += rest[i] * bulge;
            tz += rest[i + 2] * bulge;
            ty -= state.macaronSquash * 0.50 * Math.max(0, (rest[i + 1] - 0.34) / 0.46);
          }
        }
      }

      const nx = disp[i] + (tx - disp[i]) * lerpK;
      const ny = disp[i + 1] + (ty - disp[i + 1]) * lerpK;
      const nz = disp[i + 2] + (tz - disp[i + 2]) * lerpK;

      if (Math.abs(nx) > 1e-4 || Math.abs(ny) > 1e-4 || Math.abs(nz) > 1e-4) {
        stillDisplaced = true;
      }
      if (Math.abs(nx - disp[i]) > 2e-5 || Math.abs(ny - disp[i + 1]) > 2e-5 || Math.abs(nz - disp[i + 2]) > 2e-5) {
        disp[i] = nx;
        disp[i + 1] = ny;
        disp[i + 2] = nz;
        pos[i] = rest[i] + nx;
        pos[i + 1] = rest[i + 1] + ny;
        pos[i + 2] = rest[i + 2] + nz;
        dirty = true;
      }
    }
    dm.hasDisp = stillDisplaced;
    if (dirty) {
      anyDeformed = true;
      dm.posAttr.needsUpdate = true;
      if (frameCounter % 3 === 0 || !stillDisplaced) {
        dm.mesh.geometry.computeVertexNormals();
      }
    }
  }

  // 3. Update Voronoi crispy shell shards (skip resting intact shards when idle!)
  let anyShardMoved = false;
  for (let i = 0; i < shards.length; i++) {
    const s = shards[i];
    if (s.state === 0 || s.state === 1) {
      if (!hasWells && !anyDeformed && s.state === 0) continue;
      if (s.state === 1 && !hasWells && !anyDeformed && Math.abs(s.targetCrackTilt - s.crackTilt) < 1e-3 && Math.abs(s.targetCrackPopOut - s.crackPopOut) < 1e-4) continue;
      if (hasWells) {
        computeSquishDisplacementAt(s.restPos.x, s.restPos.y, s.restPos.z, tmpVec);
      } else {
        tmpVec.set(0, 0, 0);
      }
      const follow = s.state === 0 ? 0.35 : 0.96;
      const macDrop = (state.workId === "cream_macaron" && s.zone === "top") ? -state.macaronSquash : 0;

      s.crackTilt += (s.targetCrackTilt - s.crackTilt) * Math.min(1.0, dt * 11.0);
      s.crackPopOut += (s.targetCrackPopOut - s.crackPopOut) * Math.min(1.0, dt * 11.0);

      s.mesh.position.set(
        s.restPos.x + tmpVec.x * follow + s.normal.x * s.crackPopOut,
        Math.max(0.012, s.restPos.y + tmpVec.y * follow + s.normal.y * s.crackPopOut + macDrop),
        s.restPos.z + tmpVec.z * follow + s.normal.z * s.crackPopOut
      );

      const squishTilt = s.state === 1 ? tmpVec.length() * 1.45 : tmpVec.length() * 0.22;
      tmpQuat.setFromAxisAngle(s.tiltAxis, s.crackTilt + squishTilt);
      s.mesh.quaternion.slerp(tmpQuat, Math.min(1.0, dt * 12.0));
      syncShardInstAttachments(s);
      anyShardMoved = true;
    } else if (s.state === 2) {
      if (!s.hitFloor || s.vel.lengthSq() > 0.002) {
        anyShardMoved = true;
        s.vel.y -= 7.8 * dt;
        s.mesh.position.addScaledVector(s.vel, dt);
        s.mesh.rotation.x += s.rotVel.x * dt;
        s.mesh.rotation.y += s.rotVel.y * dt;
        s.mesh.rotation.z += s.rotVel.z * dt;

        const rHoriz = Math.hypot(s.mesh.position.x, s.mesh.position.z);
        const minR = (state.workId === "tanghulu" || state.workId === "popsicle") ? 0.46 : state.workId === "cream_macaron" ? 0.88 : (state.workId === "crispy_donut" || state.workId === "honeycomb") ? 0.94 : 1.12;
        if (s.mesh.position.y < ((state.workId === "tanghulu" || state.workId === "popsicle") ? 1.85 : 1.15) && rHoriz < minR && rHoriz > 0.01) {
          const pushR = (minR - rHoriz) * 0.5;
          s.mesh.position.x += (s.mesh.position.x / rHoriz) * pushR;
          s.mesh.position.z += (s.mesh.position.z / rHoriz) * pushR;
        }

        if (s.mesh.position.y <= 0.018) {
          s.mesh.position.y = 0.018;
          if (!s.hitFloor) {
            s.hitFloor = true;
            audio.playShardDrop(worldXToPan(s.mesh.position.x));
          }
          s.vel.y *= -0.22;
          s.vel.x *= 0.56;
          s.vel.z *= 0.56;
          s.rotVel.multiplyScalar(0.48);
          if (Math.abs(s.vel.y) < 0.08) s.vel.y = 0;
        }
        syncShardInstAttachments(s);
      }
    }
  }

  // 4. Work #04 Strawberry spring physics
  let strawberryMoved = false;
  if (state.workId === "strawberry_cake" && (hasWells || strawberrySpring.pos.lengthSq() > 1e-6 || strawberrySpring.vel.lengthSq() > 1e-6 || strawberrySpring.rot.lengthSq() > 1e-6 || strawberrySpring.rotVel.lengthSq() > 1e-6)) {
    strawberryMoved = true;
    const kSpring = 46.0, kDamp = 6.6;
    strawberrySpring.vel.addScaledVector(strawberrySpring.pos, -kSpring * dt);
    strawberrySpring.vel.multiplyScalar(Math.max(0, 1 - kDamp * dt));
    strawberrySpring.pos.addScaledVector(strawberrySpring.vel, dt);

    strawberrySpring.rotVel.addScaledVector(strawberrySpring.rot, -kSpring * 0.9 * dt);
    strawberrySpring.rotVel.multiplyScalar(Math.max(0, 1 - kDamp * 0.9 * dt));
    strawberrySpring.rot.addScaledVector(strawberrySpring.rotVel, dt);

    computeSquishDisplacementAt(0.0, 1.06, 0.0, tmpVec);
    strawberryGroup.position.set(
      strawberrySpring.pos.x + tmpVec.x * 0.65,
      strawberrySpring.pos.y + tmpVec.y * 0.85,
      strawberrySpring.pos.z + tmpVec.z * 0.65
    );
    strawberryGroup.rotation.set(strawberrySpring.rot.x, strawberrySpring.rot.y, strawberrySpring.rot.z);
    shadowDirty = true;
  }

  // 5. Micro-crumbs physics
  let anyCrumbMoved = false;
  for (let i = 0; i < crumbs.length; i++) {
    const c = crumbs[i];
    if (!c.settled) {
      anyCrumbMoved = true;
      c.vel.y -= 8.2 * dt;
      c.mesh.position.addScaledVector(c.vel, dt);
      c.mesh.rotation.x += c.rotVel.x * dt;
      c.mesh.rotation.y += c.rotVel.y * dt;
      if (c.mesh.position.y <= 0.011) {
        c.mesh.position.y = 0.011;
        c.vel.y *= -0.24;
        c.vel.x *= 0.5;
        c.vel.z *= 0.5;
        if (c.vel.lengthSq() < 0.02) c.settled = true;
      }
    }
  }

  // 6. Recoat bounce
  let recoatMoving = false;
  if (state.recoatAnim > 0) {
    recoatMoving = true;
    state.recoatAnim = Math.max(0, state.recoatAnim - dt * 2.4);
    const bounce = 1.0 + Math.sin(state.recoatAnim * Math.PI * 2) * 0.045 * state.recoatAnim;
    toyRoot.scale.set(bounce, 2.0 - bounce, bounce);
    shadowDirty = true;
  } else {
    toyRoot.scale.set(1, 1, 1);
  }

  const controlsChanged = controls.update();
  const activeScene = needsRender || controlsChanged || hasWells || anyDeformed || anyShardMoved || strawberryMoved || anyCrumbMoved || recoatMoving;
  if (!activeScene) return;

  if (anyDeformed && frameCounter % 3 === 0) shadowDirty = true;
  if (shadowDirty && renderer.shadowMap.enabled) {
    renderer.shadowMap.needsUpdate = true;
    shadowDirty = false;
  }

  const t0 = performance.now();
  renderer.render(scene, camera);
  needsRender = false;
  const renderMs = performance.now() - t0;
  if (!turboSmoothMode && renderMs > 28) {
    slowActiveFrames++;
    if (slowActiveFrames >= 10) enableTurboSmoothMode();
  } else if (renderMs < 16 && slowActiveFrames > 0) {
    slowActiveFrames--;
  }
}

// =============================================================================
// 9. UI CONTROLS & EVENT BINDINGS
// =============================================================================

const stylePopover = document.getElementById("style-menu-popover");
const styleTriggerBtn = document.getElementById("btn-style-menu");

function openStyleMenu() {
  stylePopover.classList.remove("hidden");
  styleTriggerBtn.classList.add("open");
  styleTriggerBtn.setAttribute("aria-expanded", "true");
}

function closeStyleMenu() {
  stylePopover.classList.add("hidden");
  styleTriggerBtn.classList.remove("open");
  styleTriggerBtn.setAttribute("aria-expanded", "false");
}

styleTriggerBtn.addEventListener("click", (e) => {
  e.stopPropagation();
  if (stylePopover.classList.contains("hidden")) openStyleMenu();
  else closeStyleMenu();
});
document.getElementById("close-style-menu").addEventListener("click", closeStyleMenu);

const workPickerPopover = document.getElementById("work-picker-popover");
const workPickerTrigger = document.getElementById("btn-work-picker");

function openWorkPicker() {
  closeStyleMenu();
  workPickerPopover.classList.remove("hidden");
  workPickerTrigger.classList.add("open");
  workPickerTrigger.setAttribute("aria-expanded", "true");
}

function closeWorkPicker() {
  workPickerPopover.classList.add("hidden");
  workPickerTrigger.classList.remove("open");
  workPickerTrigger.setAttribute("aria-expanded", "false");
}

workPickerTrigger.addEventListener("click", (e) => {
  e.stopPropagation();
  if (workPickerPopover.classList.contains("hidden")) openWorkPicker();
  else closeWorkPicker();
});
document.getElementById("close-work-picker").addEventListener("click", closeWorkPicker);

// Click-to-select work cards (#01 ~ #06) — ALWAYS resets to 100% intact state!
document.querySelectorAll(".work-card-btn").forEach((card) => {
  card.addEventListener("click", async () => {
    const targetWork = card.dataset.work;
    closeWorkPicker();
    closeStyleMenu();
    if (targetWork === state.workId) {
      resetAndRecoatCurrentWork();
      return;
    }
    await loadWork(targetWork, true);
    await audio.unlockAndDecode();
    audio.playRecoat();
    const cfg = WORKS_CONFIG[targetWork];
    showSoundToast(`${cfg.icon} ${cfg.title}`);
  });
});

function setMode(mode) {
  state.mode = mode;
  const btn = document.getElementById("btn-mode-toggle");
  const icon = document.getElementById("mode-icon");
  const lbl = document.getElementById("mode-label");
  if (btn) btn.classList.toggle("active", mode === "squish");
  if (icon) icon.textContent = mode === "squish" ? "🖐" : "🔄";
  if (lbl) lbl.textContent = mode === "squish" ? "捏捏" : "旋轉";
  container.classList.toggle("squish-cursor", mode === "squish");
  controls.mouseButtons.LEFT = mode === "orbit" ? THREE.MOUSE.ROTATE : null;
}

document.getElementById("btn-mode-toggle").addEventListener("click", () => {
  setMode(state.mode === "squish" ? "orbit" : "squish");
});

document.getElementById("btn-force-toggle").addEventListener("click", () => {
  state.forceMode = state.forceMode === "deep" ? "gentle" : "deep";
  const lbl = document.getElementById("force-label");
  if (lbl) lbl.textContent = state.forceMode === "deep" ? "大力" : "輕捏";
  showSoundToast(state.forceMode === "deep" ? "⚡ 切換為：大力捏碎" : "🪶 切換為：輕捏細裂");
});

document.getElementById("btn-reset").addEventListener("click", resetAndRecoatCurrentWork);

// Mixer popover
const mixerPanel = document.getElementById("mixer-panel");
document.getElementById("btn-mixer").addEventListener("click", () => mixerPanel.classList.toggle("hidden"));
document.getElementById("close-mixer").addEventListener("click", () => mixerPanel.classList.add("hidden"));

document.getElementById("vol-crispy").addEventListener("input", (e) => {
  const v = Number(e.target.value);
  document.getElementById("val-crispy").textContent = `${v}%`;
  audio.setCrispyVolume(v / 100);
});

document.getElementById("vol-squish").addEventListener("input", (e) => {
  const v = Number(e.target.value);
  document.getElementById("val-squish").textContent = `${v}%`;
  audio.setSquishVolume(v / 100);
});

document.getElementById("test-crispy").addEventListener("click", async () => {
  await audio.unlockAndDecode();
  const lbl = audio.playCrispyCrack(3, (Math.random() - 0.5) * 0.65);
  showSoundToast(lbl || "✨ 試聽脆皮破裂聲");
});

document.getElementById("test-qq").addEventListener("click", async () => {
  await audio.unlockAndDecode();
  const lbl = audio.playSquishInner(true, (Math.random() - 0.5) * 0.65, 1.0);
  showSoundToast(lbl || "🍮 試聽內層揉捏聲");
});

document.getElementById("btn-mute").addEventListener("click", (e) => {
  audio.setMuted(!audio.muted);
  e.target.textContent = audio.muted ? "🔊" : "🔇";
  document.getElementById("btn-mixer").textContent = audio.muted ? "🔇" : "🔊";
});

// Quick Onboarding Guide Modal
const guideModal = document.getElementById("guide-modal");
function closeGuide() {
  if (guideModal) guideModal.classList.add("hidden");
}
if (guideModal) {
  document.getElementById("btn-guide")?.addEventListener("click", () => guideModal.classList.remove("hidden"));
  document.getElementById("close-guide")?.addEventListener("click", closeGuide);
  document.getElementById("btn-guide-start")?.addEventListener("click", () => {
    audio.ensureContext();
    audio.unlockAndDecode();
    closeGuide();
  });
  guideModal.addEventListener("click", (e) => {
    if (e.target === guideModal) closeGuide();
  });
}

// Concept Gallery Modal
const galleryModal = document.getElementById("gallery-modal");
document.getElementById("btn-gallery").addEventListener("click", () => galleryModal.classList.remove("hidden"));
document.getElementById("close-gallery").addEventListener("click", () => galleryModal.classList.add("hidden"));
galleryModal.addEventListener("click", (e) => {
  if (e.target === galleryModal) galleryModal.classList.add("hidden");
});

window.addEventListener("resize", () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
  requestRender();
});

// Boot Studio — Load 3D model FIRST for instant interactive startup, load audio non-blocking in background!
async function boot() {
  setMode("squish");
  loadingFill.style.width = "30%";
  loadingStatus.textContent = "載入 3D 模型…";

  // Start audio fetch in parallel (never blocks 3D scene!)
  const audioPromise = audio.loadAll().catch(() => {});

  await loadWork("crispy_donut", false);

  loadingFill.style.width = "100%";
  setTimeout(() => {
    loadingOverlay.classList.add("hidden");
    if (guideModal) guideModal.classList.remove("hidden");
  }, 120);
  requestRender();
  animate();

  audioPromise.then(() => {
    if (audio.ctx) audio.unlockAndDecode();
  });
}

boot().catch((err) => {
  console.error(err);
  loadingStatus.textContent = "載入失敗：" + err.message;
});
