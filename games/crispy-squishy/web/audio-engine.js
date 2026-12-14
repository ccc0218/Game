/**
 * Multi-Texture Stochastic Binaural ASMR Audio Engine (v3)
 *
 * Powers 4 completely distinct acoustic worlds (137 binaural WAV clips):
 *  #01 `strawberry_cake`: Glossy candy-wax snap + bouncy moist QQ sponge & cream
 *  #02 `cream_macaron`:   Hollow airy baked meringue eggshell + rich velvety buttercream squelch & pop
 *  #03 `tanghulu`:        High-Q crystal glass-candy shatter + watery juicy fruit bursts
 *  #04 `crispy_donut`:    Deep chunky tempered chocolate shell snap + soft airy brioche bread foam
 *
 * Rich Randomness Features:
 *  - Fisher-Yates shuffled deck per (work, category) -> zero stale back-to-back repeats
 *  - Per-voice dynamic BiquadFilter timbre morphing (random center freq & +/-3.5 dB color)
 *  - Wide organic playback-rate & stereo pan micro-jitter
 *  - Stochastic multi-layer secondary fracture / air-puff echoes with binaural ear spread
 */

export class AsmrAudioEngine {
  constructor() {
    this.ctx = null;
    this.masterGain = null;
    this.crispyGain = null;
    this.squishGain = null;
    this.highShelf = null;
    this.lowWarm = null;
    this.buffers = { strawberry_cake: {}, cream_macaron: {}, tanghulu: {}, crispy_donut: {}, honeycomb: {}, popsicle: {} };
    this.rawMap = { strawberry_cake: {}, cream_macaron: {}, tanghulu: {}, crispy_donut: {}, honeycomb: {}, popsicle: {} };
    this.decks = {}; // Fisher-Yates shuffled index bags for rich non-repetitive randomness!
    this.manifest = null;
    this._fetchedWorks = new Set();
    this._decodedWorks = new Set();
    this.activeWork = "strawberry_cake";
    this.ready = false;
    this.decoded = false;
    this.muted = false;
    this.crispyVolume = 0.60;
    this.squishVolume = 0.60;
    this.lastSquishTime = 0;
    this.lastCrackTime = 0;
  }

  async setActiveWork(workId) {
    this.activeWork = workId;
    this._applyWorkAcousticProfile();
    await this.ensureWorkLoaded(workId);
    if (this.ctx && this.ready) {
      this.unlockAndDecode();
    }
  }

  _applyWorkAcousticProfile() {
    if (!this.highShelf || !this.lowWarm) return;
    // Tailor subtle mastering EQ to accentuate each toy's distinct physical material texture!
    const profiles = {
      strawberry_cake: { hiFreq: 3600, hiGain: 4.2, loFreq: 240, loGain: -2.0 },
      cream_macaron:   { hiFreq: 5000, hiGain: 4.5, loFreq: 300, loGain: 0.4 },
      tanghulu:        { hiFreq: 4400, hiGain: 5.0, loFreq: 260, loGain: 0.0 },
      crispy_donut:    { hiFreq: 2900, hiGain: 3.2, loFreq: 380, loGain: 1.6 },
      honeycomb:       { hiFreq: 3400, hiGain: 3.8, loFreq: 280, loGain: 1.5 },
      popsicle:        { hiFreq: 5200, hiGain: 4.8, loFreq: 260, loGain: 0.8 },
    };
    const p = profiles[this.activeWork] || profiles.strawberry_cake;
    this.highShelf.frequency.value = p.hiFreq;
    this.highShelf.gain.value = p.hiGain;
    this.lowWarm.frequency.value = p.loFreq;
    this.lowWarm.gain.value = p.loGain;
  }

  ensureContext() {
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      this.ctx = new AudioCtx();
      this.masterGain = this.ctx.createGain();
      this.masterGain.gain.value = this.muted ? 0.0 : 1.0;

      this.highShelf = this.ctx.createBiquadFilter();
      this.highShelf.type = "highshelf";

      this.lowWarm = this.ctx.createBiquadFilter();
      this.lowWarm.type = "lowshelf";

      this._applyWorkAcousticProfile();

      const comp = this.ctx.createDynamicsCompressor();
      comp.threshold.value = -12;
      comp.knee.value = 10;
      comp.ratio.value = 4.0;
      comp.attack.value = 0.0015;
      comp.release.value = 0.11;

      this.crispyGain = this.ctx.createGain();
      this.crispyGain.gain.value = this.crispyVolume * 1.58;

      this.squishGain = this.ctx.createGain();
      this.squishGain.gain.value = this.squishVolume * 0.58;

      this.crispyGain.connect(this.highShelf);
      this.squishGain.connect(this.lowWarm);
      this.highShelf.connect(comp);
      this.lowWarm.connect(comp);
      comp.connect(this.masterGain);
      this.masterGain.connect(this.ctx.destination);
    }
    if (this.ctx.state === "suspended") {
      this.ctx.resume().catch(() => {});
    }
  }

  async loadAll(onProgress) {
    const portable = window.__PORTABLE_BUNDLE__;
    if (portable && portable.audioManifest && portable.audioFiles) {
      this.manifest = portable.audioManifest;
      // Lazily decode base64 per work on demand -> eliminates multi-second startup stall!
      this.ready = true;
      await this.ensureWorkLoaded(this.activeWork, onProgress);
      return;
    }

    const res = await fetch("../assets/audio/audio_manifest.json");
    this.manifest = await res.json();
    this.ready = true;
    await this.ensureWorkLoaded(this.activeWork, onProgress);
  }

  async ensureWorkLoaded(workId, onProgress) {
    if (!this.manifest || this._fetchedWorks.has(workId)) return;
    this._fetchedWorks.add(workId);
    const workCats = this.manifest.works[workId];
    if (!workCats) return;

    const portable = window.__PORTABLE_BUNDLE__;
    const uniqueFiles = new Set();
    for (const files of Object.values(workCats)) {
      for (const f of files) uniqueFiles.add(f);
    }

    const fileBytes = new Map();
    if (portable && portable.audioFiles) {
      const b64ToAb = (b64) => {
        const bin = atob(b64);
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
        return bytes.buffer;
      };
      const arr = [...uniqueFiles];
      for (let i = 0; i < arr.length; i++) {
        const fname = arr[i];
        if (portable.audioFiles[fname]) fileBytes.set(fname, b64ToAb(portable.audioFiles[fname]));
        if (onProgress) onProgress((i + 1) / arr.length);
      }
    } else {
      let loaded = 0;
      const total = uniqueFiles.size || 1;
      await Promise.all(
        [...uniqueFiles].map(async (f) => {
          const resp = await fetch(`../assets/audio/${f}`);
          fileBytes.set(f, await resp.arrayBuffer());
          loaded++;
          if (onProgress) onProgress(loaded / total);
        })
      );
    }

    this.rawMap[workId] = {};
    this.buffers[workId] = {};
    for (const [cat, files] of Object.entries(workCats)) {
      this.rawMap[workId][cat] = files.map((f) => fileBytes.get(f)).filter(Boolean);
      this.buffers[workId][cat] = [];
    }
  }

  async unlockAndDecode() {
    this.ensureContext();
    // Play a 1-sample silent buffer synchronously to guarantee macOS/iOS Safari AudioContext unlock!
    if (!this._safariUnlocked && this.ctx) {
      this._safariUnlocked = true;
      try {
        const silent = this.ctx.createBuffer(1, 1, 22050);
        const s = this.ctx.createBufferSource();
        s.buffer = silent;
        s.connect(this.ctx.destination);
        s.start(0);
      } catch (_) {}
    }
    if (!this.ready) return;

    // Decode the active work FIRST for instant zero-lag response on macOS Safari & Windows,
    // then lazily decode remaining works in the background!
    const decodeWork = async (workId) => {
      if (this._decodedWorks?.has(workId)) return;
      if (!this._decodedWorks) this._decodedWorks = new Set();
      this._decodedWorks.add(workId);
      const workCats = this.rawMap[workId];
      if (!workCats) return;
      const tasks = [];
      for (const [cat, arr] of Object.entries(workCats)) {
        this.buffers[workId][cat] = [];
        for (const ab of arr) {
          const copy = ab.slice(0);
          tasks.push(
            new Promise((resolve) => {
              // Support both Promise and legacy Safari callback signatures for decodeAudioData
              const p = this.ctx.decodeAudioData(
                copy,
                (buf) => {
                  this.buffers[workId][cat].push(buf);
                  resolve();
                },
                () => resolve()
              );
              if (p && typeof p.catch === "function") p.catch(() => resolve());
            })
          );
        }
      }
      await Promise.all(tasks);
    };

    await this.ensureWorkLoaded(this.activeWork);
    await decodeWork(this.activeWork);
    this.decoded = true;
  }

  setCrispyVolume(v) {
    this.crispyVolume = v;
    if (this.crispyGain) this.crispyGain.gain.value = v * 1.58;
  }

  setSquishVolume(v) {
    this.squishVolume = v;
    if (this.squishGain) this.squishGain.gain.value = v * 0.58;
  }

  setMuted(muted) {
    this.muted = muted;
    if (this.masterGain) this.masterGain.gain.value = muted ? 0.0 : 1.0;
  }

  /** Fisher-Yates shuffled deck selection guarantees rich non-repetitive randomness! */
  _pickRandomBuffer(category) {
    const workBufs = this.buffers[this.activeWork];
    if (!workBufs) return null;
    const list = workBufs[category];
    if (!list || list.length === 0) return null;
    if (list.length === 1) return list[0];

    const key = `${this.activeWork}:${category}`;
    let deck = this.decks[key];
    if (!deck || deck.length === 0) {
      deck = Array.from({ length: list.length }, (_, i) => i);
      for (let i = deck.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [deck[i], deck[j]] = [deck[j], deck[i]];
      }
      this.decks[key] = deck;
    }
    return list[deck.pop()];
  }

  _playBuffer(category, bus, { pan = 0, rateMin = 0.87, rateMax = 1.15, gain = 1.0, delaySec = 0, morph = true } = {}) {
    if (this.muted) return false;
    this.ensureContext();
    if (!this.decoded) {
      this.unlockAndDecode();
      return false;
    }
    const buf = this._pickRandomBuffer(category);
    if (!buf) return false;

    const src = this.ctx.createBufferSource();
    src.buffer = buf;
    src.playbackRate.value = rateMin + Math.random() * (rateMax - rateMin);

    // Subtle per-trigger organic timbre morphing filter -> every single pinch sounds alive & unique!
    let chainOut = src;
    if (morph) {
      const tone = this.ctx.createBiquadFilter();
      tone.type = "peaking";
      tone.frequency.value = 650 + Math.random() * 4600;
      tone.Q.value = 0.9 + Math.random() * 1.4;
      tone.gain.value = (Math.random() - 0.5) * 7.0; // +/- 3.5 dB organic spectral variation
      src.connect(tone);
      chainOut = tone;
    }

    const gNode = this.ctx.createGain();
    gNode.gain.value = gain * (0.90 + Math.random() * 0.22);
    chainOut.connect(gNode);

    const panJitter = pan + (Math.random() - 0.5) * 0.24;
    const panner = this.ctx.createStereoPanner ? this.ctx.createStereoPanner() : null;
    if (panner) {
      panner.pan.value = Math.max(-0.88, Math.min(0.88, panJitter));
      gNode.connect(panner);
      panner.connect(bus);
    } else {
      gNode.connect(bus);
    }

    src.start(this.ctx.currentTime + delaySec);
    return true;
  }

  playCrispyCrack(shardsCracked = 1, pan = 0) {
    const now = performance.now();
    if (now - this.lastCrackTime < 20) return null;
    this.lastCrackTime = now;

    const w = this.activeWork;
    let category = "crispy_snap";
    const labels = {
      strawberry_cake: { snap: "✨ 咔嚓！糖霜脆裂", shatter: "💥 嘎嘣！大片脆爆", hairline: "⚡ 嘶咔—脆紋" },
      cream_macaron:   { snap: "🩷 喀嚓！酥殼裂開", shatter: "💥 喀拉！蛋白酥爆碎", hairline: "⚡ 噠喀—蛋殼裂紋" },
      tanghulu:        { snap: "💎 咔嘣！糖衣裂開", shatter: "💥 叮咔！冰糖爆碎", hairline: "⚡ 嘶叮—糖衣細紋" },
      crispy_donut:    { snap: "🍫 咔扣！巧衣斷裂", shatter: "💥 嘎嘣！厚巧脆裂", hairline: "⚡ 喀噠—巧衣裂紋" },
      honeycomb:       { snap: "🍯 啵咔！蜂蠟壓破", shatter: "💥 咔嚓！蜂巢連爆", hairline: "⚡ 嘶啵—蜂蠟細紋" },
      popsicle:        { snap: "❄️ 咔嚓！冰殼裂開", shatter: "💥 咔拉！冰脆崩落", hairline: "⚡ 嘶咔—冰霜裂紋" },
    };
    const lset = labels[w] || labels.strawberry_cake;
    let label = lset.snap;

    if (shardsCracked >= 3) {
      category = "crispy_shatter";
      label = lset.shatter;
    } else if (shardsCracked === 1 && Math.random() < 0.25) {
      category = "crispy_hairline";
      label = lset.hairline;
    }

    const ok = this._playBuffer(category, this.crispyGain, {
      pan,
      rateMin: 0.88,
      rateMax: 1.16,
      gain: Math.min(1.42, 1.05 + shardsCracked * 0.10),
    });

    // High-density crispy crackle layering so every pinch delivers rich crunchy ASMR!
    if (ok && (shardsCracked >= 1 || Math.random() < 0.68)) {
      const oppPan = Math.max(-0.85, Math.min(0.85, pan + (Math.random() - 0.5) * 0.85));
      this._playBuffer(Math.random() < 0.55 ? "crispy_snap" : "crispy_hairline", this.crispyGain, {
        pan: oppPan,
        rateMin: 0.92,
        rateMax: 1.24,
        gain: 0.56 + Math.random() * 0.28,
        delaySec: 0.015 + Math.random() * 0.036,
      });
      if (shardsCracked >= 2) {
        this._playBuffer("crispy_hairline", this.crispyGain, {
          pan: -oppPan * 0.6,
          rateMin: 0.96,
          rateMax: 1.28,
          gain: 0.42 + Math.random() * 0.20,
          delaySec: 0.042 + Math.random() * 0.040,
        });
      }
    }
    return label;
  }

  playSquishInner(hasCrushedShardsNearby = true, pan = 0, intensity = 1.0) {
    const now = performance.now();
    if (now - this.lastSquishTime < 155) return null;
    this.lastSquishTime = now;

    const w = this.activeWork;
    const category = hasCrushedShardsNearby ? "squish_crunch" : "squish_soft";
    const labels = {
      strawberry_cake: hasCrushedShardsNearby ? "🍰 咔滋！蛋糕＋碎脆皮" : "🍰 柔軟蛋糕按壓",
      cream_macaron:   hasCrushedShardsNearby ? "🧈 沙沙！奶油＋酥屑" : "🧁 厚奶油夾心",
      tanghulu:        hasCrushedShardsNearby ? "🍓 嘎吱！果肉＋糖碎" : "💧 多汁鮮果按壓",
      crispy_donut:    hasCrushedShardsNearby ? "🍩 咔扣！麵包＋巧碎" : "🥐 蓬鬆麵包按壓",
      honeycomb:       hasCrushedShardsNearby ? "🍯 咔滋！流蜜＋蜂蠟" : "✨ 濃稠蜂蜜湧出",
      popsicle:        hasCrushedShardsNearby ? "🍦 咔滋！雪酪＋脆殼" : "❄️ 冰沙冰淇淋",
    };

    this._playBuffer(category, this.squishGain, {
      pan,
      rateMin: 0.88,
      rateMax: 1.14,
      gain: 0.65 + 0.24 * intensity,
    });

    // Crisp shard crunching accompaniment whenever kneading broken shell!
    if (hasCrushedShardsNearby && Math.random() < 0.82) {
      this._playBuffer(Math.random() < 0.55 ? "crispy_snap" : "crispy_hairline", this.crispyGain, {
        pan: pan + (Math.random() - 0.5) * 0.72,
        rateMin: 0.94,
        rateMax: 1.24,
        gain: 0.52 + Math.random() * 0.26,
        delaySec: 0.016 + Math.random() * 0.042,
      });
    }
    return labels[w] || labels.strawberry_cake;
  }

  playRebound(pan = 0) {
    this._playBuffer("rebound", this.squishGain, {
      pan,
      rateMin: 0.89,
      rateMax: 1.12,
      gain: 0.70,
    });
  }

  playShardDrop(pan = 0) {
    this._playBuffer("shard_drop", this.crispyGain, {
      pan,
      rateMin: 0.85,
      rateMax: 1.22,
      gain: 0.52,
    });
  }

  playRecoat() {
    this._playBuffer("recoat", this.crispyGain, {
      pan: 0,
      rateMin: 0.97,
      rateMax: 1.04,
      gain: 0.82,
      morph: false,
    });
  }
}
