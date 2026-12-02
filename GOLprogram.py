#!/usr/bin/env python3
# Purpose: <TODO>
#
# To Do:
# - Import cluster 
# - Music21
# - y axis, critter.min or centroid
# 
# Author(s): <TODO>
# Date: <TODO>


import sys
import numpy as np
import cluster as cl
from music21 import *

C_MIDI = 60  #middle C in midi notation
QUARTERS_PER_MEASURE = 4   # 4/4 time
NUM_MEASURES = 2
total_quarters = QUARTERS_PER_MEASURE * NUM_MEASURES

# Take clustered critters and build a chord for each critter, then add to a stream
def build_chords_from_clusters(clusters):
    stream1 = stream.Stream()
    stream1.append(meter.TimeSignature('4/4'))
    ql = total_quarters / len(clusters.critters)  # quarter length for each chord

    for crit in clusters.critters:
        # Use the minimum pitch of the critter as the root of the chord
        root = C_MIDI + int(crit.min[0]) # C_MIDI + min row (y) value
        stream1.append(build_triad(root, ql))

    return stream1

# bottom range: C3
# top range: C6
# height: 22 height (3 octaves)
def assessGrid(grid):
    listOfNotes = []
    for x in range(grid.shape[1]):
        top = None
        bottom = None
        for y in range(grid.shape[0]):
            if grid[y, x]:
                if top is None:
                    top = y
                bottom = y
        if top is not None:
            listOfNotes.append([x,top])
            if bottom != top:
                listOfNotes.append([x,bottom])
    return listOfNotes

# Given an integer representing a pitch in midi notation, build up a major triad
# with that pitch as the root.
def build_triad(root, ql):
    return chord.Chord([root, root + 4, root + 7], quarterLength=ql)

def main():
    grid = np.zeros((20, 20), dtype=bool)
    # [F, F, T]
    # [T, F, T]
    # [F, T, T]
    grid[1, 2] = grid[2, 3] = grid[3, 1] = grid[3, 2] = grid[3, 3] = True  # glider
    grid[10, 10:13] = True            
    assessGrid(grid)                   
    #melody = buildNotes()                  # blinker
    clusters = cl.cluster_grid(grid)
    stream1 = build_chords_from_clusters(clusters)

    # Play midi, output sheet music, or print the contents of the stream
    if ("-m" in sys.argv):
        stream1.write('midi', fp="out.midi")
    elif ("-s" in sys.argv):
        stream1.write(fp="out.xml")
    else:
        stream1.show('text') #Useful for debugging!

if __name__ == "__main__":
    main()
