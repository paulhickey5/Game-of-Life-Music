#!/usr/bin/env python3
# Purpose: Sonifying the Game of Life
#
# To Do:
# - Import cluster 
# - Music21
# - y axis, critter.min or centroid
# 
# Author(s): Paul Hickey, Rowan Shigeno, and Patrice Pinardo
# Date: December 2026

import argparse
from dataclasses import dataclass
from fractions import Fraction
from math import lcm
from pathlib import Path
from sklearn.cluster import AgglomerativeClustering
from sklearn.neighbors import KDTree
import numpy as np
# import mido
import cluster as cl
from gol import GOL
import golPrint

C_MIDI = 60
QUARTERS_PER_MEASURE = 4
NUM_MEASURES = 2
total_quarters = QUARTERS_PER_MEASURE * NUM_MEASURES
SCALES = {
    'major': (0,2,4,5,7,9,11),
    'dorian': (0,2,3,5,7,9,10),
    'lydian': (0,2,4,6,7,9,11),
    'pentatonic': (0,2,4,7,9),
    'minor_pentatonic': (0,3,5,7,10),
    'chromatic': tuple(range(12)),
}


@dataclass(frozen=True)
class NoteEvent:
    pitch: int
    start: Fraction  # Absolute quarter-note offset, not seconds.
    end: Fraction
    critter_id: int
    instrument: int = 0
    velocity: int = 64


def make_row_pitches(height, root=48, scale='major'):
    # Row H-1 is the lowest pitch; row 0 is the highest pitch.
    # root=48 is C3. Scale degrees repeat at each octave.
    if height < 1 or not 0 <= root <= 127:
        raise ValueError('Invalid height or MIDI root')
    intervals = SCALES[scale]
    ascending = [root + 12*(i//len(intervals)) + intervals[i%len(intervals)]
                 for i in range(height)]
    if ascending[-1] > 127:
        raise ValueError('Grid too tall for this scale/root: pitch exceeds MIDI 127')
    return ascending[::-1]

def assign_instrument(critter, row_pitches):
    # assign instruments to critters based on size of critter and the average of the pitches in the critter
    # returns integer corresponding to MIDI instrument
    avg_pitch = np.mean([
        row_pitches[y]
        for y, x in critter.points
    ])
    size = critter.size
    if avg_pitch >= 72:
        if size <= 5:
            return 8     # Celesta
        elif size <= 15:
            return 73    # Flute
        else:
            return 40    # Violin
    elif avg_pitch >= 60:
        if size <= 5:
            return 12    # Marimba
        elif size <= 15:
            return 71    # Clarinet
        else:
            return 48    # String ensemble
    else:
        if size <= 5:
            return 46    # Harp
        elif size <= 15:
            return 42    # Cello
        else:
            return 60    # French horn

def assessGrid(critter):
    # replaces whole-grid extrema with separate extrema for each critter.
    # Empty columns are absent and therefore remain silent.
    points = critter.points
    result = []
    for x in np.unique(points[:, 1]):
        rows = points[points[:, 1] == x, 0]
        result.append((int(x), int(rows.min()), int(rows.max())))
    return result


def buildNotes(listOfNotes, ql, generation, row_pitches, critter_id, instrument=0):
    # Replacement append-based buildNotes: each tuple contains
    # the ORIGINAL column index, so intervening blank columns stay silent.
    # ql is the duration of 1 column, not a whole beat unless width == 8.
    events = []
    for x, top, bottom in listOfNotes:
        start = generation * total_quarters + x * ql
        for pitch in sorted({row_pitches[top], row_pitches[bottom]}):
            events.append(NoteEvent(pitch, start, start + ql, critter_id, instrument))
    return events


def build_chords_from_clusters(clusters, generation, grid_width, row_pitches):
    # Each occupied column yields a note or diad at its absolute time offset.
    # Separate critters can sound simultaneously. Empty lists give no notes.
    duration = Fraction(total_quarters, grid_width)
    events = []
    if clusters is None:
        return events
    for critter in clusters.critters:
        events.extend(buildNotes(assessGrid(critter), duration, generation,
                                 row_pitches, critter.id, critter.instrument))
    return events


def tie_adjacent_notes(events):
    # Join touching or overlapping same-pitch events of the SAME critter.
    # This also joins across generation/bar boundaries when truly contiguous.
    # A gap or a new identity prevents a tie.
    merged = []
    for event in sorted(events, key=lambda e: (e.critter_id, e.pitch, e.start, e.end)):
        if (merged and merged[-1].critter_id == event.critter_id and
                merged[-1].pitch == event.pitch and event.start <= merged[-1].end):
            last = merged[-1]
            merged[-1] = NoteEvent(last.pitch, last.start, max(last.end,event.end), last.critter_id)
        else:
            merged.append(event)
    return sorted(merged, key=lambda e: (e.start,e.pitch,e.critter_id))


def piano_events(events):
    # One piano MIDI channel cannot independently sustain overlapping unisons.
    # Union overlapping same-pitch intervals across critters, but do not merge
    # merely touching notes from different critters (they should reattack).
    # Identity-aware events remain available separately for future orchestration.
    merged = []
    for event in sorted(events, key=lambda e: (e.pitch,e.start,e.end,e.critter_id)):
        if merged and merged[-1].pitch == event.pitch and event.start < merged[-1].end:
            last = merged[-1]
            merged[-1] = NoteEvent(last.pitch,last.start,max(last.end,event.end),last.critter_id)
        else:
            merged.append(event)
    return sorted(merged, key=lambda e: (e.start,e.pitch))


def generate_music(start_grid, generations=40, root=48, scale='major'):
    # generations counts audible snapshots INCLUDING the initial grid.
    if not isinstance(generations, int) or generations < 1:
        raise ValueError('generations must be a positive integer')
    gol = GOL(start_grid, is_torus=False)
    states = gol.simulate(generations-1)
    height, width = states[0].shape
    row_pitches = make_row_pitches(height,root,scale)
    # Reset ID counter for reproducible independent runs.
    cl.Critter.last_id = 0
    previous = None
    history = []
    events = []
    for g, grid in enumerate(states):
        clusters = cl.cluster_grid(grid, previous)
        # assign instruments to newly formed critters
        # Existing critters retain their inherited instrument.
        if clusters is not None:
            for critter in clusters.critters:
                if critter.instrument is None:
                    critter.instrument = assign_instrument(critter, row_pitches)
        history.append(clusters)
        events.extend(build_chords_from_clusters(clusters, g, width, row_pitches))
        previous = clusters
    return states, history, tie_adjacent_notes(events)


# def write_midi(events, path, grid_width, generations, bpm=96):
#     # Choose ticks per quarter divisible by grid width, so even quintuplets
#     # and other unusual subdivisions land on exact integer MIDI ticks.
#     ppq = lcm(480, grid_width)
#     if ppq > 32767:
#         raise ValueError('Grid width requires more than the MIDI PPQ limit; choose another width')
#     if not 4 <= bpm <= 1000 or not np.isfinite(bpm):
#         raise ValueError('BPM must be between 4 and 1000')
#     midi = mido.MidiFile(type=0, ticks_per_beat=ppq)
#     track = midi.add_track('Game of Life - piano')
#     track.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(bpm)))
#     track.append(mido.MetaMessage('time_signature',numerator=4,denominator=4))
#     track.append(mido.Message('program_change',program=0,channel=0))
#     timeline = []
#     for e in piano_events(events):
#         start, end = e.start*ppq, e.end*ppq
#         if start.denominator != 1 or end.denominator != 1:
#             raise ValueError('Note offset not representable at selected PPQ')
#         timeline.extend([(int(start),1,e.pitch),(int(end),0,e.pitch)])
#     # At a shared tick, release old notes before attacking new ones.
#     # Constant velocity 64: no dynamic mapping or extra voices in Stage 1.
#     previous_tick = 0
#     for tick, on, pitch in sorted(timeline):
#         track.append(mido.Message('note_on' if on else 'note_off', channel=0,
#                                   note=pitch, velocity=64 if on else 0,
#                                   time=tick-previous_tick))
#         previous_tick = tick
#     # Preserve trailing silence and fully empty generations in the file timeline.
#     final_tick = generations*total_quarters*ppq
#     if previous_tick > final_tick:
#         raise ValueError('Note extends beyond requested timeline')
#     track.append(mido.MetaMessage('end_of_track',time=final_tick-previous_tick))
#     midi.save(path)


def write_musicxml(events, path, generations, bpm):
    # Optional score export retains the old -s functionality via music21.
    # Use a single piano part with notation voices ONLY to represent overlaps;
    # they are not extra instruments or population-dependent musical voices.
    from music21 import stream, note, meter, tempo, instrument
    part = stream.Part()
    part.insert(0, instrument.Piano())
    part.insert(0, meter.TimeSignature('4/4'))
    part.insert(0, tempo.MetronomeMark(number=bpm))
    # Allocate non-overlapping events to notation voices to avoid ambiguous offsets.
    # Then make measures/ties; long notes crossing barlines become tied notation.
    lanes = []
    ends = []
    for e in piano_events(events):
        lane = next((i for i,t in enumerate(ends) if t <= e.start), None)
        if lane is None:
            lane = len(lanes); lanes.append(stream.Voice(id=lane+1)); ends.append(Fraction(0))
        n = note.Note(e.pitch,quarterLength=e.end-e.start)
        lanes[lane].insert(e.start,n); ends[lane] = e.end
    if not lanes:
        lanes = [stream.Voice(id=1)]
        ends = [Fraction(0)]
    total = generations*total_quarters
    for lane,end in zip(lanes,ends):
        if end < total:
            lane.insert(end,note.Rest(quarterLength=total-end))
        lane.makeRests(fillGaps=True,inPlace=True)
        part.insert(0,lane)
    score = stream.Score(); score.insert(0,part)
    score.write('musicxml',fp=str(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-i','--input',type=Path,help='Saved NumPy grid (row,column)')
    parser.add_argument('--legacy-grid',action='store_true',help='Transpose grid saved by OLD draw.py')
    parser.add_argument('-g','--generations',type=int,default=40,help='Audible snapshots including initial grid')
    parser.add_argument('--scale',choices=SCALES,default='lydian')
    parser.add_argument('--root',type=int,default=50,help='Lowest MIDI pitch; default D3')
    parser.add_argument('--bpm',type=float,default=96)
    parser.add_argument('-m','--midi',action='store_true',help='Write MIDI (also the default)')
    parser.add_argument('-s','--sheet',action='store_true',help='Write MusicXML (requires music21)')
    parser.add_argument('--gif',action='store_true',help='Make Gif of simulation')
    parser.add_argument('--text',action='store_true',help='Print note events instead of default MIDI')
    parser.add_argument('-o','--output',type=Path,help='Output basename or explicit .midi/.mid/.xml path')
    args = parser.parse_args()
    if args.input:
        grid = np.load(args.input,allow_pickle=False)
        if args.legacy_grid:
            grid = grid.T
    else:
        if args.legacy_grid:
            parser.error('--legacy-grid requires --input')
        # Preserve the original demonstration patterns, now on the 22 x 20 grid.
        grid = np.zeros((22,20),dtype=bool)
        grid[1,2] = grid[2,3] = grid[3,1] = grid[3,2] = grid[3,3] = True
        grid[10,10:13] = True
    states, history, events = generate_music(grid,args.generations,args.root,args.scale)
    output = args.output or Path('out')
    if args.midi or not (args.sheet or args.text):
        path = output if output.suffix.lower() in ('.mid','.midi') else output.with_suffix('.midi')
        # write_midi(events,path,states[0].shape[1],args.generations,args.bpm)
        print(f'Wrote {path}')
    if args.sheet:
        path = output if output.suffix.lower()=='.xml' else output.with_suffix('.xml')
        write_musicxml(events,path,args.generations,args.bpm)
        print(f'Wrote {path}')
    if args.text:
        for event in events:
            print(event)
    if args.gif:
        path = output if output.suffix.lower()=='.gif' else output.with_suffix('.gif')
        golPrint.printGif(history, states, path)
    print(f'{args.generations} snapshots, {len(events)} identity-aware note events, '
          f'{args.generations*total_quarters} quarter notes')


if __name__ == '__main__':
    main()


# old version (before 12/5/2026 8pm)
# #!/usr/bin/env python3
# # Purpose: <TODO>
# #
# # To Do:
# # - Import cluster 
# # - Music21
# # - y axis, critter.min or centroid
# # 
# # Author(s): <TODO>
# # Date: <TODO>
#
#
# import sys
# import numpy as np
# import cluster as cl
# from music21 import *
#
# C_MIDI = 60  #middle C in midi notation
# QUARTERS_PER_MEASURE = 4   # 4/4 time
# NUM_MEASURES = 2
# total_quarters = QUARTERS_PER_MEASURE * NUM_MEASURES
#
# # build_chords_from_clusters(clusters)
# #   Makes one major chord for each critter (group of live cells) on the grid.
# #   Input:   clusters - the result of cl.cluster_grid(grid); has a list called .critters
# #   Returns: a music21 Stream with the chords in order, all fitting in NUM_MEASURES measures
# def build_chords_from_clusters(clusters):
#     stream1 = stream.Stream()
#     stream1.append(meter.TimeSignature('4/4'))
#     ql = total_quarters / len(clusters.critters)
#
#     for crit in clusters.critters:
#         root = C_MIDI + int(crit.min[0])
#         stream1.append(build_triad(root, ql))
#
#     return stream1
#
# # bottom range: C3
# # top range: C6
# # height: 22 rows
# GRID_HEIGHT = 22
#
# SCALE_PITCHES = scale.MajorScale('C').getPitches('C3', 'C6')
# SCALE_PITCHES.reverse() # reversed bc numpy is top to bottom 
#
# # buildNotes(listOfNotes, ql=1.0)
# #   Builds the melody, reading the grid from left to right. Each column is one beat.
# #   If a column has more than one note, they are played at the same time as a chord.
# #   Input:   listOfNotes - list of [x, y] pairs (the output of assessGrid)
# #            ql - how long each beat lasts, in quarter notes (default 1.0)
# #   Returns: a music21 Part holding the melody
# def buildNotes(listOfNotes, ql=1.0):
#     melody = stream.Part()
#     melody.append(meter.TimeSignature('4/4'))
#
#     columns = {}
#     for x, y in listOfNotes:
#         columns.setdefault(x, []).append(y)
#
#     for x in sorted(columns):
#         pitches = [SCALE_PITCHES[y] for y in columns[x]]
#         if len(pitches) == 1:
#             melody.append(note.Note(pitches[0], quarterLength=ql))
#         else:
#             melody.append(chord.Chord(pitches, quarterLength=ql))
#
#     return melody
#
# # assessGrid(grid)
# #   Finds the highest and lowest live cell in each column of the grid.
# #   Input:   grid - 2D numpy array of True/False (True = live cell), indexed grid[y, x]
# #   Returns: list of [x, y] pairs, ordered left to right. A column gives two pairs
# #            (top, then bottom) or one pair if it has only one live cell.
# #            Empty columns are skipped.
# def assessGrid(grid):
#     listOfNotes = []
#     for x in range(grid.shape[1]):
#         top = None
#         bottom = None
#         for y in range(grid.shape[0]):
#             if grid[y, x]:
#                 if top is None:
#                     top = y
#                 bottom = y
#         if top is not None:
#             listOfNotes.append([x,top])
#             if bottom != top:
#                 listOfNotes.append([x,bottom])
#     return listOfNotes
#
#
#
# # build_triad(root, ql)
# #   Builds a major chord (3 notes) starting on the given note.
# #   Input:   root - the bottom note as a MIDI number (int, 60 = middle C)
# #            ql - how long the chord lasts, in quarter notes
# #   Returns: a music21 Chord with the notes root, root + 4, root + 7
# def build_triad(root, ql):
#     return chord.Chord([root, root + 4, root + 7], quarterLength=ql)
#
# # main()
# #   Sets up a test grid, turns it into a melody plus chords, and outputs the music.
# #   Run with -m to save a MIDI file (out.midi), -s to save sheet music (out.xml),
# #   or with no option to print the notes to the screen.
# def main():
#     grid = np.zeros((GRID_HEIGHT, 20), dtype=bool)
#     # Glider
#     # [F, F, T]
#     # [T, F, T]
#     # [F, T, T]
#     grid[1, 2] = grid[2, 3] = grid[3, 1] = grid[3, 2] = grid[3, 3] = True
#     # blinker
#     grid[10, 10:13] = True            
#     listOfNotes = assessGrid(grid)
#     melody = buildNotes(listOfNotes)
#     clusters = cl.cluster_grid(grid)
#     # chords = build_chords_from_clusters(clusters)
#
#     # Combine melody and cluster chords
#     stream1 = stream.Score()
#     stream1.insert(0, melody)
#     #stream1.insert(0, stream.Part(chords.elements))
#
#     # Play midi, output sheet music, or print the contents of the stream
#     if ("-m" in sys.argv):
#         stream1.write('midi', fp="out.midi")
#     elif ("-s" in sys.argv):
#         stream1.write(fp="out.xml")
#     else:
#         stream1.show('text') #Useful for debugging!
#
# if __name__ == "__main__":
#     main()
