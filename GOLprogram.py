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
from dataclasses import dataclass, replace
from fractions import Fraction
from math import lcm
from pathlib import Path
from sklearn.cluster import AgglomerativeClustering
from sklearn.neighbors import KDTree
import numpy as np
from music21 import stream, note, meter, tempo, instrument
import cluster as cl
from gol import GOL
import golPrint
import music21 as m21

C_MIDI = 60
QUARTERS_PER_MEASURE = 4
NUM_MEASURES = 2
LOWEST_PITCH = m21.pitch.Pitch("D3")
SCALE = m21.scale.MajorScale('C')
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
        if (merged and merged[-1].critter_id == event.critter_id and merged[-1].instrument == event.instrument
            and merged[-1].pitch == event.pitch and event.start <= merged[-1].end):
            last = merged[-1]
            merged[-1] = replace(last, end=max(last.end, event.end))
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
        if (merged and merged[-1].critter_id == event.critter_id and merged[-1].instrument == event.instrument
            and merged[-1].pitch == event.pitch and event.start <= merged[-1].end):
            last = merged[-1]
            merged[-1] = replace(last, end=max(last.end, event.end))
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
    
    cl.Critter.last_id = 0 #Reset ID counter for reproducible independent runs.
    previous = None
    history = []
    events = []
    parts = {} # instrument objects as keys, part streams as objects
    for g, grid in enumerate(states):
        clusters = cl.cluster_grid(grid, previous)
        history.append(clusters)
        buildMelodies(parts, clusters, g, grid)
        events.extend(build_chords_from_clusters(clusters, g, width, row_pitches))
        previous = clusters
    # Build Score
    score = m21.stream.Score()
    for p1, p2 in parts.values():
        p1.makeMeasures(inPlace=True)
        p2.makeMeasures(inPlace=True)
        score.insert(0, p1)
        score.insert(0, p2)
    return states, history, tie_adjacent_notes(events), score

def buildMelodies(parts, critList, g, grid):
    points = np.argwhere(grid)
    xMin = np.min(points[:,1]) # first x value of a critter
    xMax = np.max(points[:,1])
    subdiv = 2 ** int(np.ceil(np.log2(xMax-xMin)))
    qlength = 4/subdiv #quarter notes per pixel
    for critter in critList.critters:
        highs, lows = critter.makeMelody() #arrays of contour of the critter
        basePitch = grid.shape[0] - critter.min[0]
    
        if critter.instrument not in parts:
            newpart1 = m21.stream.Part()
            newpart1.insert(0,critter.instrument)
            newpart1.insert(0, m21.clef.TrebleClef())
            newpart1.insert(0, m21.meter.TimeSignature("4/4"))
            newpart2 = m21.stream.Part()
            inst2 = m21.instrument.fromString(critter.instrument.instrumentName)
            newpart2.insert(0,inst2)
            newpart2.insert(0, m21.clef.TrebleClef())
            newpart2.insert(0, m21.meter.TimeSignature("4/4"))
            parts[critter.instrument] = (newpart1, newpart2)

        highpart, lowpart = parts[critter.instrument]
        # offset (in quarter notes) to the start of this melody in the piece
        offset = g * 4  + qlength * (critter.min[1]-xMin)

        # append notes to the critter's parts
        lastHigh = None
        lastLow = None
        for i in range(len(highs)):
            if lastHigh is None or highs[i] != highs[i-1]:
                pitch = SCALE.nextPitch(LOWEST_PITCH, stepSize=basePitch - highs[i])
                lastHigh = m21.note.Note(pitch, quarterLength=qlength)
                highpart.insert(offset + (i * qlength), lastHigh)
            else:
                lastHigh.quarterLength += qlength

            if lows[i] == highs[i]:
                lastLow = None
                pass
            elif lastLow is None or lows[i] != lows[i-1]:
                pitch = SCALE.nextPitch(LOWEST_PITCH, stepSize=basePitch - lows[i])
                lastLow = m21.note.Note(pitch, quarterLength=qlength)
                lowpart.insert(offset + (i * qlength), lastLow)
            else:
                if lastLow is not None:
                    lastLow.quarterLength += qlength
    return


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
    score.write('midi', fp=f'{str(path)}.midi')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-i','--input',type=Path,help='Saved NumPy grid (row,column)')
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
    else:
        # Preserve the original demonstration patterns, now on the 22 x 20 grid.
        grid = np.zeros((22,20),dtype=bool)
        grid[1,2] = grid[2,3] = grid[3,1] = grid[3,2] = grid[3,3] = True
        grid[10,10:13] = True
    states, history, events, score = generate_music(grid,args.generations,args.root,args.scale)
    # write_musicxml(events,path,args.generations,args.bpm)
    output = args.output or Path('out')
    if args.midi or not (args.sheet or args.text):
        path = output if output.suffix.lower() in ('.mid','.midi') else output.with_suffix('.midi')
        print("writing midi")
        score.write('midi', fp=f'{str(path)}')
    if args.sheet:
        path = output if output.suffix.lower()=='.xml' else output.with_suffix('.xml')
        print("writing xml")
        score.write('musicxml',fp=str(path))
    if args.text:
        path = output if output.suffix.lower()=='.txt' else output.with_suffix('.txt')
        print("writing text")
        score.write('t',fp=str(path))
    if args.gif:
        path = output if output.suffix.lower()=='.gif' else output.with_suffix('.gif')
        golPrint.printGif(history, states, path)


if __name__ == '__main__':
    main()
