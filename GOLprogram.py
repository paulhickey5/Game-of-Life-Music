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

def generate_music(start_grid, generations=40):
    # generations counts audible snapshots INCLUDING the initial grid.
    if not isinstance(generations, int) or generations < 1:
        raise ValueError('generations must be a positive integer')
    gol = GOL(start_grid, is_torus=False)
    states = gol.simulate(generations-1)
    
    cl.Critter.last_id = 0 #Reset ID counter for reproducible independent runs.
    previous = None
    history = []
    events = []
    parts = {} # instrument objects as keys, part streams as objects
    for g, grid in enumerate(states):
        clusters = cl.cluster_grid(grid, previous)
        history.append(clusters)
        buildMelodies(parts, clusters, g, grid)
        previous = clusters
    # Build Score
    score = m21.stream.Score()
    for p1, p2 in parts.values():
        # p1.makeMeasures(inPlace=True)
        # p2.makeMeasures(inPlace=True)
        score.insert(0, p1)
        score.insert(0, p2)
    return states, history, score

def buildMelodies(parts, critList, g, grid):
    points = np.argwhere(grid)
    xMin = np.min(points[:,1]) # first x value of a critter
    xMax = np.max(points[:,1])
    subdiv = 2 ** int(np.ceil(np.log2(1 + xMax-xMin)))
    qlength = 4/subdiv #quarter notes per pixel
    for critter in critList.critters:
        highs, lows = critter.makeMelody() #arrays of contour of the critter
        basePitch = grid.shape[0] - critter.min[0]
    
        if critter.instrument not in parts:
            newpart1 = m21.stream.Part()
            newpart1.insert(0,critter.instrument)
            newpart1.insert(0, m21.clef.TrebleClef())
            newpart2 = m21.stream.Part()
            inst2 = m21.instrument.fromString(critter.instrument.instrumentName)
            newpart2.insert(0,inst2)
            newpart2.insert(0, m21.clef.TrebleClef())
            parts[critter.instrument] = (newpart1, newpart2)

        highpart, lowpart = parts[critter.instrument]
        # offset (in quarter notes) to the start of this melody in the piece
        offset = g * 4  + qlength * (critter.min[1]-xMin)
        print(critter.instrument.instrumentName, g, offset)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-i','--input',type=Path,help='Saved NumPy grid (row,column)')
    parser.add_argument('-g','--generations',type=int,default=40,help='Audible snapshots including initial grid')
    parser.add_argument('--bpm',type=float,default=96)
    parser.add_argument('-m','--midi',action='store_true',help='Write MIDI (also the default)')
    parser.add_argument('-s','--sheet',action='store_true',help='Write MusicXML (requires music21)')
    parser.add_argument('--gif',action='store_true',help='Make Gif of simulation')
    parser.add_argument('-t','--text',action='store_true',help='Print Music21 Text Representation')
    parser.add_argument('-o','--output',type=Path,help='Output basename or explicit .midi/.mid/.xml path')
    args = parser.parse_args()
    if args.input:
        grid = np.load(args.input,allow_pickle=False)
    else:
        # Preserve the original demonstration patterns, now on the 22 x 20 grid.
        grid = np.zeros((22,20),dtype=bool)
        grid[1,2] = grid[2,3] = grid[3,1] = grid[3,2] = grid[3,3] = True
        grid[10,10:13] = True

    # Generate the music and make score
    states, history, score = generate_music(grid,args.generations)
    output = args.output or Path('out')
    score.insert(0, m21.metadata.Metadata())
    score.metadata.title = "A Plate of Critters"
    score.metadata.composer = "Paul Hickey, Rowan Shigeno and Patrice Pinardo"
    score.insert(0, m21.tempo.MetronomeMark(number=int(args.bpm)))
    score.makeMeasures(inPlace = True, meterStream=m21.meter.TimeSignature('4/4'))
    score.makeRests(fillGaps=True, inPlace=True)

    # Program argument handling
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
        golPrint.printGif(history, states, path, args.bpm)

if __name__ == '__main__':
    main()
