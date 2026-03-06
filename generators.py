"""
Instrument generators — the musical brain.

Five generators produce note event dicts:
  { tick, pitch, velocity, duration, track }

Design philosophy:
  • Pads    — lush sustained chords; hit every bar at high energy
  • Bass    — root-note groove; density follows energy
  • Melody  — continuous weighted random walk; chord-tone affinity on strong beats;
              energy controls range (low/mid/high register) and density
  • Arp     — ascending arp of chord tones shifted up an octave for shimmer;
              16th notes in chorus, 8th notes in verse
  • Counter — diatonic harmony (3rd–9th below) shadowing the lead melody in chorus
"""
import random
from config import TICKS_PER_BEAT, TICKS_PER_BAR


# ─────────────────────────────────────────────────────────────────────────────
# Utilities
# ─────────────────────────────────────────────────────────────────────────────

def _vel(base: int, variance: int = 6) -> int:
    """Velocity with small human-feel variance, clamped 1–127."""
    return max(1, min(127, base + random.randint(-variance, variance)))


def _energy_vel(energy: float, track: str) -> int:
    """Map energy (0–1) → base MIDI velocity, per-track dynamic range."""
    ranges = {
        'pads':    (28, 92),
        'bass':    (38, 100),
        'melody':  (42, 110),
        'arp':     (25, 82),
        'counter': (20, 68),
    }
    lo, hi = ranges.get(track, (40, 90))
    return int(lo + energy * (hi - lo))


def _evt(tick, pitch, velocity, duration, track):
    return {
        'tick':     tick,
        'pitch':    max(0,  min(127, pitch)),
        'velocity': max(1,  min(127, velocity)),
        'duration': max(10, duration),
        'track':    track,
    }


# ─────────────────────────────────────────────────────────────────────────────
# PADS
# ─────────────────────────────────────────────────────────────────────────────

def gen_pads(timeline: list) -> list:
    """
    Sustained chord voicings.
    Low energy  → one soft hit per chord slot (whole sustain)
    High energy → chord hit every bar within the slot (more rhythmic attack)
    """
    notes = []

    for slot in timeline:
        if 'pads' not in slot['layers']:
            continue

        energy      = slot['energy']
        chord_notes = slot['chord']['notes']
        tick        = slot['tick']
        dur         = slot['duration']
        base_vel    = _energy_vel(energy, 'pads')

        if energy >= 0.75:
            # Hit chord on every bar for rhythmic drive
            bars = max(1, dur // TICKS_PER_BAR)
            for b in range(bars):
                t = tick + b * TICKS_PER_BAR
                v = _vel(base_vel, 8)
                for n in chord_notes:
                    notes.append(_evt(t, n, v, TICKS_PER_BAR - 35, 'pads'))
        else:
            # Single soft sustain
            v = _vel(base_vel, 4)
            for n in chord_notes:
                notes.append(_evt(tick, n, v, max(30, dur - 50), 'pads'))

    return notes


# ─────────────────────────────────────────────────────────────────────────────
# BASS
# ─────────────────────────────────────────────────────────────────────────────

def gen_bass(timeline: list) -> list:
    """
    Root-note bass line.
    Intro/outro  → whole notes (one per bar)
    Verse        → half notes
    Pre-build    → quarter notes
    Build/Chorus → 8th notes; occasional walk to 5th on beat 5 of each bar
    """
    notes = []

    for slot in timeline:
        if 'bass' not in slot['layers']:
            continue

        energy   = slot['energy']
        root_low = slot['chord']['root_low']
        tick     = slot['tick']
        dur      = slot['duration']
        base_vel = _energy_vel(energy, 'bass')

        # Rhythmic step length
        if energy >= 0.75:
            step = TICKS_PER_BEAT // 2          # 8th notes
        elif energy >= 0.50:
            step = TICKS_PER_BEAT               # quarter notes
        elif energy >= 0.28:
            step = TICKS_PER_BEAT * 2           # half notes
        else:
            step = TICKS_PER_BAR                # whole notes

        note_dur  = int(step * 0.82)
        t         = tick
        step_idx  = 0

        while t + step <= tick + dur:
            # Walk to the 5th on beat 5 of each 8th-note bar (gives groove)
            use_fifth = (
                energy >= 0.75
                and (step_idx % 8 == 4)
                and random.random() < 0.55
            )
            pitch = root_low + (7 if use_fifth else 0)
            notes.append(_evt(t, pitch, _vel(base_vel, 8), note_dur, 'bass'))
            t        += step
            step_idx += 1

    return notes


# ─────────────────────────────────────────────────────────────────────────────
# MELODY
# ─────────────────────────────────────────────────────────────────────────────

def gen_melody(timeline: list, scale_notes: list) -> list:
    """
    Lead melody via a continuous weighted random walk across the whole song.

    Pitch selection weights:
      +3.0  stepwise motion (±1–2 semitones)
      +2.5  chord tone on a strong beat (beats 1, 3)
      +1.2  chord tone on a weak beat
      +1.0  small leap (3rd)
      −0.3  large leap (>7th)
      boundary nudges keep the melody away from range extremes

    Energy controls:
      register  — melody climbs as energy rises
      density   — half notes → quarter notes → 8th notes
      rests     — probability falls as energy rises
    """
    notes = []

    # Seed current pitch in the lower-mid register
    full_range    = [n for n in scale_notes if 55 <= n <= 84]
    if not full_range:
        return []
    current_pitch = full_range[len(full_range) // 3]

    for slot in timeline:
        if 'melody' not in slot['layers']:
            continue

        energy = slot['energy']

        # Register and rhythmic density by energy
        if energy < 0.35:
            lo, hi = 57, 72;   step = TICKS_PER_BEAT * 2     # half notes, A3–C5
        elif energy < 0.55:
            lo, hi = 59, 76;   step = TICKS_PER_BEAT          # quarters,  B3–E5
        elif energy < 0.80:
            lo, hi = 62, 79;   step = TICKS_PER_BEAT          # quarters,  D4–G5
        else:
            lo, hi = 64, 83;   step = TICKS_PER_BEAT // 2     # 8ths,      E4–B5

        mel_notes   = [n for n in scale_notes if lo <= n <= hi]
        if not mel_notes:
            continue

        chord_class = set(n % 12 for n in slot['chord']['notes'])
        note_dur    = int(step * 0.88)
        rest_prob   = max(0.0, 0.32 - energy * 0.30)   # rests thin out at high energy

        # Snap current_pitch into this section's range
        current_pitch = min(mel_notes, key=lambda n: abs(n - current_pitch))

        t     = slot['tick']
        end_t = t + slot['duration']

        while t + step <= end_t:
            # Rest?
            if random.random() < rest_prob:
                t += step
                continue

            beat_pos  = ((t - slot['section_start_tick']) // TICKS_PER_BEAT) % 4
            is_strong = beat_pos in (0, 2)

            # Build weight vector
            weights = []
            for n in mel_notes:
                w = 1.0
                d = abs(n - current_pitch)

                if   d == 0:   w += 0.4
                elif d <= 2:   w += 3.0    # stepwise
                elif d <= 4:   w += 1.2    # 3rd leap
                elif d <= 7:   w += 0.5    # 5th leap
                else:          w -= 0.3    # large leap: penalise

                if n % 12 in chord_class:
                    w += 2.5 if is_strong else 1.2

                # Boundary nudges
                if n <= mel_notes[1]  and n < current_pitch: w -= 0.6
                if n >= mel_notes[-2] and n > current_pitch: w -= 0.6

                weights.append(max(0.05, w))

            chosen    = random.choices(mel_notes, weights=weights)[0]
            base_vel  = _energy_vel(energy, 'melody')
            notes.append(_evt(t, chosen, _vel(base_vel, 8), note_dur, 'melody'))
            current_pitch = chosen
            t += step

    return notes


# ─────────────────────────────────────────────────────────────────────────────
# ARP
# ─────────────────────────────────────────────────────────────────────────────

def gen_arp(timeline: list) -> list:
    """
    Ascending arpeggio from chord tones, shifted an octave up for shimmer.
    The sequence is extended with the top two notes again one octave higher
    for that classic Porter Robinson sparkle.

    Speed: 16th notes (energy ≥ 0.70) or 8th notes (below).
    Accents on every 4th note (quarter-note pulse).
    """
    notes = []

    for slot in timeline:
        if 'arp' not in slot['layers']:
            continue

        energy      = slot['energy']
        chord_notes = slot['chord']['notes']

        # Shift entire chord up an octave (pad is at oct 3, arp at oct 4)
        base_seq = sorted(n + 12 for n in chord_notes)
        # Extend: add the top 2 notes one octave higher for shimmer
        ext_seq  = base_seq + [n + 12 for n in base_seq[-2:]]

        step     = TICKS_PER_BEAT // 4 if energy >= 0.70 else TICKS_PER_BEAT // 2
        note_dur = int(step * 0.78)
        base_vel = _energy_vel(energy, 'arp')

        t    = slot['tick']
        end  = t + slot['duration']
        idx  = 0

        while t + step <= end:
            pitch  = ext_seq[idx % len(ext_seq)]
            accent = 10 if idx % 4 == 0 else 0
            notes.append(_evt(t, pitch, _vel(base_vel + accent, 5), note_dur, 'arp'))
            t   += step
            idx += 1

    return notes


# ─────────────────────────────────────────────────────────────────────────────
# COUNTER-MELODY
# ─────────────────────────────────────────────────────────────────────────────

def gen_counter(timeline: list, scale_notes: list, melody_notes: list) -> list:
    """
    Diatonic harmony line shadowing the lead melody in chorus sections.
    Looks for a chord-tone scale note 3–9 semitones below each melody note.
    Falls back to any scale note in that interval if no chord tone is found.
    """
    if not melody_notes:
        return []

    notes = []

    for slot in timeline:
        if 'counter' not in slot['layers']:
            continue

        energy      = slot['energy']
        chord_class = set(n % 12 for n in slot['chord']['notes'])
        base_vel    = _energy_vel(energy, 'counter')

        slot_mel = [
            n for n in melody_notes
            if slot['tick'] <= n['tick'] < slot['tick'] + slot['duration']
        ]

        for mel in slot_mel:
            mp         = mel['pitch']
            candidates = [n for n in scale_notes
                          if 3 <= (mp - n) <= 9 and n % 12 in chord_class]
            if not candidates:
                candidates = [n for n in scale_notes if 3 <= (mp - n) <= 9]
            if not candidates:
                continue

            harmony = random.choice(candidates)
            notes.append(_evt(mel['tick'], harmony,
                               _vel(base_vel, 5), mel['duration'], 'counter'))

    return notes


# ─────────────────────────────────────────────────────────────────────────────
# Orchestrator
# ─────────────────────────────────────────────────────────────────────────────

def generate_all_tracks(timeline: list, root_midi: int,
                         scale_notes: list, mode: str) -> dict:
    """Generate all five tracks and return as { track_name: [note_events] }."""

    print("    ♩  pads ...")
    pads = gen_pads(timeline)

    print("    ♩  bass ...")
    bass = gen_bass(timeline)

    print("    ♩  melody ...")
    melody = gen_melody(timeline, scale_notes)

    print("    ♩  arp ...")
    arp = gen_arp(timeline)

    print("    ♩  counter-melody ...")
    counter = gen_counter(timeline, scale_notes, melody)

    return {
        'melody':  melody,
        'pads':    pads,
        'bass':    bass,
        'arp':     arp,
        'counter': counter,
    }
