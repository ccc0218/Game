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
    this.activeWork = "strawberry_cake";
    this.ready = false;
    this.decoded = false;
    this.muted = false;
    this.crispyVolume = 1.0;
    this.squishVolume = 0.95;
    this.lastSquishTime = 0;
    this.lastCrackTime = 0;
  }

  setActiveWork(workId) {
    this.activeWork = workId;
    this._applyWorkAcousticProfile();
    if (this.ctx && this.ready) {
      this.unlockAndDecode();
    }
  }

  _applyWorkAcousticProfile() {
    if (!this.highShelf || !this.lowWarm) return;
    // Tailor subtle mastering EQ to accentuate each toy's distinct physical material texture!
    const profiles = {
      strawberry_cake: { hiFreq: 3800, hiGain: 3.0, loFreq: 220, loGain: 2.2 },
      cream_macaron:   { hiFreq: 5200, hiGain: 3.8, loFreq: 320, loGain: 1.4 },
      tanghulu:        { hiFreq: 4600, hiGain: 4.5, loFreq: 260, loGain: 0.8 },
      crispy_donut:    { hiFreq: 2800, hiGain: 1.4, loFreq: 420, loGain: 3.6 },
      honeycomb:       { hiFreq: 3400, hiGain: 2.6, loFreq: 300, loGain: 3.2 },
      popsicle:        { hiFreq: 5400, hiGain: 4.2, loFreq: 280, loGain: 1.6 },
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
      this.crispyGain.gain.value = this.crispyVolume;

      this.squishGain = this.ctx.createGain();
      this.squishGain.gain.value = this.squishVolume;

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
      const manifest = portable.audioManifest;
      const b64ToAb = (b64) => {
        const bin = atob(b64);
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
        return bytes.buffer;
      };
      const fileBytes = new Map();
      const entries = Object.entries(portable.audioFiles);
      for (let i = 0; i < entries.length; i++) {
        const [fname, b64] = entries[i];
        fileBytes.set(fname, b64ToAb(b64));
        if (onProgress) onProgress((i + 1) / entries.length);
      }
      for (const [workId, workCats] of Object.entries(manifest.works)) {
        this.rawMap[workId] = {};
        this.buffers[workId] = {};
        for (const [cat, files] of Object.entries(workCats)) {
          this.rawMap[workId][cat] = files.map((f) => fileBytes.get(f));
          this.buffers[workId][cat] = [];
        }
      }
      this.ready = true;
      return;
    }

    const res = await fetch("../assets/audio/audio_manifest.json");
    const manifest = await res.json();

    const uniqueFiles = new Set();
    for (const workCats of Object.values(manifest.works)) {
      for (const files of Object.values(workCats)) {
        for (const f of files) uniqueFiles.add(f);
      }
    }

    const fileBytes = new Map();
    let loaded = 0;
    const total = uniqueFiles.size;
    await Promise.all(
      [...uniqueFiles].map(async (f) => {
        const resp = await fetch(`../assets/audio/${f}`);
        fileBytes.set(f, await resp.arrayBuffer());
        loaded++;
        if (onProgress) onProgress(loaded / total);
      })
    );

    for (const [workId, workCats] of Object.entries(manifest.works)) {
      this.rawMap[workId] = {};
      this.buffers[workId] = {};
      for (const [cat, files] of Object.entries(workCats)) {
        this.rawMap[workId][cat] = files.map((f) => fileBytes.get(f));
        this.buffers[workId][cat] = [];
      }
    }
    this.ready = true;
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

    await decodeWork(this.activeWork);
    this.decoded = true;

    // Decode all other works silently in background
    if (!this._bgDecodingStarted) {
      this._bgDecodingStarted = true;
      for (const wId of Object.keys(this.rawMap)) {
        if (wId !== this.activeWork) decodeWork(wId);
      }
    }
  }

  setCrispyVolume(v) {
    this.crispyVolume = v;
    if (this.crispyGain) this.crispyGain.gain.value = v;
  }

  setSquishVolume(v) {
    this.squishVolume = v;
    if (this.squishGain) this.squishGain.gain.value = v;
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
    if (now - this.lastCrackTime < 38) return null;
    this.lastCrackTime = now;

    const w = this.activeWork;
    let category = "crispy_snap";
    const labels = {
      strawberry_cake: {
        snap: "✨ 咔嚓！厚實糖霜脆皮裂開",
        shatter: "💥 嘎嘣脆！大面積糖衣脆皮爆裂",
        hairline: "⚡ 嘶咔—細緻糖霜裂紋",
      },
      cream_macaron: {
        snap: "🩷 喀嚓！空心蛋白酥脆殼破開",
        shatter: "💥 酥脆喀拉拉！馬卡龍蛋白酥全面崩碎",
        hairline: "⚡ 噠喀—蛋殼狀細緻脆紋蔓延",
      },
      tanghulu: {
        snap: "💎 咔嘣！冰糖玻璃外殼清脆裂開",
        shatter: "💥 叮咔爆碎！整層結晶冰糖崩裂",
        hairline: "⚡ 嘶叮—晶透冰糖細紋蔓延",
      },
      crispy_donut: {
        snap: "🍫 咔扣！厚實巧克力脆衣斷裂",
        shatter: "💥 嘎嘣咔扣！整片巧克力淋面脆裂",
        hairline: "⚡ 喀噠—厚巧脆皮細微斷紋",
      },
      honeycomb: {
        snap: "🍯 啵咔咔！六角蜂蠟封蓋壓破",
        shatter: "💥 咔嚓爆蜜！整排蜂巢氣室連環崩碎",
        hairline: "⚡ 嘶啵—結晶蜜蠟細紋裂開",
      },
      popsicle: {
        snap: "❄️ 咔嚓！極冷冰脆雪糕殼裂開",
        shatter: "💥 冰脆咔拉！冷凍巧殼整片崩落",
        hairline: "⚡ 嘶咔—冰霜薄殼細紋延伸",
      },
    };
    const lset = labels[w] || labels.strawberry_cake;
    let label = lset.snap;

    if (shardsCracked >= 3) {
      category = "crispy_shatter";
      label = lset.shatter;
    } else if (shardsCracked === 1 && Math.random() < 0.34) {
      category = "crispy_hairline";
      label = lset.hairline;
    }

    const ok = this._playBuffer(category, this.crispyGain, {
      pan,
      rateMin: 0.87,
      rateMax: 1.15,
      gain: Math.min(1.25, 0.90 + shardsCracked * 0.08),
    });

    // Stochastic secondary layering for organic non-repeating ASMR depth!
    if (ok && (shardsCracked >= 2 || Math.random() < 0.35)) {
      const oppPan = Math.max(-0.85, Math.min(0.85, pan + (Math.random() - 0.5) * 0.85));
      this._playBuffer(Math.random() < 0.65 ? "crispy_hairline" : "crispy_snap", this.crispyGain, {
        pan: oppPan,
        rateMin: 0.92,
        rateMax: 1.22,
        gain: 0.38 + Math.random() * 0.24,
        delaySec: 0.018 + Math.random() * 0.044,
      });
      if (shardsCracked >= 2) {
        this._playBuffer("squish_crunch", this.squishGain, {
          pan: pan * 0.65,
          rateMin: 0.90,
          rateMax: 1.12,
          gain: 0.38 + Math.random() * 0.18,
          delaySec: 0.032 + Math.random() * 0.035,
        });
      }
    }
    return label;
  }

  playSquishInner(hasCrushedShardsNearby = true, pan = 0, intensity = 1.0) {
    const now = performance.now();
    if (now - this.lastSquishTime < 130) return null;
    this.lastSquishTime = now;

    const w = this.activeWork;
    const category = hasCrushedShardsNearby ? "squish_crunch" : "squish_soft";
    const labels = {
      strawberry_cake: hasCrushedShardsNearby
        ? "🍮 噗啾咔滋！QQ 海綿蛋糕＋碎脆皮揉捏"
        : "🍰 咕啾彈彈！柔軟千層蛋糕與鮮奶油",
      cream_macaron: hasCrushedShardsNearby
        ? "🧈 噗哧沙沙！濃郁奶油夾心＋蛋白酥碎屑"
        : "🧁 啵滋滑順！厚實法式奶油內餡擠壓",
      tanghulu: hasCrushedShardsNearby
        ? "🍓 噗滋嘎吱！爆汁果肉＋冰糖碎碴嚼脆"
        : "💧 噗啾水潤！多汁 Q 彈鮮果按壓",
      crispy_donut: hasCrushedShardsNearby
        ? "🍩 呼嘶咔扣！蓬鬆麵包氣孔＋厚巧碎塊"
        : "🥐 呼嘶蓬鬆！空氣感布里歐甜甜圈按壓",
      honeycomb: hasCrushedShardsNearby
        ? "🍯 咕嚕咔滋！濃稠流心蜂蜜＋嚼脆蜂蠟"
        : "✨ 咕嚕滋啵！厚實天然蜂蜜爆漿湧出",
      popsicle: hasCrushedShardsNearby
        ? "🍦 沙沙咔滋！綿密雪酪微冰沙＋杏仁脆殼"
        : "❄️ 沙沙綿密！冰涼絲滑冰淇淋按壓",
    };

    this._playBuffer(category, this.squishGain, {
      pan,
      rateMin: 0.87,
      rateMax: 1.14,
      gain: 0.78 + 0.30 * intensity,
    });

    // Occasional subtle secondary crispy-flake micro-tick while kneading broken pieces
    if (hasCrushedShardsNearby && Math.random() < 0.42) {
      this._playBuffer("crispy_hairline", this.crispyGain, {
        pan: pan + (Math.random() - 0.5) * 0.7,
        rateMin: 0.95,
        rateMax: 1.24,
        gain: 0.25 + Math.random() * 0.18,
        delaySec: 0.025 + Math.random() * 0.055,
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
