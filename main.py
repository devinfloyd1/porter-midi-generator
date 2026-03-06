#!/usr/bin/env python3
"""
Porter Robinson-style Full Song MIDI Generator
──────────────────────────────────────────────
Generates a complete song with 9 sections and 5 instrument tracks.

Song structure (84 bars ≈ 2 min 38 s at 128 BPM):
  intro → verse → pre_build → build → chorus →
  breakdown → build2 → chorus2 → outro

Tracks:
  melody   — lead melody (channel 1)
  pads     — lush chord pads (channel 2)
  bass     — root bass line (channel 3)
  arp      — shimmer arpeggio (channel 4)
  counter  — harmony counter-melody in choruses (channel 5)

Outputs:
  output/<key>_<mood>_combined.mid  — all tracks in one Type-1 file
  output/<key>_<mood>_melody.mid
  output/<key>_<mood>_pads.mid
  output/<key>_<mood>_bass.mid
  output/<key>_<mood>_arp.mid
  output/<key>_<mood>_counter.mid

Usage:
  python main.py
"""
import os
import sys

from config     import MOOD_TO_SCALE, DEFAULT_BPM, NOTE_NAMES, NOTE_ALIASES, SECTION_TEMPLATES
from theory     import note_name_to_midi, get_scale_notes
from structure  import build_song_timeline
from generators import generate_all_tracks
from writer     import write_combined_midi, write_separate_midis

MOODS = list(MOOD_TO_SCALE.keys())


def _normalize_key(raw: str) -> str:
    s = raw.strip()
    if not s:
        return 'C'
    s = s[0].upper() + s[1:]
    return NOTE_ALIASES.get(s, s)


def _prompt(label: str, default: str) -> str:
    try:
        val = input(label).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        sys.exit(0)
    return val if val else default


def main():
    print()
    print("  ╔═══════════════════════════════════════════╗")
    print("  ║   🎹  Porter Robinson MIDI Generator      ║")
    print("  ╚═══════════════════════════════════════════╝")
    print()

    # ── Key ──────────────────────────────────────────────────────────────────
    print(f"  Keys  : {' · '.join(NOTE_NAMES)}")
    raw_key = _prompt("  Key   [C]      : ", 'C')
    key     = _normalize_key(raw_key)
    if key not in NOTE_NAMES:
        print(f"  ⚠  '{raw_key}' not recognised — defaulting to C")
        key = 'C'

    # ── Mood ─────────────────────────────────────────────────────────────────
    print()
    print(f"  Moods : {' · '.join(MOODS)}")
    mood = _prompt("  Mood  [dreamy]  : ", 'dreamy').lower()
    if mood not in MOODS:
        print(f"  ⚠  '{mood}' not recognised — defaulting to dreamy")
        mood = 'dreamy'

    # ── BPM ──────────────────────────────────────────────────────────────────
    print()
    bpm_str = _prompt(f"  BPM   [{DEFAULT_BPM}]     : ", str(DEFAULT_BPM))
    try:
        bpm = max(60, min(200, int(bpm_str)))
    except ValueError:
        bpm = DEFAULT_BPM

    # ── Build ─────────────────────────────────────────────────────────────────
    mode      = MOOD_TO_SCALE[mood]
    root_midi = note_name_to_midi(key, octave=4)
    scale_nts = get_scale_notes(root_midi, mode)

    print()
    print(f"  🎵  {key} {mode}  ·  {mood}  ·  {bpm} BPM")
    print()
    print("  Building song structure ...")
    timeline = build_song_timeline(root_midi, mood)

    print("  Generating tracks:")
    tracks = generate_all_tracks(timeline, root_midi, scale_nts, mode)

    # ── Write ─────────────────────────────────────────────────────────────────
    os.makedirs('output', exist_ok=True)
    prefix        = f"{key}_{mood}"
    combined_path = os.path.join('output', f"{prefix}_combined.mid")

    write_combined_midi(tracks, bpm, combined_path)

    print()
    print("  Writing separate tracks:")
    write_separate_midis(tracks, bpm, 'output', prefix)

    # ── Summary ───────────────────────────────────────────────────────────────
    total_bars = sum(s['bars'] for s in SECTION_TEMPLATES)
    seconds    = round(total_bars * 4 / bpm * 60)
    mm, ss     = divmod(seconds, 60)

    total_notes = sum(len(v) for v in tracks.values())

    print()
    print(f"  ✅  Combined MIDI  →  {combined_path}")
    print(f"      {total_bars} bars · {mm}m {ss:02d}s · {total_notes} notes generated")
    print()
    print("  📋  Song structure:")
    print("  " + "─" * 50)
    bar = 1
    for s in SECTION_TEMPLATES:
        end   = bar + s['bars'] - 1
        filled = int(s['energy'] * 12)
        bar_viz = "█" * filled + "░" * (12 - filled)
        layers_str = " + ".join(s['layers'])
        print(f"  {s['name']:12s}  {bar:2d}–{end:2d}  {bar_viz}  {layers_str}")
        bar += s['bars']
    print("  " + "─" * 50)
    print()
    print("  FL Studio tip: import the combined MIDI and assign each")
    print("  track to its own instrument channel for full mix control.")
    print()


if __name__ == '__main__':
    main()
