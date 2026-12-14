"""
Ultra-Satisfying Close-Mic Binaural ASMR Audio Bank Synthesizer (v2)
for Digital Crispy Squishy Studio (數位脆皮捏捏)

Generates 65 distinct 44.1kHz stereo binaural WAV clips across TWO COMPLETELY DIFFERENT acoustic worlds:

WORK #01 — STRAWBERRY LAYER CAKE (`cake_*`):
  * Dense glassy candy-wax crispy shell snap & heavy cascading shatter (2.2-9 kHz + soft sponge cushion)
  * Bouncy moist QQ silicone/sponge compression + sticky cream micro-pops + waxy shard grind
  * Slow-rising memory-foam QQ rebound

WORK #02 — CRISPY CREAM MACARON (`macaron_*`):
  * Hollow resonant baked meringue/eggshell dome crunch (distinctive 620/1180/1950 Hz hollow shell cavity
    modes + ultra-dry papery 4.5-16 kHz wafer crumble shower!)
  * Rich, thick, velvety-wet buttercream/ganache squelch & creamy suction pops + dry meringue crumbles!
  * Sticky buttercream fingertip lift-off pop ("啵!") & feather-light papery meringue flake drops
"""

import json
import math
from pathlib import Path
import wave

import numpy as np
from scipy.signal import butter, lfilter

BASE_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = BASE_DIR / "assets" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

SR = 44100


def bp_filter(sig, low_hz, high_hz, order=3):
    nyq = SR * 0.5
    lo = max(25.0, min(low_hz, nyq - 250.0)) / nyq
    hi = max(lo + 0.01, min(high_hz, nyq - 120.0)) / nyq
    b, a = butter(order, [lo, hi], btype="band")
    return lfilter(b, a, sig)


def lp_filter(sig, cut_hz, order=3):
    nyq = SR * 0.5
    c = max(25.0, min(cut_hz, nyq - 120.0)) / nyq
    b, a = butter(order, c, btype="low")
    return lfilter(b, a, sig)


def hp_filter(sig, cut_hz, order=2):
    nyq = SR * 0.5
    c = max(25.0, min(cut_hz, nyq - 120.0)) / nyq
    b, a = butter(order, c, btype="high")
    return lfilter(b, a, sig)


def add_close_mic_intimacy(buf_l, buf_r):
    """Add ultra-short tabletop early reflections (2.5-6 ms) for 3Dio close-mic physical realism."""
    d1 = int(0.0028 * SR)
    d2 = int(0.0053 * SR)
    out_l = buf_l.copy()
    out_r = buf_r.copy()
    if len(buf_l) > d2 + 10:
        out_l[d1:] += buf_r[:-d1] * 0.10
        out_r[d1:] += buf_l[:-d1] * 0.10
        out_l[d2:] += lp_filter(buf_l[:-d2], 4500.0, order=1) * 0.06
        out_r[d2:] += lp_filter(buf_r[:-d2], 4500.0, order=1) * 0.06
    return out_l, out_r


def save_stereo_wav(path: Path, left: np.ndarray, right: np.ndarray, target_peak=0.92):
    left, right = add_close_mic_intimacy(left, right)
    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo))) + 1e-9
    stereo = stereo * (target_peak / peak)
    # Warm analog soft-clipping enhances crisp ASMR transient punch ("更爽!")
    stereo = np.tanh(stereo * 1.38) / np.tanh(1.38) * target_peak
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def add_stereo_event(buf_l, buf_r, start_idx, mono_sig, pan=0.0, gain=1.0, haas_ms=0.0):
    n = len(mono_sig)
    haas_samples = int(abs(haas_ms) * SR / 1000.0)
    idx_l = start_idx + (haas_samples if pan > 0 else 0)
    idx_r = start_idx + (haas_samples if pan < 0 else 0)
    g_l = gain * math.sqrt(max(0.0, 0.5 * (1.0 - pan)))
    g_r = gain * math.sqrt(max(0.0, 0.5 * (1.0 + pan)))
    if 0 <= idx_l < len(buf_l):
        end_l = min(len(buf_l), idx_l + n)
        buf_l[idx_l:end_l] += mono_sig[: end_l - idx_l] * g_l
    if 0 <= idx_r < len(buf_r):
        end_r = min(len(buf_r), idx_r + n)
        buf_r[idx_r:end_r] += mono_sig[: end_r - idx_r] * g_r


# =============================================================================
# PART A: WORK #01 — CAKE WAX-GLAZE + BOUNCY QQ SPONGE & CREAM ASMR
# =============================================================================

def make_wax_glaze_snap_grain(rng, duration_ms=16.0, center_hz=3600.0, weight=1.0):
    """
    Physical shock-front fracture impulse for dense glossy candy-wax glaze:
    asymmetric sharp crack impulse + glassy plate snap + weighty mid-low body pop!
    """
    n = max(80, int(SR * duration_ms / 1000.0))
    t = np.arange(n, dtype=np.float64) / SR
    noise = rng.normal(0.0, 1.0, n)

    # Asymmetric shock front (steep 0.15ms rise, snappy decay -> unmistakable physical CRACK!)
    shock_sign = 1.0 if rng.random() > 0.5 else -1.0
    shock = shock_sign * (1.0 - np.exp(-t / 0.00012)) * np.exp(-t / rng.uniform(0.00035, 0.00085)) * 1.45

    imp_env = np.exp(-t / rng.uniform(0.00055, 0.0014))
    tail_env = np.exp(-t / rng.uniform(0.0028, 0.0055)) * (1.0 - np.exp(-t / 0.00025))

    # Crisp candy-wax mid-high snap (2.0 - 11.5 kHz)
    crack_hi = bp_filter(noise, center_hz * 0.58, min(15500.0, center_hz * 2.8), order=2) * imp_env * 1.65
    # Punchy dense wax body crack (450 - 1900 Hz — gives that addictively weighty "嘎嘣!" satisfaction!)
    body_snap = bp_filter(noise, 450.0, 1950.0, order=2) * tail_env * (0.95 * weight)

    # Glassy wax fracture modes
    modes = np.zeros(n)
    for _ in range(3):
        fm = center_hz * rng.uniform(0.65, 1.85)
        modes += np.sin(2.0 * math.pi * fm * t + rng.uniform(0, 6.28)) * np.exp(-t / rng.uniform(0.001, 0.0032)) * 0.30

    grain = shock * 0.65 + crack_hi + body_snap + modes
    fade = min(28, n // 4)
    grain[-fade:] *= np.linspace(1.0, 0.0, fade)
    return grain


def generate_cake_crispy_clip(seed, style="snap"):
    rng = np.random.default_rng(seed)
    if style == "snap":
        dur = rng.uniform(0.28, 0.38)
        n_grains = int(rng.integers(14, 22))
    elif style == "shatter":
        dur = rng.uniform(0.42, 0.58)
        n_grains = int(rng.integers(26, 40))
    else:  # hairline
        dur = rng.uniform(0.28, 0.40)
        n_grains = int(rng.integers(14, 22))

    n_samp = int(SR * dur)
    buf_l = np.zeros(n_samp)
    buf_r = np.zeros(n_samp)
    t_all = np.arange(n_samp) / SR

    # Light tactile fingertip micro-tap (high-passed > 360 Hz — zero bass/drum thump!)
    tap_noise = bp_filter(rng.normal(0, 1, n_samp), 420.0, 1650.0, order=2)
    tap_env = np.exp(-((t_all - 0.014) / 0.010) ** 2) * (0.16 if style != "hairline" else 0.08)
    buf_l += tap_noise * tap_env
    buf_r += tap_noise * tap_env

    for i in range(n_grains):
        if style == "snap":
            # Crisp pre-tick -> EXPLOSIVE bright double snap -> dense cascading crispy flakes!
            if i == 0:
                t_ms, gain, freq, w = rng.uniform(2.0, 6.0), 0.45, rng.uniform(5400, 8400), 0.5
            elif i < 5:
                t_ms, gain, freq, w = rng.uniform(8.0, 24.0), rng.uniform(1.15, 1.68), rng.uniform(2800, 5400), 1.35
            else:
                t_ms = rng.uniform(20.0, (dur - 0.035) * 1000.0)
                gain = rng.uniform(0.32, 0.92) * (1.0 - 0.40 * (t_ms / (dur * 1000.0)))
                freq = rng.uniform(3400, 9600)
                w = rng.uniform(0.6, 1.05)
        elif style == "shatter":
            prog = (i / n_grains) ** 1.10
            t_ms = max(2.0, 6.0 + prog * (dur - 0.05) * 1000.0 + rng.uniform(-11.0, 11.0))
            gain = rng.uniform(0.62, 1.60) * (1.18 - 0.42 * prog)
            freq = rng.uniform(2600, 9400)
            w = rng.uniform(0.85, 1.35) if i % 3 == 0 else rng.uniform(0.50, 0.90)
        else:  # hairline
            prog = i / n_grains
            t_ms = max(2.0, 3.0 + prog * (dur - 0.045) * 1000.0 + rng.uniform(-6.0, 6.0))
            gain = rng.uniform(0.38, 1.05) * (0.68 + 0.55 * prog)
            freq = rng.uniform(5000, 11200)
            w = 0.55

        g = make_wax_glaze_snap_grain(rng, duration_ms=rng.uniform(9.0, 20.0), center_hz=freq, weight=w)
        pan = rng.uniform(-0.68, 0.68)
        add_stereo_event(buf_l, buf_r, int(t_ms * SR / 1000.0), g, pan=pan, gain=gain, haas_ms=rng.uniform(0.18, 0.65))

    # Sparkling high-air crisp presence & clean sub-bass cut (zero muddy boom)
    buf_l = hp_filter(buf_l, 320.0, order=2)
    buf_r = hp_filter(buf_r, 320.0, order=2)
    buf_l += hp_filter(buf_l, 3200.0, order=1) * 0.36
    buf_r += hp_filter(buf_r, 3200.0, order=1) * 0.36

    fo = int(0.025 * SR)
    buf_l[-fo:] *= np.linspace(1.0, 0.0, fo)
    buf_r[-fo:] *= np.linspace(1.0, 0.0, fo)
    return buf_l, buf_r


def generate_cake_squish_qq_clip(seed, crushed_amount=0.82):
    """
    Pure realistic open-cell chiffon sponge & whipped cream ASMR:
    - ZERO synthetic bass/drum sine sweeps!
    - Soft porous air-cell compression hiss + fine bubble foam rustle + delicate cream micro-pops
    - Generous embedded crispy glaze shard crunch when crushed_amount > 0
    """
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.30, 0.44)
    n_samp = int(SR * dur)
    t = np.arange(n_samp, dtype=np.float64) / SR
    buf_l = np.zeros(n_samp)
    buf_r = np.zeros(n_samp)

    # 1. Realistic open-cell chiffon sponge air squeeze (two airy noise bands, strictly >340 Hz!)
    peak_t = dur * rng.uniform(0.28, 0.44)
    press_env = np.exp(-((t - peak_t) / (dur * 0.25)) ** 2) * (1.0 - np.exp(-t / 0.018))
    pore_env = np.exp(-((t - peak_t * 1.12) / (dur * 0.22)) ** 2) * (1.0 - np.exp(-t / 0.012))

    # Soft muffled cushion air movement (420 - 1550 Hz) + silky porous sponge rustle (1800 - 5200 Hz)
    air_l = bp_filter(rng.normal(0, 1, n_samp), rng.uniform(420, 560), rng.uniform(1350, 1850), order=2)
    air_r = bp_filter(rng.normal(0, 1, n_samp), rng.uniform(420, 560), rng.uniform(1350, 1850), order=2)
    pore_l = bp_filter(rng.normal(0, 1, n_samp), rng.uniform(1800, 2400), rng.uniform(4800, 6800), order=2)
    pore_r = bp_filter(rng.normal(0, 1, n_samp), rng.uniform(1800, 2400), rng.uniform(4800, 6800), order=2)

    # Subtle micro-granular amplitude modulation (real sponge fibers compressing unevenly)
    fibers = 0.72 + 0.28 * np.abs(lp_filter(rng.normal(0, 1, n_samp), 48.0, order=2))
    buf_l += (air_l * press_env * 0.56 + pore_l * pore_env * 0.44) * fibers
    buf_r += (air_r * press_env * 0.56 + pore_r * pore_env * 0.44) * fibers

    # 2. Delicate airy foam micro-crackles / whipped-cream bubble pops (no tonal bass!)
    for _ in range(int(rng.integers(10, 20))):
        pt0 = np.clip(rng.normal(peak_t, dur * 0.22), 0.015, dur - 0.03)
        plen = int(SR * rng.uniform(0.004, 0.011))
        pt = np.arange(plen) / SR
        pnoise = bp_filter(rng.normal(0, 1, plen), rng.uniform(1400, 2800), rng.uniform(4200, 8200), order=2)
        penv = np.exp(-pt / rng.uniform(0.0012, 0.0032)) * (1.0 - np.exp(-pt / 0.00025))
        add_stereo_event(buf_l, buf_r, int(pt0 * SR), pnoise * penv,
                         pan=rng.uniform(-0.55, 0.55), gain=rng.uniform(0.18, 0.42), haas_ms=0.22)

    # 3. Embedded crushed crispy sugar-wax shards snapping & crunching inside the soft cake!
    if crushed_amount > 0.08:
        n_f = int(rng.integers(20, 32) * crushed_amount)
        for _ in range(n_f):
            ft = np.clip(rng.normal(peak_t, dur * 0.22), 0.010, dur - 0.030)
            g = make_wax_glaze_snap_grain(rng, duration_ms=rng.uniform(7.0, 15.0),
                                          center_hz=rng.uniform(3400.0, 9400.0), weight=0.72)
            add_stereo_event(buf_l, buf_r, int(ft * SR), g, pan=rng.uniform(-0.70, 0.70),
                             gain=rng.uniform(0.32, 0.85) * crushed_amount, haas_ms=rng.uniform(0.12, 0.50))

    # Strict high-pass above 320 Hz guarantees ZERO bass/drum rumble!
    buf_l = hp_filter(buf_l, 320.0, order=2)
    buf_r = hp_filter(buf_r, 320.0, order=2)

    fi, fo = int(0.008 * SR), int(0.040 * SR)
    buf_l[:fi] *= np.linspace(0, 1, fi)
    buf_r[:fi] *= np.linspace(0, 1, fi)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_cake_rebound_clip(seed):
    """Natural slow-rising sponge air inhale + delicate crisp glaze flakes settling (zero bass sweep!)."""
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.24, 0.36)
    n_samp = int(SR * dur)
    t = np.arange(n_samp) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    env = np.sin(math.pi * np.clip(t / (dur * 0.88), 0, 1)) * np.exp(-t / 0.16)
    foam_l = bp_filter(rng.normal(0, 1, n_samp), 900.0, 4800.0, order=2) * env * 0.42
    foam_r = bp_filter(rng.normal(0, 1, n_samp), 900.0, 4800.0, order=2) * env * 0.42
    air_l = bp_filter(rng.normal(0, 1, n_samp), 2600.0, 7200.0, order=2) * env * 0.25
    air_r = bp_filter(rng.normal(0, 1, n_samp), 2600.0, 7200.0, order=2) * env * 0.25
    buf_l += foam_l + air_l
    buf_r += foam_r + air_r

    for _ in range(int(rng.integers(6, 12))):
        ft = rng.uniform(0.02, dur - 0.04)
        g = make_wax_glaze_snap_grain(rng, duration_ms=rng.uniform(5.0, 11.0), center_hz=rng.uniform(4400, 9600), weight=0.45)
        add_stereo_event(buf_l, buf_r, int(ft * SR), g, pan=rng.uniform(-0.55, 0.55), gain=rng.uniform(0.20, 0.45), haas_ms=0.25)

    buf_l = hp_filter(buf_l, 340.0, order=2)
    buf_r = hp_filter(buf_r, 340.0, order=2)

    fo = int(0.035 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


# =============================================================================
# PART B: WORK #02 — MACARON HOLLOW MERINGUE SHELL + RICH BUTTERCREAM ASMR
# (COMPLETELY DIFFERENT ACOUSTIC SIGNATURE!)
# =============================================================================

def make_hollow_meringue_grain(rng, duration_ms=19.0, hollow_base_hz=740.0, dry_crisp=1.0):
    """
    Physical acoustics of a thin, dry, HOLLOW baked almond-meringue macaron shell:
    - Hollow spherical/dome cavity resonance (strong woody-eggshell formants at ~680, ~1320, ~2150 Hz!)
    - Ultra-dry, airy, papery-crisp wafer shatter (4.8 - 16.5 kHz) — ZERO heavy wax thud!
    """
    n = max(96, int(SR * duration_ms / 1000.0))
    t = np.arange(n, dtype=np.float64) / SR
    noise = rng.normal(0.0, 1.0, n)

    # Hollow eggshell/meringue dome resonant ping! (Instantly recognizable vs wax cake!)
    hollow = np.zeros(n)
    ratios = [1.0, rng.uniform(1.68, 1.92), rng.uniform(2.65, 3.15)]
    amps = [0.78, 0.55, 0.32]
    decays = [rng.uniform(0.0042, 0.0078), rng.uniform(0.0025, 0.0052), rng.uniform(0.0014, 0.0030)]
    for rat, amp, dec in zip(ratios, amps, decays):
        f_m = hollow_base_hz * rat
        hollow += np.sin(2.0 * math.pi * f_m * t + rng.uniform(0, 6.28)) * np.exp(-t / dec) * amp

    # Ultra-dry wafer/meringue papery crackle (high-passed crisp air burst!)
    env_dry = np.exp(-t / rng.uniform(0.0005, 0.0016))
    env_crumb = np.exp(-t / rng.uniform(0.0028, 0.0062)) * (1.0 - np.exp(-t / 0.0002))
    wafer_hi = bp_filter(noise, 4600.0, 16200.0, order=2) * env_dry * (1.75 * dry_crisp)
    crumb_mid = bp_filter(noise, 1900.0, 5400.0, order=2) * env_crumb * (0.85 * dry_crisp)

    grain = hollow * 0.72 + wafer_hi + crumb_mid
    fade = min(28, n // 4)
    grain[-fade:] *= np.linspace(1.0, 0.0, fade)
    return grain


def generate_macaron_crispy_clip(seed, style="snap"):
    """
    Macaron outer shell cracking: hollow airy meringue dome fracture + dry wafer crumble shower!
    Sounds unmistakably like biting/crushing a crisp French macaron!
    """
    rng = np.random.default_rng(seed)
    if style == "snap":
        dur = rng.uniform(0.28, 0.40)
        n_grains = int(rng.integers(18, 28))
    elif style == "shatter":
        dur = rng.uniform(0.44, 0.62)
        n_grains = int(rng.integers(34, 52))
    else:  # hairline
        dur = rng.uniform(0.26, 0.38)
        n_grains = int(rng.integers(14, 24))

    n_samp = int(SR * dur)
    buf_l = np.zeros(n_samp)
    buf_r = np.zeros(n_samp)

    # Distinct hollow macaron dome resonance pitch per clip (620 - 920 Hz)
    dome_pitch = rng.uniform(620.0, 920.0)

    for i in range(n_grains):
        if style == "snap":
            if i < 3:
                # Primary hollow meringue dome crack ("喀嚓!")
                t_ms = rng.uniform(5.0, 22.0)
                gain = rng.uniform(1.0, 1.50)
                h_hz = dome_pitch * rng.uniform(0.92, 1.12)
                dry = 1.25
            else:
                # Rapid papery almond-meringue wafer flakes crumbling right after! ("酥沙咔滋!")
                prog = (i - 3) / max(1, n_grains - 3)
                t_ms = rng.uniform(18.0, (dur - 0.04) * 1000.0)
                gain = rng.uniform(0.24, 0.78) * (1.0 - 0.45 * prog)
                h_hz = dome_pitch * rng.uniform(1.05, 1.65)
                dry = rng.uniform(1.1, 1.6)
        elif style == "shatter":
            prog = (i / n_grains) ** 1.05
            t_ms = max(2.0, 6.0 + prog * (dur - 0.055) * 1000.0 + rng.uniform(-10.0, 10.0))
            gain = rng.uniform(0.42, 1.38) * (1.12 - 0.42 * prog)
            h_hz = dome_pitch * rng.uniform(0.85, 1.55)
            dry = rng.uniform(1.15, 1.75)
        else:  # hairline
            prog = i / n_grains
            t_ms = max(2.0, 4.0 + prog * (dur - 0.05) * 1000.0 + rng.uniform(-5.0, 5.0))
            gain = rng.uniform(0.30, 0.92) * (0.7 + 0.45 * prog)
            h_hz = dome_pitch * rng.uniform(1.15, 1.65)
            dry = 1.45

        g = make_hollow_meringue_grain(rng, duration_ms=rng.uniform(11.0, 24.0), hollow_base_hz=h_hz, dry_crisp=dry)
        pan = rng.uniform(-0.75, 0.75)
        add_stereo_event(buf_l, buf_r, int(t_ms * SR / 1000.0), g, pan=pan, gain=gain, haas_ms=rng.uniform(0.2, 0.7))

    # Extra crisp airy wafer shimmer (6-15 kHz) — gives macaron its ultra-dry crunchy signature!
    buf_l += hp_filter(buf_l, 4800.0, order=1) * 0.34
    buf_r += hp_filter(buf_r, 4800.0, order=1) * 0.34

    fo = int(0.03 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_macaron_buttercream_squish_clip(seed, crumble_amount=0.80):
    """
    Macaron inner filling ASMR:
    Thick, creamy, glossy buttercream/ganache squelch & velvety-wet suction bubbles ("噗哧—滑順奶油擠壓")
    paired with dry sandy-crisp meringue crumbles ("沙沙酥脆")!
    Completely distinct from the rubbery bouncy sponge QQ of Work #01!
    """
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.36, 0.54)
    n_samp = int(SR * dur)
    t = np.arange(n_samp, dtype=np.float64) / SR
    buf_l = np.zeros(n_samp)
    buf_r = np.zeros(n_samp)

    # Layer 1: Thick velvety buttercream wet squelch (resonant formant sweep — slow & creamy!)
    peak_t = dur * rng.uniform(0.32, 0.48)
    cream_env = np.exp(-((t - peak_t) / (dur * 0.28)) ** 2) * (1.0 - np.exp(-t / 0.022))

    # Slow creamy viscous shear sound (two overlapping warm wet mid-bands, 260-1400 Hz)
    raw_l = rng.normal(0, 1, n_samp)
    raw_r = rng.normal(0, 1, n_samp)
    visc_l = bp_filter(raw_l, 260.0, 920.0, order=3) * 0.85 + bp_filter(raw_l, 950.0, 2600.0, order=2) * 0.42
    visc_r = bp_filter(raw_r, 260.0, 920.0, order=3) * 0.85 + bp_filter(raw_r, 950.0, 2600.0, order=2) * 0.42
    # Modulate with slow gooey wave so it sounds like rich frosting squeezing out!
    goo_mod = 0.65 + 0.35 * np.sin(2.0 * math.pi * rng.uniform(5.5, 9.5) * t + rng.uniform(0, 6.28))
    buf_l += visc_l * cream_env * goo_mod * 0.88
    buf_r += visc_r * cream_env * goo_mod * 0.88

    # Layer 2: Glossy buttercream creamy wet micro-bubbles & lip-smack suction pops ("咕啾—啵啵!")
    n_bubbles = int(rng.integers(10, 18))
    for _ in range(n_bubbles):
        bt = np.clip(rng.normal(peak_t, dur * 0.24), 0.02, dur - 0.045)
        blen = int(SR * rng.uniform(0.012, 0.028))
        tt = np.arange(blen) / SR
        # Creamy suction bubble sweeps upward smoothly across mid-high wet frequencies (520 -> 1950 Hz)
        bf0 = rng.uniform(380.0, 880.0)
        bf1 = bf0 * rng.uniform(1.85, 3.1)
        bph = 2.0 * math.pi * np.cumsum(np.linspace(bf0, bf1, blen)) / SR
        bub = np.sin(bph) * np.sin(math.pi * tt / (blen / SR)) ** 1.4 * np.exp(-tt / 0.011)
        add_stereo_event(buf_l, buf_r, int(bt * SR), bub, pan=rng.uniform(-0.55, 0.55),
                         gain=rng.uniform(0.22, 0.46), haas_ms=0.28)

    # Layer 3: Ultra-dry sandy-crisp meringue crumbles grinding softly against buttercream ("酥碎沙沙!")
    if crumble_amount > 0.08:
        n_c = int(rng.integers(18, 32) * crumble_amount)
        for _ in range(n_c):
            ct = np.clip(rng.normal(peak_t, dur * 0.23), 0.012, dur - 0.03)
            g = make_hollow_meringue_grain(rng, duration_ms=rng.uniform(6.0, 13.0),
                                           hollow_base_hz=rng.uniform(850.0, 1550.0), dry_crisp=1.35)
            add_stereo_event(buf_l, buf_r, int(ct * SR), g, pan=rng.uniform(-0.72, 0.72),
                             gain=rng.uniform(0.16, 0.48) * crumble_amount, haas_ms=rng.uniform(0.15, 0.55))

    fi, fo = int(0.010 * SR), int(0.050 * SR)
    buf_l[:fi] *= np.linspace(0, 1, fi)
    buf_r[:fi] *= np.linspace(0, 1, fi)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_macaron_rebound_clip(seed):
    """Creamy buttercream suction release pop ("啵!") + delicate dry meringue flake rustle."""
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.26, 0.38)
    n_samp = int(SR * dur)
    t = np.arange(n_samp) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    # Cute juicy creamy suction lift-off pop ("啵!")
    plen = int(SR * rng.uniform(0.024, 0.038))
    pt = np.arange(plen) / SR
    pf0 = rng.uniform(280.0, 420.0)
    pf1 = rng.uniform(980.0, 1520.0)
    pph = 2.0 * math.pi * np.cumsum(pf0 + (pf1 - pf0) * (pt / (plen / SR)) ** 1.6) / SR
    pop = np.sin(pph) * np.sin(math.pi * pt / (plen / SR)) * 0.78
    add_stereo_event(buf_l, buf_r, int(0.035 * SR), pop, pan=rng.uniform(-0.25, 0.25), gain=0.85, haas_ms=0.2)

    # Gentle airy meringue dry crumble settle
    for _ in range(int(rng.integers(6, 11))):
        ft = rng.uniform(0.02, dur - 0.04)
        g = make_hollow_meringue_grain(rng, duration_ms=rng.uniform(5.0, 10.0),
                                       hollow_base_hz=rng.uniform(900, 1600), dry_crisp=1.2)
        add_stereo_event(buf_l, buf_r, int(ft * SR), g, pan=rng.uniform(-0.6, 0.6), gain=rng.uniform(0.14, 0.30), haas_ms=0.25)

    fo = int(0.035 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_shard_drop_clip(seed, kind="cake"):
    rng = np.random.default_rng(seed)
    dur = 0.24
    n_samp = int(SR * dur)
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)
    pan = rng.uniform(-0.7, 0.7)
    for t_ms, g_amp in [(8.0, 0.80), (rng.uniform(56, 92), 0.38), (rng.uniform(112, 150), 0.16)]:
        if kind == "macaron":
            g = make_hollow_meringue_grain(rng, duration_ms=rng.uniform(6.0, 10.0),
                                           hollow_base_hz=rng.uniform(1150, 1850), dry_crisp=1.4)
        elif kind == "tanghulu":
            g = make_glass_candy_grain(rng, duration_ms=rng.uniform(14.0, 24.0),
                                       crystal_hz=rng.uniform(3600, 6800), sparkle=1.55)
        elif kind == "donut":
            g = make_thick_chocolate_grain(rng, duration_ms=rng.uniform(11.0, 18.0),
                                           woody_hz=rng.uniform(460, 820), thickness=0.95)
        elif kind == "honeycomb":
            g = make_beeswax_cell_pop_grain(rng, duration_ms=rng.uniform(9.0, 15.0),
                                            cell_hz=rng.uniform(1100, 2100), crunch=0.9)
        elif kind == "popsicle":
            g = make_frozen_shell_crack_grain(rng, duration_ms=rng.uniform(12.0, 20.0),
                                              frost_hz=rng.uniform(1900, 3400), crisp=1.15)
        else:
            g = make_wax_glaze_snap_grain(rng, duration_ms=rng.uniform(7.0, 12.0),
                                          center_hz=rng.uniform(3800, 6800), weight=0.7)
        add_stereo_event(buf_l, buf_r, int(t_ms * SR / 1000.0), g, pan=pan, gain=g_amp, haas_ms=0.32)
    return buf_l, buf_r


# =============================================================================
# PART C: WORK #03 — TANGHULU HARD GLASS-CANDY SHELL + JUICY FRUIT ASMR
# (COMPLETELY DISTINCT CRYSTALLINE GLASS-SUGAR & WATERY JUICY SIGNATURE!)
# =============================================================================

def make_glass_candy_grain(rng, duration_ms=22.0, crystal_hz=3200.0, sparkle=1.2):
    """
    Hard caramelized crystal sugar glass (冰糖玻璃殼):
    - Razor-sharp 0.08ms brittle glass stress-fracture shock
    - High-Q crystalline rock-candy ringing modes (2.6 - 11.5 kHz, sparkling 5-15ms decay!)
    - Crisp hard-candy snap body (1.0 - 3.2 kHz)
    """
    n = max(110, int(SR * duration_ms / 1000.0))
    t = np.arange(n, dtype=np.float64) / SR
    noise = rng.normal(0.0, 1.0, n)

    # Razor shock front
    sgn = 1.0 if rng.random() > 0.5 else -1.0
    shock = sgn * (1.0 - np.exp(-t / 0.00007)) * np.exp(-t / rng.uniform(0.00022, 0.00055)) * 1.55

    # Sparkling crystalline glass-candy modes (unmistakable hard sugar glass ping!)
    crystal = np.zeros(n)
    for mult, amp, dec_lo, dec_hi in [
        (1.0, 0.62, 0.0055, 0.0125),
        (rng.uniform(1.48, 1.72), 0.54, 0.0040, 0.0095),
        (rng.uniform(2.25, 2.75), 0.42, 0.0028, 0.0068),
        (rng.uniform(3.15, 3.85), 0.28, 0.0018, 0.0045),
    ]:
        fm = min(16800.0, crystal_hz * mult)
        crystal += np.sin(2.0 * math.pi * fm * t + rng.uniform(0, 6.28)) * np.exp(-t / rng.uniform(dec_lo, dec_hi)) * amp

    # Sharp glass-shatter noise transient
    glass_hi = bp_filter(noise, 3400.0, 16800.0, order=2) * np.exp(-t / rng.uniform(0.00045, 0.0014)) * (1.55 * sparkle)
    hard_snap = bp_filter(noise, 950.0, 3200.0, order=2) * np.exp(-t / rng.uniform(0.0014, 0.0036)) * 0.95

    grain = shock * 0.65 + crystal * (0.72 * sparkle) + glass_hi + hard_snap
    fade = min(32, n // 4)
    grain[-fade:] *= np.linspace(1.0, 0.0, fade)
    return grain


def generate_tanghulu_glass_clip(seed, style="snap"):
    """Hard crystallized sugar-glass cracking & sparkling shatter ("咔嘣—玻璃糖爆裂!")."""
    rng = np.random.default_rng(seed)
    if style == "snap":
        dur = rng.uniform(0.28, 0.40)
        n_grains = int(rng.integers(14, 24))
    elif style == "shatter":
        dur = rng.uniform(0.42, 0.60)
        n_grains = int(rng.integers(28, 44))
    else:  # hairline
        dur = rng.uniform(0.26, 0.38)
        n_grains = int(rng.integers(12, 20))

    n_samp = int(SR * dur)
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)
    base_crystal = rng.uniform(2500.0, 4100.0)

    for i in range(n_grains):
        if style == "snap":
            if i < 3:
                t_ms = rng.uniform(4.0, 20.0)
                gain = rng.uniform(1.10, 1.58)
                c_hz = base_crystal * rng.uniform(0.88, 1.15)
                sp = 1.35
            else:
                prog = (i - 3) / max(1, n_grains - 3)
                t_ms = rng.uniform(16.0, (dur - 0.045) * 1000.0)
                gain = rng.uniform(0.26, 0.84) * (1.0 - 0.42 * prog)
                c_hz = base_crystal * rng.uniform(1.05, 1.85)
                sp = rng.uniform(1.1, 1.55)
        elif style == "shatter":
            prog = (i / n_grains) ** 1.08
            t_ms = max(2.0, 6.0 + prog * (dur - 0.06) * 1000.0 + rng.uniform(-10.0, 10.0))
            gain = rng.uniform(0.45, 1.48) * (1.12 - 0.40 * prog)
            c_hz = base_crystal * rng.uniform(0.85, 1.90)
            sp = rng.uniform(1.15, 1.65)
        else:  # hairline
            prog = i / n_grains
            t_ms = max(2.0, 4.0 + prog * (dur - 0.05) * 1000.0 + rng.uniform(-5.0, 5.0))
            gain = rng.uniform(0.32, 0.96) * (0.7 + 0.45 * prog)
            c_hz = base_crystal * rng.uniform(1.25, 1.95)
            sp = 1.45

        g = make_glass_candy_grain(rng, duration_ms=rng.uniform(14.0, 28.0), crystal_hz=c_hz, sparkle=sp)
        add_stereo_event(buf_l, buf_r, int(t_ms * SR / 1000.0), g,
                         pan=rng.uniform(-0.78, 0.78), gain=gain, haas_ms=rng.uniform(0.18, 0.65))

    # Sparkling glassy air sheen
    buf_l += hp_filter(buf_l, 4200.0, order=1) * 0.36
    buf_r += hp_filter(buf_r, 4200.0, order=1) * 0.36

    fo = int(0.032 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


# =============================================================================
# PART D: WORK #04 — DONUT THICK TEMPERED CHOCOLATE SHELL + AIRY BRIOCHE BREAD
# (COMPLETELY DISTINCT CHUNKY LOW-MID CHOCO SNAP + DRY FLUFFY BREAD AIR FOAM!)
# =============================================================================

def make_thick_chocolate_grain(rng, duration_ms=18.0, woody_hz=520.0, thickness=1.2):
    """
    Thick tempered chocolate bar / Magnum-style donut glaze snap:
    - Deep, chunky, solid woody-choco fracture thump (280 - 1350 Hz — heavy & crisp, ZERO metallic glass ring!)
    - Clean snappy mid-high break (1.6 - 5.6 kHz)
    - Tight fast damping (2 - 4.5 ms -> unmistakable solid chocolate SNAP!)
    """
    n = max(90, int(SR * duration_ms / 1000.0))
    t = np.arange(n, dtype=np.float64) / SR
    noise = rng.normal(0.0, 1.0, n)

    sgn = 1.0 if rng.random() > 0.5 else -1.0
    # Heavy chunky chocolate fracture transient
    choco_click = sgn * (1.0 - np.exp(-t / 0.00018)) * np.exp(-t / rng.uniform(0.0006, 0.0014)) * 1.4

    # Thick solid chocolate woody-snap resonance (low-mid weight!)
    body = np.zeros(n)
    for mult, amp, dec in [
        (1.0, 0.85, rng.uniform(0.0028, 0.0052)),
        (rng.uniform(1.85, 2.35), 0.55, rng.uniform(0.0016, 0.0032)),
        (rng.uniform(3.10, 3.85), 0.30, rng.uniform(0.0009, 0.0020)),
    ]:
        body += np.sin(2.0 * math.pi * (woody_hz * mult) * t + rng.uniform(0, 6.28)) * np.exp(-t / dec) * amp

    # Clean mid-band chocolate crack (capped ~6.5 kHz so it sounds rich & chocolatey, not glassy!)
    snap_mid = bp_filter(noise, 1300.0, 6200.0, order=2) * np.exp(-t / rng.uniform(0.0008, 0.0022)) * (1.35 * thickness)
    thud_lo = bp_filter(noise, 240.0, 1250.0, order=2) * np.exp(-t / rng.uniform(0.0020, 0.0045)) * (1.15 * thickness)

    grain = choco_click * 0.65 + body * (0.78 * thickness) + snap_mid + thud_lo
    fade = min(28, n // 4)
    grain[-fade:] *= np.linspace(1.0, 0.0, fade)
    return grain


def generate_donut_choco_clip(seed, style="snap"):
    """Chunky tempered chocolate shell snap + occasional crisp candy sprinkle rattle!"""
    rng = np.random.default_rng(seed)
    if style == "snap":
        dur = rng.uniform(0.26, 0.38)
        n_grains = int(rng.integers(10, 18))
    elif style == "shatter":
        dur = rng.uniform(0.40, 0.58)
        n_grains = int(rng.integers(22, 34))
    else:  # hairline
        dur = rng.uniform(0.24, 0.36)
        n_grains = int(rng.integers(9, 16))

    n_samp = int(SR * dur)
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)
    t_all = np.arange(n_samp) / SR

    # Soft puffy brioche bread cushion air puff right beneath the thick chocolate break!
    bread_air = bp_filter(rng.normal(0, 1, n_samp), 260.0, 1650.0, order=2)
    puff_env = np.exp(-((t_all - 0.04) / 0.055) ** 2) * 0.24
    buf_l += bread_air * puff_env
    buf_r += np.roll(bread_air, 22) * puff_env

    choco_base = rng.uniform(360.0, 620.0)
    for i in range(n_grains):
        if style == "snap":
            if i < 2:
                # Bold chunky chocolate SNAP ("咔扣!")
                t_ms = rng.uniform(5.0, 20.0)
                gain = rng.uniform(1.15, 1.65)
                w_hz = choco_base * rng.uniform(0.85, 1.12)
                th = 1.45
            else:
                prog = (i - 2) / max(1, n_grains - 2)
                t_ms = rng.uniform(18.0, (dur - 0.045) * 1000.0)
                gain = rng.uniform(0.28, 0.88) * (1.0 - 0.38 * prog)
                w_hz = choco_base * rng.uniform(0.95, 1.65)
                th = rng.uniform(0.85, 1.25)
        elif style == "shatter":
            prog = (i / n_grains) ** 1.10
            t_ms = max(2.0, 7.0 + prog * (dur - 0.06) * 1000.0 + rng.uniform(-12.0, 12.0))
            gain = rng.uniform(0.48, 1.52) * (1.14 - 0.38 * prog)
            w_hz = choco_base * rng.uniform(0.80, 1.75)
            th = rng.uniform(0.95, 1.50)
        else:  # hairline
            prog = i / n_grains
            t_ms = max(2.0, 5.0 + prog * (dur - 0.05) * 1000.0 + rng.uniform(-6.0, 6.0))
            gain = rng.uniform(0.32, 0.96) * (0.72 + 0.42 * prog)
            w_hz = choco_base * rng.uniform(1.15, 1.85)
            th = 0.85

        g = make_thick_chocolate_grain(rng, duration_ms=rng.uniform(12.0, 22.0), woody_hz=w_hz, thickness=th)
        add_stereo_event(buf_l, buf_r, int(t_ms * SR / 1000.0), g,
                         pan=rng.uniform(-0.72, 0.72), gain=gain, haas_ms=rng.uniform(0.18, 0.62))

    # Occasional tiny hard candy sprinkle ticks rattling off!
    if rng.random() < 0.75:
        for _ in range(int(rng.integers(2, 6))):
            st = rng.uniform(0.03, dur - 0.04)
            slen = int(SR * 0.008)
            tt = np.arange(slen) / SR
            sp = np.sin(2.0 * math.pi * rng.uniform(5200, 8400) * tt) * np.exp(-tt / 0.0014) * 0.45
            add_stereo_event(buf_l, buf_r, int(st * SR), sp, pan=rng.uniform(-0.75, 0.75), gain=rng.uniform(0.25, 0.55), haas_ms=0.3)

    fo = int(0.03 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_donut_bread_squish_clip(seed, choco_amount=0.80):
    """
    Fluffy airy brioche bread squishy compression ("呼嘶—蓬鬆氣孔空氣壓縮") + chunky chocolate chips!
    ZERO wet squelch, ZERO juicy pops, ZERO rubbery boing — pure soft warm airy bakery foam!
    """
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.36, 0.56)
    n_samp = int(SR * dur)
    t = np.arange(n_samp, dtype=np.float64) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    peak_t = dur * rng.uniform(0.28, 0.48)
    # Soft pillowy bakery dough air-release envelope
    air_env = np.exp(-((t - peak_t) / (dur * 0.30)) ** 2) * (1.0 - np.exp(-t / 0.025))

    # Warm breathy open-cell bread foam air whoosh (220 - 2600 Hz silky dry air!)
    n_l, n_r = rng.normal(0, 1, n_samp), rng.normal(0, 1, n_samp)
    foam_l = bp_filter(n_l, 220.0, 1350.0, order=2) * 0.78 + bp_filter(n_l, 1400.0, 3400.0, order=2) * 0.34
    foam_r = bp_filter(n_r, 220.0, 1350.0, order=2) * 0.78 + bp_filter(n_r, 1400.0, 3400.0, order=2) * 0.34
    # Subtle soft yeast-crumb cellular micro-rustle
    crumb_rustle_l = bp_filter(rng.normal(0, 1, n_samp), 2600.0, 6200.0, order=2) * (0.5 + 0.5 * np.sin(2.0 * math.pi * rng.uniform(18, 28) * t)) * 0.16
    crumb_rustle_r = bp_filter(rng.normal(0, 1, n_samp), 2600.0, 6200.0, order=2) * (0.5 + 0.5 * np.sin(2.0 * math.pi * rng.uniform(18, 28) * t + 1.1)) * 0.16

    buf_l += (foam_l + crumb_rustle_l) * air_env * 0.95
    buf_r += (foam_r + crumb_rustle_r) * air_env * 0.95

    # Chunky broken chocolate flakes snapping softly against the pillowy dough!
    if choco_amount > 0.08:
        n_c = int(rng.integers(10, 20) * choco_amount)
        for _ in range(n_c):
            ct = np.clip(rng.normal(peak_t, dur * 0.24), 0.015, dur - 0.035)
            g = make_thick_chocolate_grain(rng, duration_ms=rng.uniform(9.0, 17.0),
                                           woody_hz=rng.uniform(420.0, 780.0), thickness=0.85)
            add_stereo_event(buf_l, buf_r, int(ct * SR), g, pan=rng.uniform(-0.68, 0.68),
                             gain=rng.uniform(0.18, 0.54) * choco_amount, haas_ms=rng.uniform(0.14, 0.52))

    fi, fo = int(0.012 * SR), int(0.055 * SR)
    buf_l[:fi] *= np.linspace(0, 1, fi)
    buf_r[:fi] *= np.linspace(0, 1, fi)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_donut_rebound_clip(seed):
    """Slow-rising puffy brioche memory-foam air inhale ("呼嘶—蓬鬆麵包慢回彈")!"""
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.32, 0.48)
    n_samp = int(SR * dur)
    t = np.arange(n_samp) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    env = np.sin(math.pi * np.clip(t / (dur * 0.90), 0, 1)) ** 1.3
    air_l = bp_filter(rng.normal(0, 1, n_samp), 450.0, 3200.0, order=2) * env * 0.55
    air_r = bp_filter(rng.normal(0, 1, n_samp), 450.0, 3200.0, order=2) * env * 0.55
    buf_l += air_l
    buf_r += air_r

    # 2-4 tiny dry chocolate flake settles
    for _ in range(int(rng.integers(2, 5))):
        ft = rng.uniform(0.04, dur - 0.05)
        g = make_thick_chocolate_grain(rng, duration_ms=rng.uniform(7.0, 12.0),
                                       woody_hz=rng.uniform(520, 880), thickness=0.55)
        add_stereo_event(buf_l, buf_r, int(ft * SR), g, pan=rng.uniform(-0.55, 0.55), gain=rng.uniform(0.14, 0.30), haas_ms=0.25)

    fo = int(0.045 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


# =============================================================================
# PART E: WORK #05 — HONEYCOMB HEXAGONAL BEESWAX CELL POP + OOZING LIQUID HONEY
# (COMPLETELY DISTINCT MULTI-CHAMBER WAX CRUNCH + ULTRA-VISCOUS HONEY SQUELCH!)
# =============================================================================

def make_beeswax_cell_pop_grain(rng, duration_ms=13.0, cell_hz=1450.0, crunch=1.1):
    """
    One tiny sealed hexagonal beeswax chamber popping & collapsing under fingertip:
    - Crisp micro-bubble pop (quick upward pitch snap 900 -> 2400 Hz like tiny crisp wax cell!)
    - Chewy-crisp waxy wall tear (1.4 - 6.8 kHz tight burst — distinctly waxy, NOT glassy or hollow!)
    """
    n = max(72, int(SR * duration_ms / 1000.0))
    t = np.arange(n, dtype=np.float64) / SR
    noise = rng.normal(0.0, 1.0, n)

    # Tiny hexagonal wax chamber pop (mini crisp bubble collapse!)
    f_sweep = cell_hz * (0.78 + 0.65 * (t / (n / SR)) ** 0.7)
    ph = 2.0 * math.pi * np.cumsum(f_sweep) / SR
    cell_pop = np.sin(ph) * np.exp(-t / rng.uniform(0.0014, 0.0032)) * 0.78

    # Crystallized honey-wax crisp wall crunch (1.6 - 7.8 kHz)
    wax_tear = bp_filter(noise, 1600.0, 7800.0, order=2) * np.exp(-t / rng.uniform(0.0007, 0.0022)) * (1.42 * crunch)
    # Subtle chewy beeswax mid body (500 - 1600 Hz)
    chew_mid = bp_filter(noise, 500.0, 1600.0, order=2) * np.exp(-t / rng.uniform(0.0022, 0.0048)) * 0.72

    grain = cell_pop + wax_tear + chew_mid
    fade = min(24, n // 4)
    grain[-fade:] *= np.linspace(1.0, 0.0, fade)
    return grain


def generate_honeycomb_wax_clip(seed, style="snap"):
    """Rapid-fire hexagonal beeswax chambers collapsing + honey crystal crackle ("啵咔咔咔!")."""
    rng = np.random.default_rng(seed)
    if style == "snap":
        dur = rng.uniform(0.28, 0.42)
        n_cells = int(rng.integers(14, 24))
    elif style == "shatter":
        dur = rng.uniform(0.44, 0.64)
        n_cells = int(rng.integers(28, 46))
    else:  # hairline
        dur = rng.uniform(0.26, 0.40)
        n_cells = int(rng.integers(12, 20))

    n_samp = int(SR * dur)
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)
    t_all = np.arange(n_samp) / SR

    # Subtle oozing thick honey wet bed emerging right as the wax caps collapse!
    ooze = bp_filter(rng.normal(0, 1, n_samp), 320.0, 1400.0, order=2) * (0.55 + 0.45 * np.sin(2.0 * math.pi * 6.5 * t_all))
    ooze_env = np.exp(-((t_all - dur * 0.48) / (dur * 0.30)) ** 2) * (0.28 if style != "hairline" else 0.14)
    buf_l += ooze * ooze_env
    buf_r += np.roll(ooze, 30) * ooze_env

    base_cell_hz = rng.uniform(1100.0, 1850.0)
    for i in range(n_cells):
        prog = (i / n_cells) ** (1.05 if style == "shatter" else 1.15)
        t_ms = max(2.0, 6.0 + prog * (dur - 0.055) * 1000.0 + rng.uniform(-11.0, 11.0))
        gain = rng.uniform(0.42, 1.38) * (1.08 - 0.35 * prog) if style != "hairline" else rng.uniform(0.30, 0.88)
        c_hz = base_cell_hz * rng.uniform(0.75, 1.55)
        g = make_beeswax_cell_pop_grain(rng, duration_ms=rng.uniform(9.0, 18.0), cell_hz=c_hz, crunch=rng.uniform(0.9, 1.45))
        add_stereo_event(buf_l, buf_r, int(t_ms * SR / 1000.0), g,
                         pan=rng.uniform(-0.78, 0.78), gain=gain, haas_ms=rng.uniform(0.18, 0.65))

    fo = int(0.032 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_honeycomb_ooze_squish_clip(seed, wax_amount=0.80):
    """
    Ultra-viscous raw liquid honey oozing & bubbling ("咕嚕噗滋—濃稠蜂蜜爆漿")
    + continuous chewy beeswax chamber crunching ("咀嚼蜂蠟咔滋咔滋")!
    """
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.40, 0.58)
    n_samp = int(SR * dur)
    t = np.arange(n_samp, dtype=np.float64) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    peak_t = dur * rng.uniform(0.32, 0.52)
    env = np.exp(-((t - peak_t) / (dur * 0.29)) ** 2) * (1.0 - np.exp(-t / 0.025))

    # Layer 1: Ultra-thick syrupy liquid honey slow viscous squelch (180 - 1150 Hz sticky low-mid!)
    raw_l, raw_r = rng.normal(0, 1, n_samp), rng.normal(0, 1, n_samp)
    syrup_l = bp_filter(raw_l, 180.0, 720.0, order=3) * 0.88 + bp_filter(raw_l, 740.0, 2100.0, order=2) * 0.48
    syrup_r = bp_filter(raw_r, 180.0, 720.0, order=3) * 0.88 + bp_filter(raw_r, 740.0, 2100.0, order=2) * 0.48
    # Slow oozing thick syrupy undulation (3.5 - 6.5 Hz!)
    ooze_mod = 0.52 + 0.48 * np.sin(2.0 * math.pi * rng.uniform(3.8, 6.8) * t + rng.uniform(0, 6.28))
    buf_l += syrup_l * env * ooze_mod * 0.96
    buf_r += syrup_r * env * ooze_mod * 0.96

    # Layer 2: Sticky thick honey-thread snap-bubbles & viscous glugs ("咕嚕—啵滋!")
    for _ in range(int(rng.integers(12, 22))):
        bt = np.clip(rng.normal(peak_t, dur * 0.26), 0.02, dur - 0.048)
        blen = int(SR * rng.uniform(0.014, 0.036))
        tt = np.arange(blen) / SR
        # Deep syrupy glug-pop (lower, thicker, stickier than watery fruit!)
        bf0 = rng.uniform(220.0, 560.0)
        bf1 = bf0 * rng.uniform(2.1, 3.6)
        bph = 2.0 * math.pi * np.cumsum(bf0 + (bf1 - bf0) * (tt / (blen / SR)) ** 1.7) / SR
        glug = np.sin(bph) * np.sin(math.pi * tt / (blen / SR)) ** 1.3 * np.exp(-tt / 0.015)
        add_stereo_event(buf_l, buf_r, int(bt * SR), glug, pan=rng.uniform(-0.62, 0.62),
                         gain=rng.uniform(0.24, 0.50), haas_ms=0.30)

    # Layer 3: Chewy crisp beeswax cell walls crunching inside the oozing honey!
    if wax_amount > 0.08:
        n_w = int(rng.integers(14, 26) * wax_amount)
        for _ in range(n_w):
            wt = np.clip(rng.normal(peak_t, dur * 0.24), 0.015, dur - 0.035)
            g = make_beeswax_cell_pop_grain(rng, duration_ms=rng.uniform(8.0, 15.0),
                                            cell_hz=rng.uniform(1050, 2200), crunch=1.05)
            add_stereo_event(buf_l, buf_r, int(wt * SR), g, pan=rng.uniform(-0.74, 0.74),
                             gain=rng.uniform(0.18, 0.52) * wax_amount, haas_ms=rng.uniform(0.15, 0.55))

    fi, fo = int(0.012 * SR), int(0.055 * SR)
    buf_l[:fi] *= np.linspace(0, 1, fi)
    buf_r[:fi] *= np.linspace(0, 1, fi)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_honeycomb_rebound_clip(seed):
    """Ultra-sticky honey-strand pull-off & syrupy slurp-pop ("滋啵—濃蜜拉絲回彈")!"""
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.30, 0.44)
    n_samp = int(SR * dur)
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    # Sticky honey thread peeling off fingertip (multiple juicy ascending slurp-pops!)
    for k in range(4):
        t0 = 0.018 + k * rng.uniform(0.035, 0.062)
        plen = int(SR * rng.uniform(0.016, 0.032))
        pt = np.arange(plen) / SR
        pf0 = rng.uniform(260.0, 520.0)
        pf1 = pf0 * rng.uniform(2.3, 3.8)
        pph = 2.0 * math.pi * np.cumsum(pf0 + (pf1 - pf0) * (pt / (plen / SR)) ** 1.8) / SR
        pop = np.sin(pph) * np.sin(math.pi * pt / (plen / SR)) * 0.72
        add_stereo_event(buf_l, buf_r, int(t0 * SR), pop, pan=rng.uniform(-0.45, 0.45),
                         gain=0.72 - k * 0.12, haas_ms=0.25)

    for _ in range(int(rng.integers(4, 8))):
        ft = rng.uniform(0.03, dur - 0.04)
        g = make_beeswax_cell_pop_grain(rng, duration_ms=rng.uniform(7.0, 13.0), cell_hz=rng.uniform(1200, 2100), crunch=0.8)
        add_stereo_event(buf_l, buf_r, int(ft * SR), g, pan=rng.uniform(-0.6, 0.6), gain=rng.uniform(0.14, 0.30), haas_ms=0.25)

    fo = int(0.038 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


# =============================================================================
# PART F: WORK #06 — POPSICLE FROZEN ICE-CHOCO SHELL + VELVETY FROSTY GELATO
# (COMPLETELY DISTINCT CHILLED FROST-SNAP + FINE SORBET ICE-CRYSTAL "沙沙" CRUNCH!)
# =============================================================================

def make_frozen_shell_crack_grain(rng, duration_ms=17.0, frost_hz=2300.0, crisp=1.2):
    """
    Ice-cold freezer-chilled Magnum chocolate/ice shell snapping off frozen gelato:
    - Razor-cold crisp frost snap (1.6 - 10.5 kHz cold brittle burst — crisper & colder than donut!)
    - Subtle frozen almond/ice crystal bite grit (6.5 - 15.5 kHz chilly sparkle!)
    - Tight cold shell-body thump (650 - 1900 Hz, higher/tighter than room-temp donut chocolate!)
    """
    n = max(84, int(SR * duration_ms / 1000.0))
    t = np.arange(n, dtype=np.float64) / SR
    noise = rng.normal(0.0, 1.0, n)

    sgn = 1.0 if rng.random() > 0.5 else -1.0
    frost_shock = sgn * (1.0 - np.exp(-t / 0.00010)) * np.exp(-t / rng.uniform(0.00035, 0.00085)) * 1.48

    # Chilled brittle frost-shell plate modes (tight cold damping 1.5 - 4 ms!)
    cold_modes = np.zeros(n)
    for mult, amp, dec in [
        (1.0, 0.65, rng.uniform(0.0018, 0.0038)),
        (rng.uniform(1.65, 2.05), 0.48, rng.uniform(0.0012, 0.0026)),
        (rng.uniform(2.85, 3.45), 0.30, rng.uniform(0.0008, 0.0018)),
    ]:
        cold_modes += np.sin(2.0 * math.pi * (frost_hz * mult) * t + rng.uniform(0, 6.28)) * np.exp(-t / dec) * amp

    # Chilly ice-frost sparkle + crisp cold snap
    ice_sparkle = bp_filter(noise, 5800.0, 15800.0, order=2) * np.exp(-t / rng.uniform(0.0006, 0.0018)) * (1.45 * crisp)
    cold_snap = bp_filter(noise, 720.0, 3100.0, order=2) * np.exp(-t / rng.uniform(0.0014, 0.0034)) * (1.05 * crisp)

    grain = frost_shock * 0.65 + cold_modes * 0.65 + ice_sparkle + cold_snap
    fade = min(26, n // 4)
    grain[-fade:] *= np.linspace(1.0, 0.0, fade)
    return grain


def generate_popsicle_frost_clip(seed, style="snap"):
    """Chilled frozen crispy ice-cream shell snapping + frosty snow-crystal crunch ("咔嚓冰脆!")."""
    rng = np.random.default_rng(seed)
    if style == "snap":
        dur = rng.uniform(0.28, 0.40)
        n_grains = int(rng.integers(13, 22))
    elif style == "shatter":
        dur = rng.uniform(0.42, 0.60)
        n_grains = int(rng.integers(26, 40))
    else:  # hairline
        dur = rng.uniform(0.26, 0.38)
        n_grains = int(rng.integers(12, 20))

    n_samp = int(SR * dur)
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)
    t_all = np.arange(n_samp) / SR

    # Subtle frosty ice-cream scoop scrape right underneath the chilled snap ("沙—")
    frost_bed = bp_filter(rng.normal(0, 1, n_samp), 2600.0, 9200.0, order=2) * np.exp(-((t_all - dur * 0.42) / (dur * 0.28)) ** 2) * 0.18
    buf_l += frost_bed
    buf_r += np.roll(frost_bed, 24)

    base_frost = rng.uniform(1650.0, 2850.0)
    for i in range(n_grains):
        if style == "snap":
            if i < 3:
                t_ms = rng.uniform(4.0, 20.0)
                gain = rng.uniform(1.08, 1.56)
                f_hz = base_frost * rng.uniform(0.88, 1.15)
                cr = 1.38
            else:
                prog = (i - 3) / max(1, n_grains - 3)
                t_ms = rng.uniform(18.0, (dur - 0.045) * 1000.0)
                gain = rng.uniform(0.26, 0.84) * (1.0 - 0.40 * prog)
                f_hz = base_frost * rng.uniform(1.0, 1.75)
                cr = rng.uniform(0.95, 1.4)
        elif style == "shatter":
            prog = (i / n_grains) ** 1.08
            t_ms = max(2.0, 6.0 + prog * (dur - 0.06) * 1000.0 + rng.uniform(-11.0, 11.0))
            gain = rng.uniform(0.45, 1.48) * (1.12 - 0.40 * prog)
            f_hz = base_frost * rng.uniform(0.85, 1.80)
            cr = rng.uniform(1.05, 1.55)
        else:
            prog = i / n_grains
            t_ms = max(2.0, 4.0 + prog * (dur - 0.05) * 1000.0 + rng.uniform(-5.0, 5.0))
            gain = rng.uniform(0.30, 0.92) * (0.72 + 0.42 * prog)
            f_hz = base_frost * rng.uniform(1.20, 1.90)
            cr = 1.35

        g = make_frozen_shell_crack_grain(rng, duration_ms=rng.uniform(11.0, 21.0), frost_hz=f_hz, crisp=cr)
        add_stereo_event(buf_l, buf_r, int(t_ms * SR / 1000.0), g,
                         pan=rng.uniform(-0.76, 0.76), gain=gain, haas_ms=rng.uniform(0.18, 0.65))

    fo = int(0.032 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_popsicle_gelato_squish_clip(seed, shell_amount=0.80):
    """
    Velvety chilled gelato / icy sorbet compression ("沙沙綿密—冰淇淋微冰沙壓縮")
    + chilled crispy shell & roasted almond micro-crunches!
    Completely distinct from sponge bounce, buttercream wet squelch, juicy fruit, bread air, and honey glugs!
    """
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.36, 0.54)
    n_samp = int(SR * dur)
    t = np.arange(n_samp, dtype=np.float64) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    peak_t = dur * rng.uniform(0.30, 0.48)
    env = np.exp(-((t - peak_t) / (dur * 0.28)) ** 2) * (1.0 - np.exp(-t / 0.020))

    # Layer 1: Dense velvety gelato smooth scoop glide (240 - 1100 Hz cool dense body)
    n_l, n_r = rng.normal(0, 1, n_samp), rng.normal(0, 1, n_samp)
    velvet_l = bp_filter(n_l, 240.0, 1050.0, order=2) * 0.72
    velvet_r = bp_filter(n_r, 240.0, 1050.0, order=2) * 0.72

    # Layer 2: Signature fine frozen sorbet / ice-cream micro-crystal "沙沙沙" bite texture!
    # Rapid granular icy crystal micro-shears across 3.0 - 12.5 kHz!
    frost_l = bp_filter(rng.normal(0, 1, n_samp), 3000.0, 12200.0, order=2)
    frost_r = bp_filter(rng.normal(0, 1, n_samp), 3000.0, 12200.0, order=2)
    # Fine crunchy snow-crystal micro-modulation (28 - 45 Hz crisp micro-granules!)
    gran_mod = 0.45 + 0.55 * np.abs(np.sin(2.0 * math.pi * rng.uniform(26.0, 42.0) * t + rng.uniform(0, 6.28)))
    buf_l += (velvet_l + frost_l * gran_mod * 0.58) * env * 0.95
    buf_r += (velvet_r + frost_r * gran_mod * 0.58) * env * 0.95

    # Layer 3: Chilled broken chocolate-almond shell shards crunching in the cold gelato!
    if shell_amount > 0.08:
        n_s = int(rng.integers(12, 24) * shell_amount)
        for _ in range(n_s):
            st = np.clip(rng.normal(peak_t, dur * 0.23), 0.015, dur - 0.032)
            g = make_frozen_shell_crack_grain(rng, duration_ms=rng.uniform(8.0, 16.0),
                                              frost_hz=rng.uniform(1900, 3800), crisp=1.05)
            add_stereo_event(buf_l, buf_r, int(st * SR), g, pan=rng.uniform(-0.72, 0.72),
                             gain=rng.uniform(0.18, 0.54) * shell_amount, haas_ms=rng.uniform(0.14, 0.52))

    fi, fo = int(0.010 * SR), int(0.050 * SR)
    buf_l[:fi] *= np.linspace(0, 1, fi)
    buf_r[:fi] *= np.linspace(0, 1, fi)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_popsicle_rebound_clip(seed):
    """Cool frosted-sorbet soft release sigh ("呼沙—冰脆微響")!"""
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.28, 0.40)
    n_samp = int(SR * dur)
    t = np.arange(n_samp) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    env = np.sin(math.pi * np.clip(t / (dur * 0.88), 0, 1)) ** 1.3
    frost_l = bp_filter(rng.normal(0, 1, n_samp), 2400.0, 9500.0, order=2) * env * 0.42
    frost_r = bp_filter(rng.normal(0, 1, n_samp), 2400.0, 9500.0, order=2) * env * 0.42
    buf_l += frost_l
    buf_r += frost_r

    for _ in range(int(rng.integers(3, 7))):
        ft = rng.uniform(0.03, dur - 0.04)
        g = make_frozen_shell_crack_grain(rng, duration_ms=rng.uniform(7.0, 13.0),
                                          frost_hz=rng.uniform(2400, 4200), crisp=0.85)
        add_stereo_event(buf_l, buf_r, int(ft * SR), g, pan=rng.uniform(-0.6, 0.6), gain=rng.uniform(0.14, 0.32), haas_ms=0.25)

    fo = int(0.036 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_tanghulu_juicy_squish_clip(seed, sugar_crunch=0.82):
    """
    Tanghulu inner juicy fruit squish + hard crystal sugar crunch ("噗滋爆汁＋硬糖嘎吱!"):
    - Bright, watery, wet juicy fruit-pulp squelch & splashy high-freq droplet pops!
    - Sharp hard glass-candy bits crunching sharply between wet juicy flesh!
    """
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.34, 0.50)
    n_samp = int(SR * dur)
    t = np.arange(n_samp, dtype=np.float64) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    peak_t = dur * rng.uniform(0.28, 0.46)
    juice_env = np.exp(-((t - peak_t) / (dur * 0.25)) ** 2) * (1.0 - np.exp(-t / 0.015))

    # Watery juicy fruit pulp squirt (brighter & wetter than buttercream or sponge!)
    wet_l = bp_filter(rng.normal(0, 1, n_samp), 1100.0, 4800.0, order=2) * 0.62 + bp_filter(rng.normal(0, 1, n_samp), 340.0, 1050.0, order=2) * 0.48
    wet_r = bp_filter(rng.normal(0, 1, n_samp), 1100.0, 4800.0, order=2) * 0.62 + bp_filter(rng.normal(0, 1, n_samp), 340.0, 1050.0, order=2) * 0.48
    # Rapid juicy pulp flutter modulation
    flutter = 0.55 + 0.45 * np.sin(2.0 * math.pi * rng.uniform(14.0, 22.0) * t + rng.uniform(0, 6.28))
    buf_l += wet_l * juice_env * flutter * 0.85
    buf_r += wet_r * juice_env * flutter * 0.85

    # Sparkling wet juice-vesicle burst pops ("噗滋滋水感爆汁!")
    for _ in range(int(rng.integers(14, 24))):
        bt = np.clip(rng.normal(peak_t, dur * 0.24), 0.015, dur - 0.04)
        blen = int(SR * rng.uniform(0.006, 0.018))
        tt = np.arange(blen) / SR
        bf0 = rng.uniform(750.0, 1850.0)
        bf1 = bf0 * rng.uniform(1.75, 2.95)
        bph = 2.0 * math.pi * np.cumsum(np.linspace(bf0, bf1, blen)) / SR
        drop = np.sin(bph) * np.sin(math.pi * tt / (blen / SR)) * np.exp(-tt / 0.0065)
        add_stereo_event(buf_l, buf_r, int(bt * SR), drop, pan=rng.uniform(-0.65, 0.65),
                         gain=rng.uniform(0.18, 0.42), haas_ms=0.25)

    # Hard crystal sugar shards crunching sharply ("硬糖碴嘎吱咔嚓!")
    if sugar_crunch > 0.08:
        n_s = int(rng.integers(14, 26) * sugar_crunch)
        for _ in range(n_s):
            st = np.clip(rng.normal(peak_t, dur * 0.22), 0.012, dur - 0.032)
            g = make_glass_candy_grain(rng, duration_ms=rng.uniform(10.0, 19.0),
                                       crystal_hz=rng.uniform(2800.0, 5600.0), sparkle=1.15)
            add_stereo_event(buf_l, buf_r, int(st * SR), g, pan=rng.uniform(-0.72, 0.72),
                             gain=rng.uniform(0.18, 0.56) * sugar_crunch, haas_ms=rng.uniform(0.15, 0.55))

    fi, fo = int(0.008 * SR), int(0.045 * SR)
    buf_l[:fi] *= np.linspace(0, 1, fi)
    buf_r[:fi] *= np.linspace(0, 1, fi)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_tanghulu_rebound_clip(seed):
    """Sticky glossy syrup string release + crisp tiny glass-sugar tinkle."""
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.24, 0.36)
    n_samp = int(SR * dur)
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    # Wet glossy syrup lift-off zip-pop
    for k in range(3):
        t0 = 0.02 + k * rng.uniform(0.025, 0.048)
        plen = int(SR * rng.uniform(0.012, 0.022))
        pt = np.arange(plen) / SR
        pf0 = rng.uniform(620.0, 1100.0)
        pf1 = pf0 * rng.uniform(2.1, 3.2)
        pph = 2.0 * math.pi * np.cumsum(np.linspace(pf0, pf1, plen)) / SR
        pop = np.sin(pph) * np.sin(math.pi * pt / (plen / SR)) * 0.65
        add_stereo_event(buf_l, buf_r, int(t0 * SR), pop, pan=rng.uniform(-0.4, 0.4), gain=0.68 - k * 0.14, haas_ms=0.22)

    for _ in range(int(rng.integers(4, 8))):
        ft = rng.uniform(0.02, dur - 0.04)
        g = make_glass_candy_grain(rng, duration_ms=rng.uniform(9.0, 16.0),
                                   crystal_hz=rng.uniform(3600, 6800), sparkle=1.2)
        add_stereo_event(buf_l, buf_r, int(ft * SR), g, pan=rng.uniform(-0.6, 0.6), gain=rng.uniform(0.14, 0.34), haas_ms=0.28)

    fo = int(0.032 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


# =============================================================================
# PART D: WORK #04 — DONUT THICK TEMPERED CHOCOLATE SHELL + AIRY BRIOCHE BREAD
# (COMPLETELY DISTINCT CHUNKY LOW-MID CHOCO SNAP + DRY FLUFFY BREAD AIR FOAM!)
# =============================================================================

def make_thick_chocolate_grain(rng, duration_ms=18.0, woody_hz=520.0, thickness=1.2):
    """
    Thick tempered chocolate bar / Magnum-style donut glaze snap:
    - Deep, chunky, solid woody-choco fracture thump (280 - 1350 Hz — heavy & crisp, ZERO metallic glass ring!)
    - Clean snappy mid-high break (1.6 - 5.6 kHz)
    - Tight fast damping (2 - 4.5 ms -> unmistakable solid chocolate SNAP!)
    """
    n = max(90, int(SR * duration_ms / 1000.0))
    t = np.arange(n, dtype=np.float64) / SR
    noise = rng.normal(0.0, 1.0, n)

    sgn = 1.0 if rng.random() > 0.5 else -1.0
    # Heavy chunky chocolate fracture transient
    choco_click = sgn * (1.0 - np.exp(-t / 0.00018)) * np.exp(-t / rng.uniform(0.0006, 0.0014)) * 1.4

    # Thick solid chocolate woody-snap resonance (low-mid weight!)
    body = np.zeros(n)
    for mult, amp, dec in [
        (1.0, 0.85, rng.uniform(0.0028, 0.0052)),
        (rng.uniform(1.85, 2.35), 0.55, rng.uniform(0.0016, 0.0032)),
        (rng.uniform(3.10, 3.85), 0.30, rng.uniform(0.0009, 0.0020)),
    ]:
        body += np.sin(2.0 * math.pi * (woody_hz * mult) * t + rng.uniform(0, 6.28)) * np.exp(-t / dec) * amp

    # Clean mid-band chocolate crack (capped ~6.5 kHz so it sounds rich & chocolatey, not glassy!)
    snap_mid = bp_filter(noise, 1300.0, 6200.0, order=2) * np.exp(-t / rng.uniform(0.0008, 0.0022)) * (1.35 * thickness)
    thud_lo = bp_filter(noise, 240.0, 1250.0, order=2) * np.exp(-t / rng.uniform(0.0020, 0.0045)) * (1.15 * thickness)

    grain = choco_click * 0.65 + body * (0.78 * thickness) + snap_mid + thud_lo
    fade = min(28, n // 4)
    grain[-fade:] *= np.linspace(1.0, 0.0, fade)
    return grain


def generate_donut_choco_clip(seed, style="snap"):
    """Chunky tempered chocolate shell snap + occasional crisp candy sprinkle rattle!"""
    rng = np.random.default_rng(seed)
    if style == "snap":
        dur = rng.uniform(0.26, 0.38)
        n_grains = int(rng.integers(10, 18))
    elif style == "shatter":
        dur = rng.uniform(0.40, 0.58)
        n_grains = int(rng.integers(22, 34))
    else:  # hairline
        dur = rng.uniform(0.24, 0.36)
        n_grains = int(rng.integers(9, 16))

    n_samp = int(SR * dur)
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)
    t_all = np.arange(n_samp) / SR

    # Soft puffy brioche bread cushion air puff right beneath the thick chocolate break!
    bread_air = bp_filter(rng.normal(0, 1, n_samp), 260.0, 1650.0, order=2)
    puff_env = np.exp(-((t_all - 0.04) / 0.055) ** 2) * 0.24
    buf_l += bread_air * puff_env
    buf_r += np.roll(bread_air, 22) * puff_env

    choco_base = rng.uniform(360.0, 620.0)
    for i in range(n_grains):
        if style == "snap":
            if i < 2:
                # Bold chunky chocolate SNAP ("咔扣!")
                t_ms = rng.uniform(5.0, 20.0)
                gain = rng.uniform(1.15, 1.65)
                w_hz = choco_base * rng.uniform(0.85, 1.12)
                th = 1.45
            else:
                prog = (i - 2) / max(1, n_grains - 2)
                t_ms = rng.uniform(18.0, (dur - 0.045) * 1000.0)
                gain = rng.uniform(0.28, 0.88) * (1.0 - 0.38 * prog)
                w_hz = choco_base * rng.uniform(0.95, 1.65)
                th = rng.uniform(0.85, 1.25)
        elif style == "shatter":
            prog = (i / n_grains) ** 1.10
            t_ms = max(2.0, 7.0 + prog * (dur - 0.06) * 1000.0 + rng.uniform(-12.0, 12.0))
            gain = rng.uniform(0.48, 1.52) * (1.14 - 0.38 * prog)
            w_hz = choco_base * rng.uniform(0.80, 1.75)
            th = rng.uniform(0.95, 1.50)
        else:  # hairline
            prog = i / n_grains
            t_ms = max(2.0, 5.0 + prog * (dur - 0.05) * 1000.0 + rng.uniform(-6.0, 6.0))
            gain = rng.uniform(0.32, 0.96) * (0.72 + 0.42 * prog)
            w_hz = choco_base * rng.uniform(1.15, 1.85)
            th = 0.85

        g = make_thick_chocolate_grain(rng, duration_ms=rng.uniform(12.0, 22.0), woody_hz=w_hz, thickness=th)
        add_stereo_event(buf_l, buf_r, int(t_ms * SR / 1000.0), g,
                         pan=rng.uniform(-0.72, 0.72), gain=gain, haas_ms=rng.uniform(0.18, 0.62))

    # Occasional tiny hard candy sprinkle ticks rattling off!
    if rng.random() < 0.75:
        for _ in range(int(rng.integers(2, 6))):
            st = rng.uniform(0.03, dur - 0.04)
            slen = int(SR * 0.008)
            tt = np.arange(slen) / SR
            sp = np.sin(2.0 * math.pi * rng.uniform(5200, 8400) * tt) * np.exp(-tt / 0.0014) * 0.45
            add_stereo_event(buf_l, buf_r, int(st * SR), sp, pan=rng.uniform(-0.75, 0.75), gain=rng.uniform(0.25, 0.55), haas_ms=0.3)

    fo = int(0.03 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_donut_bread_squish_clip(seed, choco_amount=0.80):
    """
    Fluffy airy brioche bread squishy compression ("呼嘶—蓬鬆氣孔空氣壓縮") + chunky chocolate chips!
    ZERO wet squelch, ZERO juicy pops, ZERO rubbery boing — pure soft warm airy bakery foam!
    """
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.36, 0.56)
    n_samp = int(SR * dur)
    t = np.arange(n_samp, dtype=np.float64) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    peak_t = dur * rng.uniform(0.28, 0.48)
    # Soft pillowy bakery dough air-release envelope
    air_env = np.exp(-((t - peak_t) / (dur * 0.30)) ** 2) * (1.0 - np.exp(-t / 0.025))

    # Warm breathy open-cell bread foam air whoosh (220 - 2600 Hz silky dry air!)
    n_l, n_r = rng.normal(0, 1, n_samp), rng.normal(0, 1, n_samp)
    foam_l = bp_filter(n_l, 220.0, 1350.0, order=2) * 0.78 + bp_filter(n_l, 1400.0, 3400.0, order=2) * 0.34
    foam_r = bp_filter(n_r, 220.0, 1350.0, order=2) * 0.78 + bp_filter(n_r, 1400.0, 3400.0, order=2) * 0.34
    # Subtle soft yeast-crumb cellular micro-rustle
    crumb_rustle_l = bp_filter(rng.normal(0, 1, n_samp), 2600.0, 6200.0, order=2) * (0.5 + 0.5 * np.sin(2.0 * math.pi * rng.uniform(18, 28) * t)) * 0.16
    crumb_rustle_r = bp_filter(rng.normal(0, 1, n_samp), 2600.0, 6200.0, order=2) * (0.5 + 0.5 * np.sin(2.0 * math.pi * rng.uniform(18, 28) * t + 1.1)) * 0.16

    buf_l += (foam_l + crumb_rustle_l) * air_env * 0.95
    buf_r += (foam_r + crumb_rustle_r) * air_env * 0.95

    # Chunky broken chocolate flakes snapping softly against the pillowy dough!
    if choco_amount > 0.08:
        n_c = int(rng.integers(10, 20) * choco_amount)
        for _ in range(n_c):
            ct = np.clip(rng.normal(peak_t, dur * 0.24), 0.015, dur - 0.035)
            g = make_thick_chocolate_grain(rng, duration_ms=rng.uniform(9.0, 17.0),
                                           woody_hz=rng.uniform(420.0, 780.0), thickness=0.85)
            add_stereo_event(buf_l, buf_r, int(ct * SR), g, pan=rng.uniform(-0.68, 0.68),
                             gain=rng.uniform(0.18, 0.54) * choco_amount, haas_ms=rng.uniform(0.14, 0.52))

    fi, fo = int(0.012 * SR), int(0.055 * SR)
    buf_l[:fi] *= np.linspace(0, 1, fi)
    buf_r[:fi] *= np.linspace(0, 1, fi)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_donut_rebound_clip(seed):
    """Slow-rising puffy brioche memory-foam air inhale ("呼嘶—蓬鬆麵包慢回彈")!"""
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.32, 0.48)
    n_samp = int(SR * dur)
    t = np.arange(n_samp) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    env = np.sin(math.pi * np.clip(t / (dur * 0.90), 0, 1)) ** 1.3
    air_l = bp_filter(rng.normal(0, 1, n_samp), 450.0, 3200.0, order=2) * env * 0.55
    air_r = bp_filter(rng.normal(0, 1, n_samp), 450.0, 3200.0, order=2) * env * 0.55
    buf_l += air_l
    buf_r += air_r

    # 2-4 tiny dry chocolate flake settles
    for _ in range(int(rng.integers(2, 5))):
        ft = rng.uniform(0.04, dur - 0.05)
        g = make_thick_chocolate_grain(rng, duration_ms=rng.uniform(7.0, 12.0),
                                       woody_hz=rng.uniform(520, 880), thickness=0.55)
        add_stereo_event(buf_l, buf_r, int(ft * SR), g, pan=rng.uniform(-0.55, 0.55), gain=rng.uniform(0.14, 0.30), haas_ms=0.25)

    fo = int(0.045 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


# =============================================================================
# PART E: WORK #05 — HONEYCOMB HEXAGONAL BEESWAX CELL POP + OOZING LIQUID HONEY
# (COMPLETELY DISTINCT MULTI-CHAMBER WAX CRUNCH + ULTRA-VISCOUS HONEY SQUELCH!)
# =============================================================================

def make_beeswax_cell_pop_grain(rng, duration_ms=13.0, cell_hz=1450.0, crunch=1.1):
    """
    One tiny sealed hexagonal beeswax chamber popping & collapsing under fingertip:
    - Crisp micro-bubble pop (quick upward pitch snap 900 -> 2400 Hz like tiny crisp wax cell!)
    - Chewy-crisp waxy wall tear (1.4 - 6.8 kHz tight burst — distinctly waxy, NOT glassy or hollow!)
    """
    n = max(72, int(SR * duration_ms / 1000.0))
    t = np.arange(n, dtype=np.float64) / SR
    noise = rng.normal(0.0, 1.0, n)

    # Tiny hexagonal wax chamber pop (mini crisp bubble collapse!)
    f_sweep = cell_hz * (0.78 + 0.65 * (t / (n / SR)) ** 0.7)
    ph = 2.0 * math.pi * np.cumsum(f_sweep) / SR
    cell_pop = np.sin(ph) * np.exp(-t / rng.uniform(0.0014, 0.0032)) * 0.78

    # Crystallized honey-wax crisp wall crunch (1.6 - 7.8 kHz)
    wax_tear = bp_filter(noise, 1600.0, 7800.0, order=2) * np.exp(-t / rng.uniform(0.0007, 0.0022)) * (1.42 * crunch)
    # Subtle chewy beeswax mid body (500 - 1600 Hz)
    chew_mid = bp_filter(noise, 500.0, 1600.0, order=2) * np.exp(-t / rng.uniform(0.0022, 0.0048)) * 0.72

    grain = cell_pop + wax_tear + chew_mid
    fade = min(24, n // 4)
    grain[-fade:] *= np.linspace(1.0, 0.0, fade)
    return grain


def generate_honeycomb_wax_clip(seed, style="snap"):
    """Rapid-fire hexagonal beeswax chambers collapsing + honey crystal crackle ("啵咔咔咔!")."""
    rng = np.random.default_rng(seed)
    if style == "snap":
        dur = rng.uniform(0.28, 0.42)
        n_cells = int(rng.integers(14, 24))
    elif style == "shatter":
        dur = rng.uniform(0.44, 0.64)
        n_cells = int(rng.integers(28, 46))
    else:  # hairline
        dur = rng.uniform(0.26, 0.40)
        n_cells = int(rng.integers(12, 20))

    n_samp = int(SR * dur)
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)
    t_all = np.arange(n_samp) / SR

    # Subtle oozing thick honey wet bed emerging right as the wax caps collapse!
    ooze = bp_filter(rng.normal(0, 1, n_samp), 320.0, 1400.0, order=2) * (0.55 + 0.45 * np.sin(2.0 * math.pi * 6.5 * t_all))
    ooze_env = np.exp(-((t_all - dur * 0.48) / (dur * 0.30)) ** 2) * (0.28 if style != "hairline" else 0.14)
    buf_l += ooze * ooze_env
    buf_r += np.roll(ooze, 30) * ooze_env

    base_cell_hz = rng.uniform(1100.0, 1850.0)
    for i in range(n_cells):
        prog = (i / n_cells) ** (1.05 if style == "shatter" else 1.15)
        t_ms = max(2.0, 6.0 + prog * (dur - 0.055) * 1000.0 + rng.uniform(-11.0, 11.0))
        gain = rng.uniform(0.42, 1.38) * (1.08 - 0.35 * prog) if style != "hairline" else rng.uniform(0.30, 0.88)
        c_hz = base_cell_hz * rng.uniform(0.75, 1.55)
        g = make_beeswax_cell_pop_grain(rng, duration_ms=rng.uniform(9.0, 18.0), cell_hz=c_hz, crunch=rng.uniform(0.9, 1.45))
        add_stereo_event(buf_l, buf_r, int(t_ms * SR / 1000.0), g,
                         pan=rng.uniform(-0.78, 0.78), gain=gain, haas_ms=rng.uniform(0.18, 0.65))

    fo = int(0.032 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_honeycomb_ooze_squish_clip(seed, wax_amount=0.80):
    """
    Ultra-viscous raw liquid honey oozing & bubbling ("咕嚕噗滋—濃稠蜂蜜爆漿")
    + continuous chewy beeswax chamber crunching ("咀嚼蜂蠟咔滋咔滋")!
    """
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.40, 0.58)
    n_samp = int(SR * dur)
    t = np.arange(n_samp, dtype=np.float64) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    peak_t = dur * rng.uniform(0.32, 0.52)
    env = np.exp(-((t - peak_t) / (dur * 0.29)) ** 2) * (1.0 - np.exp(-t / 0.025))

    # Layer 1: Ultra-thick syrupy liquid honey slow viscous squelch (180 - 1150 Hz sticky low-mid!)
    raw_l, raw_r = rng.normal(0, 1, n_samp), rng.normal(0, 1, n_samp)
    syrup_l = bp_filter(raw_l, 180.0, 720.0, order=3) * 0.88 + bp_filter(raw_l, 740.0, 2100.0, order=2) * 0.48
    syrup_r = bp_filter(raw_r, 180.0, 720.0, order=3) * 0.88 + bp_filter(raw_r, 740.0, 2100.0, order=2) * 0.48
    # Slow oozing thick syrupy undulation (3.5 - 6.5 Hz!)
    ooze_mod = 0.52 + 0.48 * np.sin(2.0 * math.pi * rng.uniform(3.8, 6.8) * t + rng.uniform(0, 6.28))
    buf_l += syrup_l * env * ooze_mod * 0.96
    buf_r += syrup_r * env * ooze_mod * 0.96

    # Layer 2: Sticky thick honey-thread snap-bubbles & viscous glugs ("咕嚕—啵滋!")
    for _ in range(int(rng.integers(12, 22))):
        bt = np.clip(rng.normal(peak_t, dur * 0.26), 0.02, dur - 0.048)
        blen = int(SR * rng.uniform(0.014, 0.036))
        tt = np.arange(blen) / SR
        # Deep syrupy glug-pop (lower, thicker, stickier than watery fruit!)
        bf0 = rng.uniform(220.0, 560.0)
        bf1 = bf0 * rng.uniform(2.1, 3.6)
        bph = 2.0 * math.pi * np.cumsum(bf0 + (bf1 - bf0) * (tt / (blen / SR)) ** 1.7) / SR
        glug = np.sin(bph) * np.sin(math.pi * tt / (blen / SR)) ** 1.3 * np.exp(-tt / 0.015)
        add_stereo_event(buf_l, buf_r, int(bt * SR), glug, pan=rng.uniform(-0.62, 0.62),
                         gain=rng.uniform(0.24, 0.50), haas_ms=0.30)

    # Layer 3: Chewy crisp beeswax cell walls crunching inside the oozing honey!
    if wax_amount > 0.08:
        n_w = int(rng.integers(14, 26) * wax_amount)
        for _ in range(n_w):
            wt = np.clip(rng.normal(peak_t, dur * 0.24), 0.015, dur - 0.035)
            g = make_beeswax_cell_pop_grain(rng, duration_ms=rng.uniform(8.0, 15.0),
                                            cell_hz=rng.uniform(1050, 2200), crunch=1.05)
            add_stereo_event(buf_l, buf_r, int(wt * SR), g, pan=rng.uniform(-0.74, 0.74),
                             gain=rng.uniform(0.18, 0.52) * wax_amount, haas_ms=rng.uniform(0.15, 0.55))

    fi, fo = int(0.012 * SR), int(0.055 * SR)
    buf_l[:fi] *= np.linspace(0, 1, fi)
    buf_r[:fi] *= np.linspace(0, 1, fi)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_honeycomb_rebound_clip(seed):
    """Ultra-sticky honey-strand pull-off & syrupy slurp-pop ("滋啵—濃蜜拉絲回彈")!"""
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.30, 0.44)
    n_samp = int(SR * dur)
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    # Sticky honey thread peeling off fingertip (multiple juicy ascending slurp-pops!)
    for k in range(4):
        t0 = 0.018 + k * rng.uniform(0.035, 0.062)
        plen = int(SR * rng.uniform(0.016, 0.032))
        pt = np.arange(plen) / SR
        pf0 = rng.uniform(260.0, 520.0)
        pf1 = pf0 * rng.uniform(2.3, 3.8)
        pph = 2.0 * math.pi * np.cumsum(pf0 + (pf1 - pf0) * (pt / (plen / SR)) ** 1.8) / SR
        pop = np.sin(pph) * np.sin(math.pi * pt / (plen / SR)) * 0.72
        add_stereo_event(buf_l, buf_r, int(t0 * SR), pop, pan=rng.uniform(-0.45, 0.45),
                         gain=0.72 - k * 0.12, haas_ms=0.25)

    for _ in range(int(rng.integers(4, 8))):
        ft = rng.uniform(0.03, dur - 0.04)
        g = make_beeswax_cell_pop_grain(rng, duration_ms=rng.uniform(7.0, 13.0), cell_hz=rng.uniform(1200, 2100), crunch=0.8)
        add_stereo_event(buf_l, buf_r, int(ft * SR), g, pan=rng.uniform(-0.6, 0.6), gain=rng.uniform(0.14, 0.30), haas_ms=0.25)

    fo = int(0.038 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


# =============================================================================
# PART F: WORK #06 — POPSICLE FROZEN ICE-CHOCO SHELL + VELVETY FROSTY GELATO
# (COMPLETELY DISTINCT CHILLED FROST-SNAP + FINE SORBET ICE-CRYSTAL "沙沙" CRUNCH!)
# =============================================================================

def make_frozen_shell_crack_grain(rng, duration_ms=17.0, frost_hz=2300.0, crisp=1.2):
    """
    Ice-cold freezer-chilled Magnum chocolate/ice shell snapping off frozen gelato:
    - Razor-cold crisp frost snap (1.6 - 10.5 kHz cold brittle burst — crisper & colder than donut!)
    - Subtle frozen almond/ice crystal bite grit (6.5 - 15.5 kHz chilly sparkle!)
    - Tight cold shell-body thump (650 - 1900 Hz, higher/tighter than room-temp donut chocolate!)
    """
    n = max(84, int(SR * duration_ms / 1000.0))
    t = np.arange(n, dtype=np.float64) / SR
    noise = rng.normal(0.0, 1.0, n)

    sgn = 1.0 if rng.random() > 0.5 else -1.0
    frost_shock = sgn * (1.0 - np.exp(-t / 0.00010)) * np.exp(-t / rng.uniform(0.00035, 0.00085)) * 1.48

    # Chilled brittle frost-shell plate modes (tight cold damping 1.5 - 4 ms!)
    cold_modes = np.zeros(n)
    for mult, amp, dec in [
        (1.0, 0.65, rng.uniform(0.0018, 0.0038)),
        (rng.uniform(1.65, 2.05), 0.48, rng.uniform(0.0012, 0.0026)),
        (rng.uniform(2.85, 3.45), 0.30, rng.uniform(0.0008, 0.0018)),
    ]:
        cold_modes += np.sin(2.0 * math.pi * (frost_hz * mult) * t + rng.uniform(0, 6.28)) * np.exp(-t / dec) * amp

    # Chilly ice-frost sparkle + crisp cold snap
    ice_sparkle = bp_filter(noise, 5800.0, 15800.0, order=2) * np.exp(-t / rng.uniform(0.0006, 0.0018)) * (1.45 * crisp)
    cold_snap = bp_filter(noise, 720.0, 3100.0, order=2) * np.exp(-t / rng.uniform(0.0014, 0.0034)) * (1.05 * crisp)

    grain = frost_shock * 0.65 + cold_modes * 0.65 + ice_sparkle + cold_snap
    fade = min(26, n // 4)
    grain[-fade:] *= np.linspace(1.0, 0.0, fade)
    return grain


def generate_popsicle_frost_clip(seed, style="snap"):
    """Chilled frozen crispy ice-cream shell snapping + frosty snow-crystal crunch ("咔嚓冰脆!")."""
    rng = np.random.default_rng(seed)
    if style == "snap":
        dur = rng.uniform(0.28, 0.40)
        n_grains = int(rng.integers(13, 22))
    elif style == "shatter":
        dur = rng.uniform(0.42, 0.60)
        n_grains = int(rng.integers(26, 40))
    else:  # hairline
        dur = rng.uniform(0.26, 0.38)
        n_grains = int(rng.integers(12, 20))

    n_samp = int(SR * dur)
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)
    t_all = np.arange(n_samp) / SR

    # Subtle frosty ice-cream scoop scrape right underneath the chilled snap ("沙—")
    frost_bed = bp_filter(rng.normal(0, 1, n_samp), 2600.0, 9200.0, order=2) * np.exp(-((t_all - dur * 0.42) / (dur * 0.28)) ** 2) * 0.18
    buf_l += frost_bed
    buf_r += np.roll(frost_bed, 24)

    base_frost = rng.uniform(1650.0, 2850.0)
    for i in range(n_grains):
        if style == "snap":
            if i < 3:
                t_ms = rng.uniform(4.0, 20.0)
                gain = rng.uniform(1.08, 1.56)
                f_hz = base_frost * rng.uniform(0.88, 1.15)
                cr = 1.38
            else:
                prog = (i - 3) / max(1, n_grains - 3)
                t_ms = rng.uniform(18.0, (dur - 0.045) * 1000.0)
                gain = rng.uniform(0.26, 0.84) * (1.0 - 0.40 * prog)
                f_hz = base_frost * rng.uniform(1.0, 1.75)
                cr = rng.uniform(0.95, 1.4)
        elif style == "shatter":
            prog = (i / n_grains) ** 1.08
            t_ms = max(2.0, 6.0 + prog * (dur - 0.06) * 1000.0 + rng.uniform(-11.0, 11.0))
            gain = rng.uniform(0.45, 1.48) * (1.12 - 0.40 * prog)
            f_hz = base_frost * rng.uniform(0.85, 1.80)
            cr = rng.uniform(1.05, 1.55)
        else:
            prog = i / n_grains
            t_ms = max(2.0, 4.0 + prog * (dur - 0.05) * 1000.0 + rng.uniform(-5.0, 5.0))
            gain = rng.uniform(0.30, 0.92) * (0.72 + 0.42 * prog)
            f_hz = base_frost * rng.uniform(1.20, 1.90)
            cr = 1.35

        g = make_frozen_shell_crack_grain(rng, duration_ms=rng.uniform(11.0, 21.0), frost_hz=f_hz, crisp=cr)
        add_stereo_event(buf_l, buf_r, int(t_ms * SR / 1000.0), g,
                         pan=rng.uniform(-0.76, 0.76), gain=gain, haas_ms=rng.uniform(0.18, 0.65))

    fo = int(0.032 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_popsicle_gelato_squish_clip(seed, shell_amount=0.80):
    """
    Velvety chilled gelato / icy sorbet compression ("沙沙綿密—冰淇淋微冰沙壓縮")
    + chilled crispy shell & roasted almond micro-crunches!
    Completely distinct from sponge bounce, buttercream wet squelch, juicy fruit, bread air, and honey glugs!
    """
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.36, 0.54)
    n_samp = int(SR * dur)
    t = np.arange(n_samp, dtype=np.float64) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    peak_t = dur * rng.uniform(0.30, 0.48)
    env = np.exp(-((t - peak_t) / (dur * 0.28)) ** 2) * (1.0 - np.exp(-t / 0.020))

    # Layer 1: Dense velvety gelato smooth scoop glide (240 - 1100 Hz cool dense body)
    n_l, n_r = rng.normal(0, 1, n_samp), rng.normal(0, 1, n_samp)
    velvet_l = bp_filter(n_l, 240.0, 1050.0, order=2) * 0.72
    velvet_r = bp_filter(n_r, 240.0, 1050.0, order=2) * 0.72

    # Layer 2: Signature fine frozen sorbet / ice-cream micro-crystal "沙沙沙" bite texture!
    # Rapid granular icy crystal micro-shears across 3.0 - 12.5 kHz!
    frost_l = bp_filter(rng.normal(0, 1, n_samp), 3000.0, 12200.0, order=2)
    frost_r = bp_filter(rng.normal(0, 1, n_samp), 3000.0, 12200.0, order=2)
    # Fine crunchy snow-crystal micro-modulation (28 - 45 Hz crisp micro-granules!)
    gran_mod = 0.45 + 0.55 * np.abs(np.sin(2.0 * math.pi * rng.uniform(26.0, 42.0) * t + rng.uniform(0, 6.28)))
    buf_l += (velvet_l + frost_l * gran_mod * 0.58) * env * 0.95
    buf_r += (velvet_r + frost_r * gran_mod * 0.58) * env * 0.95

    # Layer 3: Chilled broken chocolate-almond shell shards crunching in the cold gelato!
    if shell_amount > 0.08:
        n_s = int(rng.integers(12, 24) * shell_amount)
        for _ in range(n_s):
            st = np.clip(rng.normal(peak_t, dur * 0.23), 0.015, dur - 0.032)
            g = make_frozen_shell_crack_grain(rng, duration_ms=rng.uniform(8.0, 16.0),
                                              frost_hz=rng.uniform(1900, 3800), crisp=1.05)
            add_stereo_event(buf_l, buf_r, int(st * SR), g, pan=rng.uniform(-0.72, 0.72),
                             gain=rng.uniform(0.18, 0.54) * shell_amount, haas_ms=rng.uniform(0.14, 0.52))

    fi, fo = int(0.010 * SR), int(0.050 * SR)
    buf_l[:fi] *= np.linspace(0, 1, fi)
    buf_r[:fi] *= np.linspace(0, 1, fi)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_popsicle_rebound_clip(seed):
    """Cool frosted-sorbet soft release sigh ("呼沙—冰脆微響")!"""
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.28, 0.40)
    n_samp = int(SR * dur)
    t = np.arange(n_samp) / SR
    buf_l, buf_r = np.zeros(n_samp), np.zeros(n_samp)

    env = np.sin(math.pi * np.clip(t / (dur * 0.88), 0, 1)) ** 1.3
    frost_l = bp_filter(rng.normal(0, 1, n_samp), 2400.0, 9500.0, order=2) * env * 0.42
    frost_r = bp_filter(rng.normal(0, 1, n_samp), 2400.0, 9500.0, order=2) * env * 0.42
    buf_l += frost_l
    buf_r += frost_r

    for _ in range(int(rng.integers(3, 7))):
        ft = rng.uniform(0.03, dur - 0.04)
        g = make_frozen_shell_crack_grain(rng, duration_ms=rng.uniform(7.0, 13.0),
                                          frost_hz=rng.uniform(2400, 4200), crisp=0.85)
        add_stereo_event(buf_l, buf_r, int(ft * SR), g, pan=rng.uniform(-0.6, 0.6), gain=rng.uniform(0.14, 0.32), haas_ms=0.25)

    fo = int(0.036 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def generate_recoat_glaze_clip():
    rng = np.random.default_rng(999)
    dur = 0.62
    n_samp = int(SR * dur)
    t = np.arange(n_samp) / SR
    shimmer = np.zeros(n_samp)
    for f, delay in [(523.25, 0.04), (659.25, 0.10), (783.99, 0.16), (1046.5, 0.23), (1318.5, 0.30)]:
        dt = np.maximum(0.0, t - delay)
        shimmer += (t >= delay).astype(np.float64) * np.sin(2.0 * math.pi * f * dt) * np.exp(-dt / 0.14) * 0.22
    sweep = bp_filter(rng.normal(0, 1, n_samp), 2000.0, 7200.0, order=2) * np.exp(-((t - 0.18) / 0.12) ** 2) * 0.18
    buf_l = shimmer + sweep
    buf_r = shimmer * 0.96 + np.roll(sweep, 45)
    fo = int(0.06 * SR)
    buf_l[-fo:] *= np.linspace(1, 0, fo)
    buf_r[-fo:] *= np.linspace(1, 0, fo)
    return buf_l, buf_r


def build_all_audio():
    # Clean old WAVs so directory stays tidy
    for old_wav in AUDIO_DIR.glob("*.wav"):
        old_wav.unlink()

    manifest = {
        "sample_rate": SR,
        "works": {
            "strawberry_cake": {
                "crispy_snap": [],
                "crispy_shatter": [],
                "crispy_hairline": [],
                "squish_crunch": [],
                "squish_soft": [],
                "rebound": [],
                "shard_drop": [],
                "recoat": ["recoat_glaze.wav"],
            },
            "cream_macaron": {
                "crispy_snap": [],
                "crispy_shatter": [],
                "crispy_hairline": [],
                "squish_crunch": [],
                "squish_soft": [],
                "rebound": [],
                "shard_drop": [],
                "recoat": ["recoat_glaze.wav"],
            },
            "tanghulu": {
                "crispy_snap": [],
                "crispy_shatter": [],
                "crispy_hairline": [],
                "squish_crunch": [],
                "squish_soft": [],
                "rebound": [],
                "shard_drop": [],
                "recoat": ["recoat_glaze.wav"],
            },
            "crispy_donut": {
                "crispy_snap": [],
                "crispy_shatter": [],
                "crispy_hairline": [],
                "squish_crunch": [],
                "squish_soft": [],
                "rebound": [],
                "shard_drop": [],
                "recoat": ["recoat_glaze.wav"],
            },
            "honeycomb": {
                "crispy_snap": [],
                "crispy_shatter": [],
                "crispy_hairline": [],
                "squish_crunch": [],
                "squish_soft": [],
                "rebound": [],
                "shard_drop": [],
                "recoat": ["recoat_glaze.wav"],
            },
            "popsicle": {
                "crispy_snap": [],
                "crispy_shatter": [],
                "crispy_hairline": [],
                "squish_crunch": [],
                "squish_soft": [],
                "rebound": [],
                "shard_drop": [],
                "recoat": ["recoat_glaze.wav"],
            },
        },
    }

    # --- WORK #01: CAKE ASMR BANK ---
    cake_m = manifest["works"]["strawberry_cake"]
    for i in range(5):
        fn = f"cake_crispy_snap_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_cake_crispy_clip(1100 + i, "snap"), target_peak=0.93)
        cake_m["crispy_snap"].append(fn)
    for i in range(5):
        fn = f"cake_crispy_shatter_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_cake_crispy_clip(1200 + i, "shatter"), target_peak=0.94)
        cake_m["crispy_shatter"].append(fn)
    for i in range(3):
        fn = f"cake_crispy_hairline_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_cake_crispy_clip(1300 + i, "hairline"), target_peak=0.88)
        cake_m["crispy_hairline"].append(fn)
    for i in range(8):
        fn = f"cake_squish_qq_crunch_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_cake_squish_qq_clip(1400 + i, 0.58 + 0.42 * ((i % 4) / 3.0)), target_peak=0.90)
        cake_m["squish_crunch"].append(fn)
    for i in range(4):
        fn = f"cake_squish_qq_soft_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_cake_squish_qq_clip(1500 + i, 0.10), target_peak=0.86)
        cake_m["squish_soft"].append(fn)
    for i in range(4):
        fn = f"cake_rebound_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_cake_rebound_clip(1600 + i), target_peak=0.80)
        cake_m["rebound"].append(fn)
    for i in range(3):
        fn = f"cake_shard_drop_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_shard_drop_clip(1700 + i, kind="cake"), target_peak=0.72)
        cake_m["shard_drop"].append(fn)

    # --- WORK #02: MACARON ASMR BANK (COMPLETELY DISTINCT ACOUSTIC ENGINE!) ---
    mac_m = manifest["works"]["cream_macaron"]
    for i in range(5):
        fn = f"macaron_meringue_snap_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_macaron_crispy_clip(2100 + i, "snap"), target_peak=0.93)
        mac_m["crispy_snap"].append(fn)
    for i in range(5):
        fn = f"macaron_meringue_shatter_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_macaron_crispy_clip(2200 + i, "shatter"), target_peak=0.94)
        mac_m["crispy_shatter"].append(fn)
    for i in range(3):
        fn = f"macaron_meringue_hairline_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_macaron_crispy_clip(2300 + i, "hairline"), target_peak=0.88)
        mac_m["crispy_hairline"].append(fn)
    for i in range(8):
        fn = f"macaron_cream_crunch_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_macaron_buttercream_squish_clip(2400 + i, 0.58 + 0.42 * ((i % 4) / 3.0)), target_peak=0.90)
        mac_m["squish_crunch"].append(fn)
    for i in range(4):
        fn = f"macaron_cream_soft_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_macaron_buttercream_squish_clip(2500 + i, 0.08), target_peak=0.86)
        mac_m["squish_soft"].append(fn)
    for i in range(4):
        fn = f"macaron_rebound_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_macaron_rebound_clip(2600 + i), target_peak=0.82)
        mac_m["rebound"].append(fn)
    for i in range(3):
        fn = f"macaron_shard_drop_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_shard_drop_clip(2700 + i, kind="macaron"), target_peak=0.72)
        mac_m["shard_drop"].append(fn)

    # --- WORK #03: TANGHULU GLASS-CANDY + JUICY FRUIT ASMR BANK ---
    tan_m = manifest["works"]["tanghulu"]
    for i in range(5):
        fn = f"tanghulu_glass_snap_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_tanghulu_glass_clip(3100 + i, "snap"), target_peak=0.94)
        tan_m["crispy_snap"].append(fn)
    for i in range(5):
        fn = f"tanghulu_glass_shatter_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_tanghulu_glass_clip(3200 + i, "shatter"), target_peak=0.95)
        tan_m["crispy_shatter"].append(fn)
    for i in range(3):
        fn = f"tanghulu_glass_hairline_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_tanghulu_glass_clip(3300 + i, "hairline"), target_peak=0.89)
        tan_m["crispy_hairline"].append(fn)
    for i in range(8):
        fn = f"tanghulu_juicy_crunch_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_tanghulu_juicy_squish_clip(3400 + i, 0.58 + 0.42 * ((i % 4) / 3.0)), target_peak=0.91)
        tan_m["squish_crunch"].append(fn)
    for i in range(4):
        fn = f"tanghulu_juicy_soft_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_tanghulu_juicy_squish_clip(3500 + i, 0.10), target_peak=0.87)
        tan_m["squish_soft"].append(fn)
    for i in range(4):
        fn = f"tanghulu_rebound_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_tanghulu_rebound_clip(3600 + i), target_peak=0.82)
        tan_m["rebound"].append(fn)
    for i in range(3):
        fn = f"tanghulu_shard_drop_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_shard_drop_clip(3700 + i, kind="tanghulu"), target_peak=0.76)
        tan_m["shard_drop"].append(fn)

    # --- WORK #04: DONUT THICK CHOCOLATE SHELL + FLUFFY AIRY BRIOCHE BREAD ---
    don_m = manifest["works"]["crispy_donut"]
    for i in range(7):
        fn = f"donut_choco_snap_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_donut_choco_clip(4100 + i, "snap"), target_peak=0.94)
        don_m["crispy_snap"].append(fn)
    for i in range(7):
        fn = f"donut_choco_shatter_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_donut_choco_clip(4200 + i, "shatter"), target_peak=0.95)
        don_m["crispy_shatter"].append(fn)
    for i in range(5):
        fn = f"donut_choco_hairline_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_donut_choco_clip(4300 + i, "hairline"), target_peak=0.89)
        don_m["crispy_hairline"].append(fn)
    for i in range(9):
        fn = f"donut_bread_crunch_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_donut_bread_squish_clip(4400 + i, 0.55 + 0.45 * ((i % 4) / 3.0)), target_peak=0.90)
        don_m["squish_crunch"].append(fn)
    for i in range(5):
        fn = f"donut_bread_soft_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_donut_bread_squish_clip(4500 + i, 0.08), target_peak=0.86)
        don_m["squish_soft"].append(fn)
    for i in range(4):
        fn = f"donut_rebound_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_donut_rebound_clip(4600 + i), target_peak=0.80)
        don_m["rebound"].append(fn)
    for i in range(3):
        fn = f"donut_shard_drop_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_shard_drop_clip(4700 + i, kind="donut"), target_peak=0.75)
        don_m["shard_drop"].append(fn)

    # --- WORK #05: HONEYCOMB HEXAGONAL BEESWAX CRUNCH + OOZING RAW HONEY ---
    hon_m = manifest["works"]["honeycomb"]
    for i in range(7):
        fn = f"honeycomb_wax_snap_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_honeycomb_wax_clip(5100 + i, "snap"), target_peak=0.94)
        hon_m["crispy_snap"].append(fn)
    for i in range(7):
        fn = f"honeycomb_wax_shatter_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_honeycomb_wax_clip(5200 + i, "shatter"), target_peak=0.95)
        hon_m["crispy_shatter"].append(fn)
    for i in range(5):
        fn = f"honeycomb_wax_hairline_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_honeycomb_wax_clip(5300 + i, "hairline"), target_peak=0.89)
        hon_m["crispy_hairline"].append(fn)
    for i in range(9):
        fn = f"honeycomb_ooze_crunch_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_honeycomb_ooze_squish_clip(5400 + i, 0.55 + 0.45 * ((i % 4) / 3.0)), target_peak=0.92)
        hon_m["squish_crunch"].append(fn)
    for i in range(5):
        fn = f"honeycomb_ooze_soft_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_honeycomb_ooze_squish_clip(5500 + i, 0.08), target_peak=0.88)
        hon_m["squish_soft"].append(fn)
    for i in range(4):
        fn = f"honeycomb_rebound_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_honeycomb_rebound_clip(5600 + i), target_peak=0.84)
        hon_m["rebound"].append(fn)
    for i in range(3):
        fn = f"honeycomb_shard_drop_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_shard_drop_clip(5700 + i, kind="honeycomb"), target_peak=0.74)
        hon_m["shard_drop"].append(fn)

    # --- WORK #06: POPSICLE FROZEN CHILLED SHELL + VELVETY FROSTY GELATO ---
    pop_m = manifest["works"]["popsicle"]
    for i in range(7):
        fn = f"popsicle_frost_snap_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_popsicle_frost_clip(6100 + i, "snap"), target_peak=0.94)
        pop_m["crispy_snap"].append(fn)
    for i in range(7):
        fn = f"popsicle_frost_shatter_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_popsicle_frost_clip(6200 + i, "shatter"), target_peak=0.95)
        pop_m["crispy_shatter"].append(fn)
    for i in range(5):
        fn = f"popsicle_frost_hairline_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_popsicle_frost_clip(6300 + i, "hairline"), target_peak=0.89)
        pop_m["crispy_hairline"].append(fn)
    for i in range(9):
        fn = f"popsicle_gelato_crunch_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_popsicle_gelato_squish_clip(6400 + i, 0.55 + 0.45 * ((i % 4) / 3.0)), target_peak=0.91)
        pop_m["squish_crunch"].append(fn)
    for i in range(5):
        fn = f"popsicle_gelato_soft_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_popsicle_gelato_squish_clip(6500 + i, 0.08), target_peak=0.87)
        pop_m["squish_soft"].append(fn)
    for i in range(4):
        fn = f"popsicle_rebound_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_popsicle_rebound_clip(6600 + i), target_peak=0.80)
        pop_m["rebound"].append(fn)
    for i in range(3):
        fn = f"popsicle_shard_drop_{i+1:02d}.wav"
        save_stereo_wav(AUDIO_DIR / fn, *generate_shard_drop_clip(6700 + i, kind="popsicle"), target_peak=0.75)
        pop_m["shard_drop"].append(fn)

    # Shared recoat chime
    save_stereo_wav(AUDIO_DIR / "recoat_glaze.wav", *generate_recoat_glaze_clip(), target_peak=0.80)

    (AUDIO_DIR / "audio_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    n_files = len(list(AUDIO_DIR.glob("*.wav")))
    print(f"Generated {n_files} ultra-satisfying 44.1kHz binaural ASMR WAV clips across 6 distinct works!")


if __name__ == "__main__":
    build_all_audio()
