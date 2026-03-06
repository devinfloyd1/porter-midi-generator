"""Global constants for the Porter Robinson MIDI generator."""

TICKS_PER_BEAT = 480
BEATS_PER_BAR  = 4
TICKS_PER_BAR  = TICKS_PER_BEAT * BEATS_PER_BAR   # 1920 ticks

DEFAULT_BPM = 128

NOTE_NAMES   = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
NOTE_ALIASES = {'Db': 'C#', 'Eb': 'D#', 'Gb': 'F#', 'Ab': 'G#', 'Bb': 'A#'}

SCALE_INTERVALS = {
    'major': [0, 2, 4, 5, 7, 9, 11],
    'minor': [0, 2, 3, 5, 7, 8, 10],
}

MOOD_TO_SCALE = {
    'dreamy':      'major',
    'euphoric':    'major',
    'melancholic': 'minor',
    'triumphant':  'major',
}

# Song structure — full arc: intro → verse → build → chorus → breakdown → build2 → chorus2 → outro
# Total: 84 bars ≈ 2 min 38 s at 128 BPM
SECTION_TEMPLATES = [
    {'name': 'intro',     'bars': 8,  'energy': 0.20, 'layers': ['pads', 'bass']},
    {'name': 'verse',     'bars': 8,  'energy': 0.40, 'layers': ['pads', 'bass', 'melody']},
    {'name': 'pre_build', 'bars': 4,  'energy': 0.60, 'layers': ['pads', 'bass', 'melody', 'arp']},
    {'name': 'build',     'bars': 8,  'energy': 0.80, 'layers': ['pads', 'bass', 'melody', 'arp']},
    {'name': 'chorus',    'bars': 16, 'energy': 1.00, 'layers': ['pads', 'bass', 'melody', 'arp', 'counter']},
    {'name': 'breakdown', 'bars': 8,  'energy': 0.25, 'layers': ['pads', 'melody']},
    {'name': 'build2',    'bars': 8,  'energy': 0.85, 'layers': ['pads', 'bass', 'melody', 'arp']},
    {'name': 'chorus2',   'bars': 16, 'energy': 1.00, 'layers': ['pads', 'bass', 'melody', 'arp', 'counter']},
    {'name': 'outro',     'bars': 8,  'energy': 0.10, 'layers': ['pads', 'melody']},
]

# MIDI channel per track (0-indexed)
TRACK_CHANNELS = {
    'melody':  0,
    'pads':    1,
    'bass':    2,
    'arp':     3,
    'counter': 4,
}
