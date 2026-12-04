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

# build_chords_from_clusters(clusters)
#   Makes one major chord for each critter (group of live cells) on the grid.
#   Input:   clusters - the result of cl.cluster_grid(grid); has a list called .critters
#   Returns: a music21 Stream with the chords in order, all fitting in NUM_MEASURES measures
def build_chords_from_clusters(clusters):
    stream1 = stream.Stream()
    stream1.append(meter.TimeSignature('4/4'))
    ql = total_quarters / len(clusters.critters)

    for crit in clusters.critters:
        root = C_MIDI + int(crit.min[0])
        stream1.append(build_triad(root, ql))

    return stream1

# bottom range: C3
# top range: C6
# height: 22 rows
GRID_HEIGHT = 22

SCALE_PITCHES = scale.MajorScale('C').getPitches('C3', 'C6')
SCALE_PITCHES.reverse() # reversed bc numpy is top to bottom 

# buildNotes(listOfNotes, ql=1.0)
#   Builds the melody, reading the grid from left to right. Each column is one beat.
#   If a column has more than one note, they are played at the same time as a chord.
#   Input:   listOfNotes - list of [x, y] pairs (the output of assessGrid)
#            ql - how long each beat lasts, in quarter notes (default 1.0)
#   Returns: a music21 Part holding the melody
def buildNotes(listOfNotes, ql=1.0):
    melody = stream.Part()
    melody.append(meter.TimeSignature('4/4'))

    columns = {}
    for x, y in listOfNotes:
        columns.setdefault(x, []).append(y)

    for x in sorted(columns):
        pitches = [SCALE_PITCHES[y] for y in columns[x]]
        if len(pitches) == 1:
            melody.append(note.Note(pitches[0], quarterLength=ql))
        else:
            melody.append(chord.Chord(pitches, quarterLength=ql))

    return melody

# assessGrid(grid)
#   Finds the highest and lowest live cell in each column of the grid.
#   Input:   grid - 2D numpy array of True/False (True = live cell), indexed grid[y, x]
#   Returns: list of [x, y] pairs, ordered left to right. A column gives two pairs
#            (top, then bottom) or one pair if it has only one live cell.
#            Empty columns are skipped.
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



# build_triad(root, ql)
#   Builds a major chord (3 notes) starting on the given note.
#   Input:   root - the bottom note as a MIDI number (int, 60 = middle C)
#            ql - how long the chord lasts, in quarter notes
#   Returns: a music21 Chord with the notes root, root + 4, root + 7
def build_triad(root, ql):
    return chord.Chord([root, root + 4, root + 7], quarterLength=ql)

# main()
#   Sets up a test grid, turns it into a melody plus chords, and outputs the music.
#   Run with -m to save a MIDI file (out.midi), -s to save sheet music (out.xml),
#   or with no option to print the notes to the screen.
def main():
    grid = np.zeros((GRID_HEIGHT, 20), dtype=bool)
    # Glider
    # [F, F, T]
    # [T, F, T]
    # [F, T, T]
    grid[1, 2] = grid[2, 3] = grid[3, 1] = grid[3, 2] = grid[3, 3] = True
    # blinker
    grid[10, 10:13] = True            
    listOfNotes = assessGrid(grid)
    melody = buildNotes(listOfNotes)
    clusters = cl.cluster_grid(grid)
    # chords = build_chords_from_clusters(clusters)

    # Combine melody and cluster chords
    stream1 = stream.Score()
    stream1.insert(0, melody)
    #stream1.insert(0, stream.Part(chords.elements))

    # Play midi, output sheet music, or print the contents of the stream
    if ("-m" in sys.argv):
        stream1.write('midi', fp="out.midi")
    elif ("-s" in sys.argv):
        stream1.write(fp="out.xml")
    else:
        stream1.show('text') #Useful for debugging!

if __name__ == "__main__":
    main()
