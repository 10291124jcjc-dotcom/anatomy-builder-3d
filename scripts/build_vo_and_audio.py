#!/usr/bin/env python3
"""Anatomy Builder 3D — Stage 2 VO-First Audio, Mechanical SFX, Tech BGM & Subtitles Builder.

Reads `beats` from `project_manifest.json` and generates:
  - `build/beat_timing.json`  : Exact millisecond beat clock driving the 3D Three.js stage
  - `build/audio_master.wav`  : Crisp fast narrator + Lego snap/pop/ding/warn/whoosh SFX + ducked tech BGM (-14 LUFS)
  - `build/subtitles.ass`     : Clean lower-third white-bold black-stroke 1080x1920 subtitles
  - `build/qa_vo_preview.mp3` : Full listening QA audio track

Supports free `edge-tts` (with 6-attempt retry + per-beat WAV cache) OR custom `--vo-dir` audio!

Usage:
  python scripts/build_vo_and_audio.py project_manifest.json
  python scripts/build_vo_and_audio.py project_manifest.json --vo-dir audio/custom_vo
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfilt

SR = 48000


def trim_silence(samples: np.ndarray, thresh_db: float = -36.0, pad_ms: float = 28.0) -> np.ndarray:
    fl = int(SR * 0.01)
    nf = len(samples) // fl
    if nf < 2:
        return samples
    rms = np.sqrt(np.mean(samples[: nf * fl].reshape(nf, fl) ** 2, axis=1) + 1e-12)
    act = np.where(rms > 10.0 ** (thresh_db / 20.0))[0]
    if len(act) == 0:
        return samples
    pad = int(SR * pad_ms / 1000.0)
    out = samples[max(0, act[0] * fl - pad) : min(len(samples), (act[-1] + 1) * fl + pad)].copy()
    fd = min(int(SR * 0.006), len(out) // 4)
    if fd > 1:
        r = np.linspace(0.0, 1.0, fd)
        out[:fd] *= r
        out[-fd:] *= r[::-1]
    return out


def decode_mono(src: Path, tmp_wav: Path) -> np.ndarray:
    proc = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(tmp_wav)],
        capture_output=True,
    )
    if proc.returncode != 0 or not tmp_wav.exists() or tmp_wav.stat().st_size < 4000:
        raise RuntimeError(f"FFmpeg decode failed for {src}")
    _, d = wavfile.read(str(tmp_wav))
    sig = trim_silence(d.astype(np.float64) / 32767.0)
    rms = float(np.sqrt(np.mean(sig ** 2) + 1e-12))
    return np.clip(sig * (0.165 / max(rms, 1e-5)), -0.92, 0.92)


async def tts_line(text: str, voice: str, rate: str, pitch: str, cache_dir: Path, stem: str, vo_dir: Path | None) -> np.ndarray:
    cache_dir.mkdir(parents=True, exist_ok=True)
    wav = cache_dir / f"{stem}.wav"

    if vo_dir and vo_dir.exists():
        for ext in (".wav", ".mp3", ".m4a", ".flac"):
            cand = vo_dir / f"{stem}{ext}"
            if cand.exists():
                return decode_mono(cand, wav)

    if not wav.exists() or wav.stat().st_size < 4000:
        import edge_tts
        mp3 = cache_dir / f"{stem}.mp3"
        for attempt in range(6):
            try:
                if mp3.exists():
                    mp3.unlink()
                comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
                await comm.save(str(mp3))
                if mp3.exists() and mp3.stat().st_size > 1000:
                    proc = subprocess.run(
                        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(wav)],
                        capture_output=True,
                    )
                    if proc.returncode == 0 and wav.exists() and wav.stat().st_size > 4000:
                        await asyncio.sleep(0.35)
                        break
            except Exception:
                pass
            await asyncio.sleep(0.8 * (attempt + 1))
        if not wav.exists() or wav.stat().st_size < 4000:
            raise RuntimeError(f"TTS failed for {stem}: {text}")

    _, d = wavfile.read(str(wav))
    sig = trim_silence(d.astype(np.float64) / 32767.0)
    rms = float(np.sqrt(np.mean(sig ** 2) + 1e-12))
    return np.clip(sig * (0.165 / max(rms, 1e-5)), -0.92, 0.92)


def synth_sfx(kind: str) -> np.ndarray:
    rng = np.random.default_rng(42)
    if kind == "snap":
        dur = 0.14
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        return (np.sin(2 * np.pi * (1400 * np.exp(-t * 45) + 280) * t) * np.exp(-t * 42) + np.sin(2 * np.pi * 520 * t) * np.exp(-t * 28) * 0.6) * 0.28
    if kind == "pop":
        dur = 0.18
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        f = 340 + 520 * (1.0 - np.exp(-t * 35))
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 22) * 0.28
    if kind == "ding":
        dur = 0.45
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        return (0.7 * np.sin(2 * np.pi * 1046.5 * t) * np.exp(-t * 7.5) + 0.3 * np.sin(2 * np.pi * 1567.98 * t) * np.exp(-t * 10)) * 0.22
    if kind == "warn":
        dur = 0.22
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        f = 360 * np.exp(-t * 3.5)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14) * 0.24
    if kind == "whoosh":
        dur = 0.35
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        sos = butter(2, [450.0, 2600.0], btype="band", fs=SR, output="sos")
        return sosfilt(sos, rng.standard_normal(len(t))) * (np.sin(np.pi * t / dur) ** 1.4) * 0.22
    dur = 0.9
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    return (
        0.5 * np.sin(2 * np.pi * 523.25 * t) * np.exp(-t * 3.2)
        + 0.4 * np.sin(2 * np.pi * 659.25 * t) * np.exp(-t * 3.6)
        + 0.4 * np.sin(2 * np.pi * 783.99 * t) * np.exp(-t * 4.0)
        + 0.3 * np.sin(2 * np.pi * 1046.5 * t) * np.exp(-t * 4.8)
    ) * 0.22


def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def synth_clean_tech_bgm(duration_sec: float) -> np.ndarray:
    n = int(round(duration_sec * SR))
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    beat = 60.0 / 112.0
    bar = beat * 4.0
    chords = [(48, [60, 64, 67, 71]), (45, [57, 60, 64, 69]), (53, [60, 65, 69, 72]), (55, [59, 62, 67, 71])]
    for b in range(int(np.ceil(duration_sec / bar)) + 1):
        t0 = b * bar
        if t0 >= duration_sec - 0.1:
            break
        bass, notes = chords[b % len(chords)]
        seq = [notes[0], notes[1], notes[2], notes[1], notes[3], notes[2], notes[1], notes[2]]
        for step, m in enumerate(seq):
            ts = t0 + step * (beat * 0.5)
            if ts >= duration_sec - 0.1:
                break
            dur = 0.65
            tn = np.linspace(0, dur, int(SR * dur), endpoint=False)
            f = midi_to_hz(m)
            plk = (0.72 * np.sin(2 * np.pi * f * tn) * np.exp(-tn * 5.2) + 0.22 * np.sin(2 * np.pi * 2 * f * tn) * np.exp(-tn * 9.0)) * (1.0 - np.exp(-tn * 280.0))
            i0 = int(ts * SR)
            i1 = min(n, i0 + len(plk))
            vel = 0.13 if step % 2 == 0 else 0.085
            pan = 0.35 if step % 2 == 0 else 0.65
            left[i0:i1] += plk[: i1 - i0] * vel * (1.0 - pan)
            right[i0:i1] += plk[: i1 - i0] * vel * pan
        for bo in (0.0, 2.0):
            ts = t0 + bo * beat
            if ts >= duration_sec - 0.1:
                break
            dur = 0.9
            tn = np.linspace(0, dur, int(SR * dur), endpoint=False)
            bs = np.sin(2 * np.pi * midi_to_hz(bass) * tn) * np.exp(-tn * 3.0) * (1.0 - np.exp(-tn * 160.0)) * 0.14
            i0 = int(ts * SR)
            i1 = min(n, i0 + len(bs))
            left[i0:i1] += bs[: i1 - i0]
            right[i0:i1] += bs[: i1 - i0]

    sos_lp = butter(3, 5500.0, btype="low", fs=SR, output="sos")
    st = np.stack([sosfilt(sos_lp, left), sosfilt(sos_lp, right)], axis=1)
    rms = float(np.sqrt(np.mean(st ** 2) + 1e-12))
    if rms > 1e-6:
        st *= 0.085 / rms
    fin = min(int(0.4 * SR), n // 4)
    fout = min(int(1.4 * SR), n // 4)
    st[:fin] *= np.linspace(0, 1, fin)[:, None]
    st[-fout:] *= np.linspace(1, 0, fout)[:, None]
    return np.clip(st, -0.9, 0.9)


def fmt_ass(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - math.floor(sec)) * 100))
    if cs >= 100:
        cs = 0
        s += 1
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


async def build_all(manifest_path: Path, vo_dir: Path | None) -> None:
    base_dir = manifest_path.parent
    build_dir = base_dir / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    aud_cfg = manifest.get("audio", {})
    voice = aud_cfg.get("voice", "zh-CN-XiaoxiaoNeural")
    rate = aud_cfg.get("rate", "+18%")
    pitch = aud_cfg.get("pitch", "+2Hz")
    target_lufs = float(aud_cfg.get("target_lufs", -14.0))
    beats = manifest.get("beats", [])

    lead_in = 0.25
    gap = 0.16
    tail = 1.15
    chunks = [np.zeros(int(lead_in * SR), dtype=np.float64)]
    cur_t = lead_in
    plan = []
    cache_dir = build_dir / "vo_cache"

    for idx, b in enumerate(beats):
        sig = await tts_line(b["text"], voice, rate, pitch, cache_dir, b["id"], vo_dir)
        dur = len(sig) / float(SR)
        t0 = cur_t
        t1 = t0 + dur
        extra_gap = float(b.get("pause_after", 0.28 if b.get("sfx") == "ding" else gap))
        if idx == len(beats) - 1:
            extra_gap = tail
        chunks.append(sig)
        chunks.append(np.zeros(int(extra_gap * SR), dtype=np.float64))
        plan.append({**b, "start_sec": round(t0, 3), "end_sec": round(t1, 3), "dur_sec": round(dur, 3), "slot_end_sec": round(t1 + extra_gap, 3)})
        cur_t = t1 + extra_gap
        print(f"  [{b['id']}] {t0:5.2f}s - {t1:5.2f}s ({dur:.2f}s) | {b['text']}")

    vo_mono = np.concatenate(chunks)
    total_dur = len(vo_mono) / float(SR)
    wavfile.write(str(build_dir / "vo_master.wav"), SR, (np.clip(vo_mono, -0.95, 0.95) * 32767).astype(np.int16))
    (build_dir / "beat_timing.json").write_text(json.dumps({"total_duration_sec": round(total_dur, 3), "beats": plan}, ensure_ascii=False, indent=2), encoding="utf-8")

    n = len(vo_mono)
    vo_st = np.stack([vo_mono, vo_mono], axis=1)
    sfx_st = np.zeros((n, 2), dtype=np.float64)
    for b in plan:
        sfx = synth_sfx(b.get("sfx", "snap"))
        i0 = int(max(0, (b["start_sec"] - 0.04) * SR))
        i1 = min(n, i0 + len(sfx))
        sfx_st[i0:i1, 0] += sfx[: i1 - i0]
        sfx_st[i0:i1, 1] += sfx[: i1 - i0]

    bgm = synth_clean_tech_bgm(total_dur + 0.1)[:n]
    env = uniform_filter1d(np.abs(vo_mono), size=int(SR * 0.05))
    act = uniform_filter1d(np.clip((env - 0.01) / 0.04, 0, 1), size=int(SR * 0.18))
    bgm_duck = bgm * (0.90 * (1 - act) + 0.34 * act)[:, None]

    mix = vo_st * 1.0 + sfx_st * 0.85 + bgm_duck * 0.88
    peak = float(np.max(np.abs(mix)))
    if peak > 0.92:
        mix = mix * (0.92 / peak)
    raw_mix = build_dir / "mix_raw.wav"
    wavfile.write(str(raw_mix), SR, (mix * 32767).astype(np.int16))
    master_wav = build_dir / "audio_master.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw_mix), "-af", f"loudnorm=I={target_lufs:.1f}:TP=-1.0:LRA=3.0:linear=false", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(master_wav)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(master_wav), "-c:a", "libmp3lame", "-b:a", "128k", str(build_dir / "qa_vo_preview.mp3")],
        check=True,
    )

    ass_lines = [
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Sub,Microsoft YaHei,54,&H00FFFFFF,&H000000FF,&H00121820,&H80000000,-1,0,0,0,100,100,2,0,1,4.8,1.5,2,55,55,490,1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for b in plan:
        subs = b.get("subs") or [b["text"]]
        t0, t1 = b["start_sec"], b["end_sec"]
        if len(subs) == 1:
            ass_lines.append(f"Dialogue: 1,{fmt_ass(t0)},{fmt_ass(t1 + 0.08)},Sub,,0,0,0,,{subs[0]}")
        else:
            mid = t0 + (t1 - t0) * 0.50
            ass_lines.append(f"Dialogue: 1,{fmt_ass(t0)},{fmt_ass(mid)},Sub,,0,0,0,,{subs[0]}")
            ass_lines.append(f"Dialogue: 1,{fmt_ass(mid + 0.02)},{fmt_ass(t1 + 0.08)},Sub,,0,0,0,,{subs[1]}")
    (build_dir / "subtitles.ass").write_text("\n".join(ass_lines) + "\n", encoding="utf-8-sig")
    print(f"\n=== VO-FIRST MASTER READY: {total_dur:.2f}s ({len(plan)} beats) -> {master_wav} ===")


def main() -> int:
    ap = argparse.ArgumentParser(description="Anatomy Builder 3D — Stage 2 VO, SFX, BGM & Subtitles Builder")
    ap.add_argument("manifest", type=Path, help="Path to project_manifest.json")
    ap.add_argument("--vo-dir", type=Path, default=None, help="Optional folder with custom B01.wav..B14.wav overrides")
    args = ap.parse_args()
    asyncio.run(build_all(args.manifest.resolve(), args.vo_dir))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
