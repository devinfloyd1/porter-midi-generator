"""
Song structure engine.
Maps section templates to a flat timeline of chord slots, handling
progression assignment so build sections harmonically lead into their chorus.
"""
import random
from config import TICKS_PER_BAR, SECTION_TEMPLATES
from theory  import make_progression


def build_song_timeline(root_midi: int, mood: str) -> list:
    """
    Build the full song timeline as a flat list of chord slot dicts.

    Strategy:
      - verse / intro / pre_build / breakdown / outro share a single
        'base' progression for cohesion
      - build  uses the SAME progression as the chorus it leads into
      - build2 uses the SAME progression as chorus2 it leads into
      - chorus and chorus2 each get their own fresh (possibly different) progression

    Each slot dict:
      tick               – absolute MIDI tick
      duration           – ticks (length of this chord slot)
      chord              – chord dict from theory.make_progression
      section            – section name string
      energy             – float 0.0–1.0
      layers             – list of active layer names
      section_start_tick – tick where this section begins
      section_bars       – total bars in this section
    """
    base_prog    = make_progression(root_midi, mood)
    chorus_prog  = make_progression(root_midi, mood)
    chorus2_prog = make_progression(root_midi, mood)

    prog_map = {
        'intro':     base_prog,
        'verse':     base_prog,
        'pre_build': base_prog,
        'build':     chorus_prog,    # same harmonic world as chorus
        'chorus':    chorus_prog,
        'breakdown': base_prog,
        'build2':    chorus2_prog,   # same harmonic world as chorus2
        'chorus2':   chorus2_prog,
        'outro':     base_prog,
    }

    timeline      = []
    current_tick  = 0

    for tmpl in SECTION_TEMPLATES:
        sname         = tmpl['name']
        sbars         = tmpl['bars']
        energy        = tmpl['energy']
        layers        = tmpl['layers']
        prog          = prog_map[sname]
        n             = len(prog)
        bars_per_chord = max(1, sbars // n)
        section_start  = current_tick
        bar_offset     = 0

        while bar_offset < sbars:
            for chord in prog:
                if bar_offset >= sbars:
                    break
                actual_bars = min(bars_per_chord, sbars - bar_offset)
                timeline.append({
                    'tick':               section_start + bar_offset * TICKS_PER_BAR,
                    'duration':           actual_bars * TICKS_PER_BAR,
                    'chord':              chord,
                    'section':            sname,
                    'energy':             energy,
                    'layers':             layers,
                    'section_start_tick': section_start,
                    'section_bars':       sbars,
                })
                bar_offset += actual_bars

        current_tick += sbars * TICKS_PER_BAR

    return timeline
