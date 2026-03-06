# Porter Robinson MIDI Generator

A Python tool that generates full-song MIDI files inspired by Porter Robinson's signature sound — lush extended chords, shimmering arpeggios, and emotionally-driven melodies.

## What It Does

Generates a complete 84-bar song structure (~2 min 38 s at 128 BPM) with five instrument tracks across nine sections:

```
intro → verse → pre_build → build → chorus → breakdown → build2 → chorus2 → outro
```

### Tracks

| Track | Description | MIDI Channel |
|-------|-------------|:------------:|
| **Melody** | Weighted random-walk lead line with chord-tone affinity on strong beats | 1 |
| **Pads** | Lush sustained chord voicings (maj7, maj9, add9, sus2, m7, m9, etc.) | 2 |
| **Bass** | Root-note bass line with density that follows section energy | 3 |
| **Arp** | Ascending chord-tone arpeggio shifted up an octave for shimmer | 4 |
| **Counter** | Diatonic harmony line shadowing the melody in chorus sections | 5 |

### Moods

Each mood selects a scale and set of chord progressions inspired by specific Porter Robinson tracks:

- **dreamy** — Major key, floating (Something Comforting / Shelter)
- **euphoric** — Major key, bright and anthemic (Cheerleader / Years of War)
- **melancholic** — Minor key, deep and emotional (Sad Machine / Divinity)
- **triumphant** — Major key, powerful (Fellow Feeling)

## Installation

**No external dependencies required** — the MIDI writer is built from scratch using only the Python standard library.

```bash
# Python 3.8+ is all you need
git clone https://github.com/devinfloyd1/porter-midi-generator.git
cd porter-midi-generator
python main.py
```

## Usage

Run the generator and follow the interactive prompts:

```
$ python main.py

  ╔═══════════════════════════════════════════╗
  ║   🎹  Porter Robinson MIDI Generator      ║
  ╚═══════════════════════════════════════════╝

  Keys  : C · C# · D · D# · E · F · F# · G · G# · A · A# · B
  Key   [C]      : D

  Moods : dreamy · euphoric · melancholic · triumphant
  Mood  [dreamy]  : melancholic

  BPM   [128]     : 140
```

### Output

All files are written to the `output/` directory:

```
output/D_melancholic_combined.mid   ← all 5 tracks in one Type-1 MIDI file
output/D_melancholic_melody.mid
output/D_melancholic_pads.mid
output/D_melancholic_bass.mid
output/D_melancholic_arp.mid
output/D_melancholic_counter.mid
```

### DAW Import

Import the **combined** `.mid` file into FL Studio (or any DAW that supports Type-1 MIDI) and each track will appear on its own channel, ready for sound design.

## How It Works

### Song Structure

Each section has an energy level (0.0–1.0) that controls dynamics, note density, and register:

```
Section       Bars   Energy   Active Layers
──────────────────────────────────────────────────
intro          8     ██░░░░   pads + bass
verse          8     ████░░   pads + bass + melody
pre_build      4     ██████░  pads + bass + melody + arp
build          8     ████████ pads + bass + melody + arp
chorus        16     ████████ pads + bass + melody + arp + counter
breakdown      8     ██░░░░░  pads + melody
build2         8     ████████ pads + bass + melody + arp
chorus2       16     ████████ pads + bass + melody + arp + counter
outro          8     █░░░░░░  pads + melody
```

### Harmonic Engine

- Chord progressions use extended voicings (maj9, add9, 7sus4, m9) for that lush, wide-open Porter Robinson sound
- Build sections share the same progression as the chorus they lead into for seamless harmonic transitions
- Verse/intro/outro share a base progression for cohesion

### Melody Generation

The melody uses a weighted random walk where:
- Stepwise motion (1–2 semitones) is strongly favored
- Chord tones are preferred on strong beats (1 and 3)
- Large leaps are penalized
- Register climbs with energy — low sections stay in A3–C5, high-energy sections reach E4–B5

## Project Structure

```
main.py         Entry point and interactive CLI
config.py       Constants: scales, moods, section templates, MIDI channels
theory.py       Music theory engine: scales, chord voicings, progressions
structure.py    Song timeline builder: sections → chord slot timeline
generators.py   Five instrument generators (pads, bass, melody, arp, counter)
writer.py       Pure-Python MIDI file writer (Type-0 and Type-1)
```

## License

MIT
