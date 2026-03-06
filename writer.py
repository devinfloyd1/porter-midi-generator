"""
Pure-Python MIDI file writer — no external dependencies.

Writes:
  • Type 1 MIDI  — all tracks in one file (FL Studio multi-track import)
  • Type 0 MIDI  — one file per track (for individual channel control)

MIDI file structure reference:
  Header chunk: b'MThd' + length(4) + format(2) + num_tracks(2) + division(2)
  Track  chunk: b'MTrk' + length(4) + [events]
  Events:       delta_time (VLQ) + status_byte + data_bytes
"""
import os
from config import TICKS_PER_BEAT, TRACK_CHANNELS


# ─────────────────────────────────────────────────────────────────────────────
# Low-level MIDI encoding
# ─────────────────────────────────────────────────────────────────────────────

def _int4(n: int) -> bytes:
    """4-byte big-endian integer."""
    return n.to_bytes(4, 'big')

def _int2(n: int) -> bytes:
    """2-byte big-endian integer."""
    return n.to_bytes(2, 'big')

def _int3(n: int) -> bytes:
    """3-byte big-endian integer (for tempo)."""
    return n.to_bytes(3, 'big')

def _vlq(n: int) -> bytes:
    """Encode n as a MIDI variable-length quantity."""
    if n == 0:
        return b'\x00'
    buf = []
    buf.append(n & 0x7F)
    n >>= 7
    while n:
        buf.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(buf))

def _bpm_to_tempo(bpm: int) -> int:
    """BPM → microseconds per beat."""
    return int(60_000_000 / bpm)


# ─────────────────────────────────────────────────────────────────────────────
# Track builder
# ─────────────────────────────────────────────────────────────────────────────

def _build_track(name: str, events: list, channel: int,
                  tempo: int = None, time_sig: bool = False) -> bytes:
    """
    Build a raw MIDI track chunk (b'MTrk' + length + data).

    events: list of note-event dicts { tick, pitch, velocity, duration }
    channel: 0-indexed MIDI channel
    tempo:   if set, write a tempo meta-event at tick 0
    time_sig: if True, write a 4/4 time-signature meta-event at tick 0
    """
    data = bytearray()

    # ── Meta: track name ─────────────────────────────────────────────────────
    if name:
        nb = name.encode('ascii', errors='replace')
        data += _vlq(0) + bytes([0xFF, 0x03]) + _vlq(len(nb)) + nb

    # ── Meta: set tempo ──────────────────────────────────────────────────────
    if tempo is not None:
        data += _vlq(0) + bytes([0xFF, 0x51, 0x03]) + _int3(tempo)

    # ── Meta: time signature (4/4) ───────────────────────────────────────────
    if time_sig:
        # denominator is log2: 4 → 2
        data += _vlq(0) + bytes([0xFF, 0x58, 0x04, 0x04, 0x02, 0x18, 0x08])

    # ── Expand note events into (tick, sort_key, pitch, vel, type) tuples ────
    raw = []
    for e in events:
        t    = e['tick']
        p    = max(0, min(127, e['pitch']))
        v    = max(1, min(127, e['velocity']))
        dur  = max(1, e['duration'])
        raw.append((t,       1, p, v,  'on'))    # note_on  — sorts after note_off
        raw.append((t + dur, 0, p, 0,  'off'))   # note_off — sorts before note_on

    raw.sort(key=lambda x: (x[0], x[1]))

    # ── Convert to delta-time MIDI messages ──────────────────────────────────
    prev = 0
    for (tick, _, pitch, vel, kind) in raw:
        delta = tick - prev
        data += _vlq(delta)
        if kind == 'on':
            data += bytes([0x90 | channel, pitch, vel])
        else:
            data += bytes([0x80 | channel, pitch, 0])
        prev = tick

    # ── End of track ─────────────────────────────────────────────────────────
    data += _vlq(0) + bytes([0xFF, 0x2F, 0x00])

    return b'MTrk' + _int4(len(data)) + bytes(data)


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

TRACK_ORDER = ['melody', 'pads', 'bass', 'arp', 'counter']


def write_combined_midi(tracks: dict, bpm: int, path: str):
    """
    Write all tracks into a single Type-1 MIDI file.
    The first track also carries the tempo and time-signature meta events.
    FL Studio will import this as separate patterns per track.
    """
    tempo       = _bpm_to_tempo(bpm)
    track_chunks = b''
    count        = 0
    first        = True

    for name in TRACK_ORDER:
        events = tracks.get(name, [])
        if not events:
            continue
        channel = TRACK_CHANNELS[name]
        track_chunks += _build_track(name, events, channel,
                                      tempo   = tempo if first else None,
                                      time_sig= first)
        count += 1
        first  = False

    if count == 0:
        return

    header = (
        b'MThd'
        + _int4(6)          # chunk length (always 6)
        + _int2(1)          # format type 1
        + _int2(count)      # number of tracks
        + _int2(TICKS_PER_BEAT)
    )

    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(header + track_chunks)


def write_separate_midis(tracks: dict, bpm: int, output_dir: str, prefix: str):
    """
    Write each track as an individual Type-0 MIDI file.
    Useful for dropping separate channels into FL Studio's Mixer or Piano Roll.
    """
    tempo = _bpm_to_tempo(bpm)
    os.makedirs(output_dir, exist_ok=True)

    for name in TRACK_ORDER:
        events = tracks.get(name, [])
        if not events:
            continue

        channel = TRACK_CHANNELS[name]
        chunk   = _build_track(name, events, channel, tempo=tempo, time_sig=True)

        header  = (
            b'MThd' + _int4(6) + _int2(0) + _int2(1) + _int2(TICKS_PER_BEAT)
        )

        out_path = os.path.join(output_dir, f"{prefix}_{name}.mid")
        with open(out_path, 'wb') as f:
            f.write(header + chunk)
        print(f"      → {out_path}")
