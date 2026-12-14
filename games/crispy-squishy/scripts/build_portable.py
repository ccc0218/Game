"""
Portable Single-File HTML & Static Web Deploy Bundler for Digital Crispy Squishy Studio
(數位脆皮捏捏工坊 — 單檔分享版 & 免費網頁空間上傳包)

Produces:
  1. `share/數位脆皮捏捏工坊.html`
     -> ONE completely self-contained HTML file! Send directly via LINE / Discord / Email / Drive.
        Friends simply double-click it in Chrome / Edge / Safari (100% offline, zero install, zero CORS!).
  2. `share/web-deploy/index.html` & `share/crispy-squishy-netlify-drop.zip`
     -> Ready to drag-and-drop onto Netlify Drop (https://app.netlify.com/drop) or Cloudflare Pages
        to get an instant free permanent `https://` link for mobile & desktop friends!
"""

import base64
import io
import json
from pathlib import Path
import re
import subprocess
import wave
import zipfile

import numpy as np
from PIL import Image
from pygltflib import GLTF2
from scipy.signal import resample_poly

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
ASSETS_DIR = BASE_DIR / "assets"
SHARE_DIR = BASE_DIR / "share"
DEPLOY_DIR = SHARE_DIR / "web-deploy"
SHARE_DIR.mkdir(parents=True, exist_ok=True)
DEPLOY_DIR.mkdir(parents=True, exist_ok=True)


def bundle_js_with_esbuild() -> str:
    """Bundle Three.js + addons + audio-engine.js + app.js into one classic IIFE JS bundle."""
    esbuild_cmd = BASE_DIR / "node_modules" / ".bin" / "esbuild.cmd"
    # Tiny node build script so we can alias `three/addons/*` cleanly
    build_mjs = SHARE_DIR / "_esbuild_run.mjs"
    out_js = SHARE_DIR / "_bundle.js"

    build_mjs.write_text(
        """
import * as esbuild from "esbuild";
import path from "path";

const addonsPlugin = {
  name: "three-addons-alias",
  setup(build) {
    build.onResolve({ filter: /^three\\/addons\\// }, (args) => {
      const sub = args.path.replace(/^three\\/addons\\//, "");
      return {
        path: path.resolve("node_modules/three/examples/jsm", sub),
      };
    });
  },
};

await esbuild.build({
  entryPoints: ["web/app.js"],
  bundle: true,
  minify: true,
  format: "iife",
  target: ["es2020"],
  outfile: "share/_bundle.js",
  plugins: [addonsPlugin],
});
""",
        encoding="utf-8",
    )

    try:
        res = subprocess.run(
            ["node", str(build_mjs)],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            check=True,
        )
        js_code = out_js.read_text(encoding="utf-8")
    finally:
        if build_mjs.exists():
            build_mjs.unlink()
        if out_js.exists():
            out_js.unlink()

    print(f"[1/4] Bundled JS (Three.js + engine): {len(js_code) / 1024:.1f} KB")
    return js_code


def optimize_glb_bytes(glb_path: Path, max_tex_dim=512) -> bytes:
    """
    Shrink embedded raw PNG textures inside a GLB cleanly (albedo -> JPEG q88, normal -> optimized PNG)
    while keeping 100% of geometry, UVs, and material structure intact!
    """
    gltf = GLTF2().load(str(glb_path))
    orig_blob = bytes(gltf.binary_blob())

    # Identify which image indices are used as normalTextures (keep those as lossless PNG!)
    normal_img_indices = set()
    for mat in gltf.materials:
        if mat.normalTexture is not None and mat.normalTexture.index is not None:
            tex = gltf.textures[mat.normalTexture.index]
            if tex.source is not None:
                normal_img_indices.add(tex.source)

    # Map bufferView index -> image index
    bv_to_img = {}
    for img_idx, img in enumerate(gltf.images):
        if img.bufferView is not None:
            bv_to_img[img.bufferView] = img_idx

    new_chunks = []
    offset = 0
    for bv_idx, bv in enumerate(gltf.bufferViews):
        start = bv.byteOffset or 0
        raw = orig_blob[start : start + bv.byteLength]

        if bv_idx in bv_to_img:
            img_idx = bv_to_img[bv_idx]
            img_obj = gltf.images[img_idx]
            pil_img = Image.open(io.BytesIO(raw))
            if max(pil_img.size) > max_tex_dim:
                pil_img = pil_img.resize((max_tex_dim, max_tex_dim), Image.Resampling.LANCZOS)

            buf = io.BytesIO()
            if img_idx in normal_img_indices:
                pil_img.convert("RGB").save(buf, format="PNG", optimize=True)
                img_obj.mimeType = "image/png"
            else:
                pil_img.convert("RGB").save(buf, format="JPEG", quality=88, optimize=True)
                img_obj.mimeType = "image/jpeg"
            raw = buf.getvalue()

        # 4-byte glTF alignment
        pad = (4 - (len(raw) % 4)) % 4
        bv.byteOffset = offset
        bv.byteLength = len(raw)
        new_chunks.append(raw + (b"\x00" * pad))
        offset += len(raw) + pad

    new_blob = b"".join(new_chunks)
    gltf.buffers[0].byteLength = len(new_blob)
    gltf.set_binary_blob(new_blob)

    tmp_out = SHARE_DIR / f"_tmp_{glb_path.name}"
    gltf.save_binary(str(tmp_out))
    data = tmp_out.read_bytes()
    tmp_out.unlink()

    print(f"      Optimized {glb_path.name}: {glb_path.stat().st_size / 1024:.0f} KB -> {len(data) / 1024:.0f} KB")
    return data


def optimize_wav_bytes(wav_path: Path, target_sr=28000) -> bytes:
    """Resample 44.1kHz stereo WAV cleanly to 28kHz stereo (keeps crisp ASMR highs up to 14kHz, saves ~36%)."""
    with wave.open(str(wav_path), "rb") as wf:
        nch = wf.getnchannels()
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())

    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32767.0
    if nch == 2:
        arr = arr.reshape(-1, 2)
        # 44100 -> 28000 ratio = 280 / 441 = 40 / 63
        res_l = resample_poly(arr[:, 0], 40, 63)
        res_r = resample_poly(arr[:, 1], 40, 63)
        out = np.stack([res_l, res_r], axis=1)
    else:
        out = resample_poly(arr, 40, 63)

    pcm = np.clip(out * 32767.0, -32768, 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(nch)
        wf.setsampwidth(2)
        wf.setframerate(target_sr)
        wf.writeframes(pcm.tobytes())
    return buf.getvalue()


def optimize_concept_image_data_uri(img_path: Path, max_dim=640) -> str:
    pil = Image.open(img_path).convert("RGB")
    pil.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    pil.save(buf, format="JPEG", quality=80, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def build_portable_html():
    js_bundle = bundle_js_with_esbuild()
    css_code = (WEB_DIR / "styles.css").read_text(encoding="utf-8")
    html_src = (WEB_DIR / "index.html").read_text(encoding="utf-8")

    print("[2/4] Optimizing 3D GLB models (All 6 Works)...")
    cake_glb = optimize_glb_bytes(ASSETS_DIR / "models" / "strawberry_crispy_cake.glb", max_tex_dim=512)
    mac_glb = optimize_glb_bytes(ASSETS_DIR / "models" / "cream_macaron.glb", max_tex_dim=512)
    tan_glb = optimize_glb_bytes(ASSETS_DIR / "models" / "tanghulu.glb", max_tex_dim=512)
    don_glb = optimize_glb_bytes(ASSETS_DIR / "models" / "crispy_donut.glb", max_tex_dim=512)
    hon_glb = optimize_glb_bytes(ASSETS_DIR / "models" / "crispy_honeycomb.glb", max_tex_dim=512)
    pop_glb = optimize_glb_bytes(ASSETS_DIR / "models" / "crispy_popsicle.glb", max_tex_dim=512)
    cake_meta = json.loads((ASSETS_DIR / "models" / "cake_metadata.json").read_text(encoding="utf-8"))
    mac_meta = json.loads((ASSETS_DIR / "models" / "macaron_metadata.json").read_text(encoding="utf-8"))
    tan_meta = json.loads((ASSETS_DIR / "models" / "tanghulu_metadata.json").read_text(encoding="utf-8"))
    don_meta = json.loads((ASSETS_DIR / "models" / "donut_metadata.json").read_text(encoding="utf-8"))
    hon_meta = json.loads((ASSETS_DIR / "models" / "honeycomb_metadata.json").read_text(encoding="utf-8"))
    pop_meta = json.loads((ASSETS_DIR / "models" / "popsicle_metadata.json").read_text(encoding="utf-8"))

    print("[3/4] Optimizing 65 binaural ASMR WAV clips...")
    audio_manifest = json.loads((ASSETS_DIR / "audio" / "audio_manifest.json").read_text(encoding="utf-8"))
    audio_files_b64 = {}
    total_wav_raw = 0
    total_wav_opt = 0
    for wav_path in sorted((ASSETS_DIR / "audio").glob("*.wav")):
        total_wav_raw += wav_path.stat().st_size
        opt_bytes = optimize_wav_bytes(wav_path, target_sr=28000)
        total_wav_opt += len(opt_bytes)
        audio_files_b64[wav_path.name] = base64.b64encode(opt_bytes).decode("ascii")
    print(f"      Optimized 65 WAVs: {total_wav_raw / 1024:.0f} KB -> {total_wav_opt / 1024:.0f} KB")

    portable_payload = {
        "works": {
            "strawberry_cake": {
                "meta": cake_meta,
                "glbBase64": base64.b64encode(cake_glb).decode("ascii"),
            },
            "cream_macaron": {
                "meta": mac_meta,
                "glbBase64": base64.b64encode(mac_glb).decode("ascii"),
            },
            "tanghulu": {
                "meta": tan_meta,
                "glbBase64": base64.b64encode(tan_glb).decode("ascii"),
            },
            "crispy_donut": {
                "meta": don_meta,
                "glbBase64": base64.b64encode(don_glb).decode("ascii"),
            },
            "honeycomb": {
                "meta": hon_meta,
                "glbBase64": base64.b64encode(hon_glb).decode("ascii"),
            },
            "popsicle": {
                "meta": pop_meta,
                "glbBase64": base64.b64encode(pop_glb).decode("ascii"),
            },
        },
        "audioManifest": audio_manifest,
        "audioFiles": audio_files_b64,
    }

    print("[4/4] Embedding CSS, Concept Gallery & JS into standalone single HTML...")
    # Replace external stylesheet link with inline <style>
    html_out = re.sub(
        r'<link\s+rel="stylesheet"\s+href="[^"]*styles\.css"\s*/?>',
        lambda _: f"<style>\n{css_code}\n</style>",
        html_src,
    )
    # Remove back-to-hub link in standalone friend-share HTML so friends don't see a dead back arrow
    html_out = re.sub(r'<a[^>]*id="btn-back-hub"[^>]*>.*?</a>', "", html_out)
    # Remove importmap (everything is bundled into IIFE!)
    html_out = re.sub(r'<script\s+type="importmap">[\s\S]*?</script>', "", html_out)

    # Embed all Concept Gallery & Work Picker images as crisp base64 data URIs
    for img_path in sorted((ASSETS_DIR / "concepts").glob("*.jpg")):
        data_uri = optimize_concept_image_data_uri(img_path, max_dim=640)
        html_out = html_out.replace(f"../assets/concepts/{img_path.name}", data_uri)
        html_out = html_out.replace(f"/assets/concepts/{img_path.name}", data_uri)

    # Escape </script> safely inside payload/js just in case
    payload_json = json.dumps(portable_payload, separators=(",", ":")).replace("</script>", "<\\/script>")
    safe_js = js_bundle.replace("</script>", "<\\/script>")

    inline_scripts = (
        f"<script>window.__PORTABLE_BUNDLE__ = {payload_json};</script>\n"
        f"<script>{safe_js}</script>"
    )
    html_out = re.sub(
        r'<script\s+type="module"\s+src="[^"]*app\.js"\s*></script>',
        lambda _: inline_scripts,
        html_out,
    )

    standalone_path = SHARE_DIR / "數位脆皮捏捏工坊.html"
    standalone_path.write_text(html_out, encoding="utf-8")

    # Also write static deploy index.html & zip for instant Netlify Drop / Cloudflare Pages hosting!
    deploy_index = DEPLOY_DIR / "index.html"
    deploy_index.write_text(html_out, encoding="utf-8")

    zip_path = SHARE_DIR / "crispy-squishy-netlify-drop.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.write(deploy_index, arcname="index.html")

    print("=========================================")
    print(f"DONE! Single shareable file : {standalone_path} ({standalone_path.stat().st_size / (1024*1024):.2f} MB)")
    print(f"DONE! Netlify/CF deploy zip : {zip_path} ({zip_path.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    build_portable_html()
