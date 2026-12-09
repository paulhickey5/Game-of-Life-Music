# Game-of-Life-Music
Sonification of the Game of Life

# Project Group
Paul Hickey, phicke03, [SUBMITTER]
Rowan Shigeno, rshige01
Patrice Pinardo, ppinar01

# Command-Line Arguments
GOLprogram.py is the main file that generates our music. 
It is able to take in:

    -m/--midi: to write out a MIDI file
    -s/--sheet: to write out a XML file
    -t/--text: to write out a txt file of the Music21 score object
    -i/--input <file>: loads a grid saved by supporting file, draw.py
    -g/--generations (the default being 40)
    --bpm (the default being 96)
    --gif: which saves an animation of the simulation
    -o/--output <name>: to choose the output file name

You can run GOLprogram.py with a predrawn grid like below:
python GOLprogram.py -i [npyFileName].npy -m -s

You can also design your own starting grid by running
python draw.py

Click cells on the grid to turn them on and off, press w to be prompted for a 
filename to save the grid to as a numpy array (the convention is a .npy).

# Code Files
    - GOLprogram.py: The main program that takes the Game of Life grid and
     translates each frame into notes, writes the result as MIDI and sheet 
     music (MusicXML) or text.
    - gol.py: The Game of Life simulation itself that advances the grid one 
    generation at a time and keeping every step.
    - cluster.py: Groups nearby live cells into "critters" using hierarchical 
    clustering, tracks each critter from one generation to the next, and picks 
    an instrument family for it.
    - draw.py: An interactive editor where users can click cells on and off to 
    design a starting grid, they'd press w to save it as a .npy file.
    - golPrint.py: Makes an animated GIF of the simulation and colors each 
    critter so you can watch the clusters move.
    - instAssignments.py: Lists of music21 instruments grouped into families 
    (piano-like, plucked, etc.) that cluster.py chooses from.


# Algorithm overview:
In sonifying the Game of Life, we simulate running through its frames given
a pre-saved grid. Advancing one step/ frame at a time, each step corresponds
to 1 measure of duration in the output piece. In each grid, the y coordinate
of a cell denotes pitch across n notes of a C major scale (higher y position
is higher pitch). The x position denotes time, which is relative to the region
of space occupied by critters.
This means a grid state with a small region of activated cells will play
melodies slower than one with activated cells spread out horizontally.
Clusters are formed across all the activated cells via agglomerative
(heirarchical) clustering, such that all touching pixels (diagonal included)
are in the same cluster. Instruments are then assigned to each cluster
depending on cluster shape, density, and height within the grid.
For each cluster of cells left to right across grid, we create a 2 voice melody
(of the same instrument) from the highest and lowest activated cells in that
cluster at each vertical slice, which sonifies the countour of the cluster.
This moves left to right across the cluster.