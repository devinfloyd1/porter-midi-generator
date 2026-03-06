"""
Music theory engine.
Handles notes, scales, chord voicings, and mood-specific progressions.
All progressions are designed around Porter Robinson's lush, extended harmony.
"""
import random
from config import SCALE_INTERVALS, NOTE_NAMES, NOTE_ALIASES

# ── Chord voicing intervals (semitones from root) ────────────────────────────
CHORD_TYPES = {
    'maj7':  [0, 4, 7, 11],           # dreamy, lush
    'maj9':  [0, 4, 7, 11, 14],       # wide open, euphoric
    'add9':  [0, 4, 7, 14],           # bright, open
    'sus2':  [0, 2, 7],               # floating, unresolved
    'sus4':  [0, 5, 7],               # tension before resolve
    '7sus4': [0, 5, 7, 10],           # funky suspend
    'm7':    [0, 3, 7, 10],           # warm minor
    'm9':    [0, 3, 7, 10, 14],       # deep emotional minor
    'dom7':  [0, 4, 7, 10],           # classic V7
    '6':     [0, 4, 7, 9],            # major 6th, slightly wistful
    'm6':    [0, 3, 7, 9],            # minor 6th
}

# ── Mood progressions ─────────────────────────────────────────────────────────
# Each entry: (semitone_offset_from_song_root, chord_quality)
# Offsets are absolute semitones, so these work for any key

MOOD_PROGRESSIONS = {
    # Something Comforting / Shelter vibes — open, floating, major key
    'dreamy': [
        [(0, 'maj9'),  (7, 'add9'),  (9, 'm9'),   (5, 'maj7')],   # I – V – vi – IV
        [(0, 'maj9'),  (9, 'm9'),   (5, 'maj7'),  (7, '7sus4')],   # I – vi – IV – V
        [(0, 'add9'),  (4, 'm7'),   (5, 'maj7'),  (7, 'sus2')],    # I – iii – IV – V
    ],
    # Cheerleader / Years of War vibes — bright, uplifting, anthemic
    'euphoric': [
        [(0, 'add9'),  (7, 'sus2'),  (9, 'm7'),   (4, 'm7'),  (5, 'add9')],  # I–V–vi–iii–IV
        [(0, 'sus2'),  (7, 'sus4'),  (9, 'm7'),   (5, 'add9')],               # I–V–vi–IV sus
        [(0, 'add9'),  (5, 'add9'),  (7, 'sus4'),  (9, 'm7')],                # I–IV–V–vi
    ],
    # Sad Machine / Divinity vibes — deep, emotional, minor key
    'melancholic': [
        [(0, 'm9'),   (8, 'maj7'),  (3, 'maj7'),  (10, 'maj7')],  # i – VI – III – VII
        [(0, 'm7'),   (10, 'maj7'), (8, 'maj7'),  (5, 'm7')],     # i – VII – VI – iv
        [(0, 'm9'),   (7, 'm7'),   (3, 'maj7'),   (8, 'maj7')],   # i – v – III – VI
    ],
    # Fellow Feeling / A Dreamer's Holiday vibes — powerful, triumphant major
    'triumphant': [
        [(0, 'add9'),  (5, 'maj7'),  (7, 'sus4'),  (9, 'm9')],    # I – IV – V – vi
        [(0, 'maj9'),  (9, 'm7'),   (5, 'maj7'),   (7, 'add9')],  # I – vi – IV – V
        [(0, 'add9'),  (5, 'add9'),  (9, 'm7'),    (7, 'sus2')],  # I – IV – vi – V
    ],
}


# ── Core functions ─────────────────────────────────────────────────────────────

def note_name_to_midi(name: str, octave: int = 4) -> int:
    """
    Convert a note name + octave to MIDI number.
    C4 = 60  (formula: 12 * (octave + 1) + semitone)
    """
    name = NOTE_ALIASES.get(name.strip(), name.strip())
    if name not in NOTE_NAMES:
        raise ValueError(f"Unknown note: '{name}'")
    return 12 * (octave + 1) + NOTE_NAMES.index(name)


def get_scale_notes(root_midi: int, mode: str) -> list:
    """Return every MIDI note in this key/mode across the full range 24–107."""
    intervals  = set(SCALE_INTERVALS[mode])
    root_class = root_midi % 12
    return [n for n in range(24, 108) if (n - root_class) % 12 in intervals]


def build_chord(root_class: int, chord_type: str, octave: int = 3) -> list:
    """
    Build MIDI note list for a chord.
    root_class: pitch class 0–11 (C=0)
    octave:     base octave for the chord root (3 → C3 = 48)
    """
    base = 12 * (octave + 1) + root_class
    return [base + i for i in CHORD_TYPES[chord_type]]


def make_progression(root_midi: int, mood: str) -> list:
    """
    Build a list of chord dicts for one cycle of a mood-appropriate progression.

    Each chord dict:
      root      – MIDI root note at octave 4 (C4 = 60)
      root_low  – MIDI root note at octave 2 (C2 = 36), for bass
      notes     – pad voicing MIDI notes (octave 3 base)
      type      – chord quality string
      degree    – semitone offset from song root
      cls       – pitch class 0–11
    """
    root_class = root_midi % 12
    prog       = random.choice(MOOD_PROGRESSIONS[mood])
    chords     = []

    for (degree, quality) in prog:
        cls = (root_class + degree) % 12
        chords.append({
            'root':     12 * 5 + cls,                   # octave 4: C4=60
            'root_low': 12 * 3 + cls,                   # octave 2: C2=36
            'notes':    build_chord(cls, quality, octave=3),
            'type':     quality,
            'degree':   degree,
            'cls':      cls,
        })

    return chords
