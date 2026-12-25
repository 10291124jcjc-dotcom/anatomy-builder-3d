#!/usr/bin/env python3
"""Anatomy Builder 3D — Stage 3/4 Playwright + Three.js 1080x1920 30fps Pure-Code Renderer.

Serves the project directory + skill's `web/` assets over a local loopback HTTP server,
launches system Chrome/Edge via Playwright with WebGL enabled, and supports:
  - `--preview`: Snaps 10 key beats into `build/qa_stage_preview.jpg` in ~4 seconds!
  - Full render: Pipes deterministic 30fps 1080x1920 frames straight into FFmpeg H.264,
                 burns `build/subtitles.ass`, muxes `build/audio_master.wav`, measures EBU R128
                 loudness, and outputs a 20-panel QA contact sheet!

Usage:
  python scripts/render_3d_video.py project_manifest.json --preview
  python scripts/render_3d_video.py project_manifest.json -o output/final_1080p.mp4
"""

from __future__ import annotations

import argparse
import http.server
import json
import re
import shutil
import socketserver
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import cv2
import numpy as np
from playwright.sync_api import sync_playwright

SKILL_ROOT = Path(__file__).resolve().parent.parent


def make_handler(project_dir: Path, manifest_rel: str, web_dir: Path):
    class DualRootHandler(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path: str) -> str:
            clean = path.split("?", 1)[0].split("#", 1)[0]
            if clean == "/manifest.json":
                return str((project_dir / manifest_rel).resolve())
            if clean.startswith("/build/"):
                return str((project_dir / clean.lstrip("/")).resolve())
            if clean.startswith("/web/"):
                cand = (project_dir / clean.lstrip("/")).resolve()
                if cand.exists():
                    return str(cand)
                return str((web_dir / clean[len("/web/"):]).resolve())
            return str((web_dir / clean.lstrip("/")).resolve())

        def log_message(self, format, *args):
            pass

    return DualRootHandler


def start_server(project_dir: Path, manifest_rel: str, web_dir: Path) -> tuple[socketserver.TCPServer, int]:
    httpd = socketserver.TCPServer(("127.0.0.1", 0), make_handler(project_dir, manifest_rel, web_dir))
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def build_qa_sheet(video_path: Path, out_jpg: Path, total_dur: float) -> None:
    interval = max(2.0, total_dur / 20.0)
    fps_val = 1.0 / interval
    with tempfile.TemporaryDirectory(prefix="anat_qa_") as td:
        td_p = Path(td)
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_path), "-vf", f"fps={fps_val:.5f},scale=270:480", "-q:v", "2", str(td_p / "f_%03d.jpg")],
            check=True,
        )
        frames = sorted(td_p.glob("f_*.jpg"))[:20]
        if not frames:
            return
        cols = 5
        rows = (len(frames) + cols - 1) // cols
        tw, th = 270, 480
        canvas = np.zeros((rows * th, cols * tw, 3), dtype=np.uint8)
        for i, f in enumerate(frames):
            im = cv2.resize(cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_COLOR), (tw, th))
            sec = int(round(i * interval))
            cv2.rectangle(im, (0, 0), (88, 24), (0, 0, 0), -1)
            cv2.putText(im, f"{sec//60:02d}:{sec%60:02d}", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (0, 255, 255), 2)
            r, c = divmod(i, cols)
            canvas[r * th : (r + 1) * th, c * tw : (c + 1) * tw] = im
        ok, b = cv2.imencode(".jpg", canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
        if ok:
            out_jpg.write_bytes(b.tobytes())


def measure_ebur128(path: Path) -> dict[str, float]:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True)
    out = {}
    m_i = re.search(r"I:\s*(-?[0-9.]+)\s*LUFS", p.stderr)
    m_lra = re.search(r"LRA:\s*(-?[0-9.]+)\s*LU", p.stderr)
    if m_i:
        out["I"] = float(m_i.group(1))
    if m_lra:
        out["LRA"] = float(m_lra.group(1))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Anatomy Builder 3D — 1080x1920 30fps Pure-Code Renderer")
    ap.add_argument("manifest", type=Path, help="Path to project_manifest.json")
    ap.add_argument("-o", "--output", type=Path, default=None, help="Output 1080x1920 MP4 path")
    ap.add_argument("--preview", action="store_true", help="Render 10 keyframe contact sheet only (~4s)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--stage-html", type=str, default="stage_template.html", help="HTML stage filename inside web/")
    args = ap.parse_args()

    mpath = args.manifest.resolve()
    project_dir = mpath.parent
    build_dir = project_dir / "build"
    web_dir = SKILL_ROOT / "web"

    if not (web_dir / "node_modules" / "three").exists():
        raise FileNotFoundError(f"Missing Three.js offline bundle! Run: cd \"{web_dir}\" && npm install three@0.170.0")

    timing = json.loads((build_dir / "beat_timing.json").read_text(encoding="utf-8"))
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    total_dur = float(timing["total_duration_sec"])
    beats = timing["beats"]

    httpd, port = start_server(project_dir, mpath.name, web_dir)
    url = f"http://127.0.0.1:{port}/web/{args.stage_html}"
    print(f"Serving 3D anatomy stage at {url} (total_dur={total_dur:.2f}s)")

    try:
        with sync_playwright() as p:
            launch_args = ["--use-gl=angle", "--enable-webgl", "--ignore-gpu-blocklist"]
            browser = None
            for ch in ("chrome", "msedge", None):
                try:
                    kw = {"headless": True, "args": launch_args}
                    if ch:
                        kw["channel"] = ch
                    browser = p.chromium.launch(**kw)
                    print(f"Launched browser cleanly (channel={ch or 'bundled'})")
                    break
                except Exception:
                    continue
            if browser is None:
                raise RuntimeError("No Chrome/Edge/Chromium browser found for Playwright!")

            page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page.on("pageerror", lambda e: print("PAGEERROR:", e))
            page.goto(url, wait_until="networkidle")
            page.wait_for_function("() => window.__READY__ === true", timeout=30000)

            if args.preview:
                sample_ids = manifest.get("preview_beats") or [b["id"] for b in beats[:10]]
                tw, th = 270, 480
                cols = 5
                rows = (len(sample_ids) + cols - 1) // cols
                canvas = np.zeros((rows * th, cols * tw, 3), dtype=np.uint8)
                for idx, bid in enumerate(sample_ids):
                    b = next((x for x in beats if x["id"] == bid), beats[min(idx, len(beats) - 1)])
                    ts = float(b["start_sec"]) + min(2.4, float(b["dur_sec"]) * 0.65)
                    page.evaluate(f"window.setTime({ts:.4f})")
                    jpg = page.screenshot(type="jpeg", quality=88)
                    im = cv2.resize(cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR), (tw, th))
                    cv2.rectangle(im, (0, 0), (140, 26), (0, 0, 0), -1)
                    cv2.putText(im, f"{bid} {ts:.1f}s", (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (0, 255, 255), 2)
                    r, c = divmod(idx, cols)
                    canvas[r * th : (r + 1) * th, c * tw : (c + 1) * tw] = im
                out_prev = build_dir / "qa_stage_preview.jpg"
                ok, buf = cv2.imencode(".jpg", canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
                if ok:
                    out_prev.write_bytes(buf.tobytes())
                print(f"Wrote 3D stage preview ({len(sample_ids)} frames) -> {out_prev}")
                browser.close()
                return 0

            out_mp4 = (args.output or (project_dir / "output" / "final_1080p.mp4")).resolve()
            out_mp4.parent.mkdir(parents=True, exist_ok=True)
            fps = args.fps
            total_frames = int(round(total_dur * fps))
            t_start = time.time()

            with tempfile.TemporaryDirectory(prefix="anat_ren_") as td:
                tmp = Path(td)
                raw_mp4 = tmp / "video_silent.mp4"
                ff = subprocess.Popen(
                    [
                        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
                        "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(fps),
                        str(raw_mp4),
                    ],
                    stdin=subprocess.PIPE,
                )
                assert ff.stdin is not None
                for fidx in range(total_frames):
                    ts = fidx / float(fps)
                    page.evaluate(f"window.setTime({ts:.5f})")
                    ff.stdin.write(page.screenshot(type="jpeg", quality=92))
                    if (fidx + 1) % 150 == 0 or fidx == total_frames - 1:
                        el = time.time() - t_start
                        print(f"  Rendered {fidx+1}/{total_frames} frames ({(fidx+1)/el:.1f} fps, {el:.1f}s elapsed)", flush=True)
                ff.stdin.close()
                if ff.wait() != 0:
                    raise RuntimeError("FFmpeg frame pipe failed!")

                ascii_ass = tmp / "subs.ass"
                ascii_ass.write_text((build_dir / "subtitles.ass").read_text(encoding="utf-8-sig"), encoding="utf-8-sig")
                ass_esc = ascii_ass.as_posix().replace(":", r"\:")
                tmp_final = tmp / "final.mp4"
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(raw_mp4), "-i", str(build_dir / "audio_master.wav"),
                        "-vf", f"ass='{ass_esc}'",
                        "-map", "0:v:0", "-map", "1:a:0",
                        "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.1",
                        "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps),
                        "-c:a", "aac", "-profile:a", "aac_low", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                        "-movflags", "+faststart", "-shortest", str(tmp_final),
                    ],
                    check=True,
                )
                shutil.copyfile(tmp_final, out_mp4)

            browser.close()
            qa_jpg = out_mp4.with_name(out_mp4.stem + "_qa.jpg")
            build_qa_sheet(out_mp4, qa_jpg, total_dur)
            loud = measure_ebur128(out_mp4)
            mb = out_mp4.stat().st_size / (1024 * 1024)
            print(f"\n=== ANATOMY 3D MASTER COMPLETE ({mb:.2f} MB, {total_dur:.2f}s) ===")
            print(f"  Output MP4 : {out_mp4}")
            print(f"  Loudness   : I = {loud.get('I', 0.0):.1f} LUFS | LRA = {loud.get('LRA', 0.0):.1f} LU")
            print(f"  QA Sheet   : {qa_jpg}")
    finally:
        httpd.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
