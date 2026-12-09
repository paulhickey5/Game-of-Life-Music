# Things to include in README:
1. List the names and UTLNs of everyone in your final project group. Specifically call out the UTLN
2. of the group member who submitted your code (so Richard can easily find it).
3. A clear explanation of what command-line arguments your project.py file takes.
4. A list of the different code files that together make up your project and, for each file, a single
sentence capturing that file’s purpose in the overall project.
5. A paragraph giving a high-level summary of your overall compositional approach.
(Optional) any additional interesting details you’d like to share about your approach or how you implemented it.

# Game-of-Life-Music
Sonification of the Game of Life

# Project Group
Paul Hickey, phicke03, [TODO, who submits]
Rowan Shigeno, rshige01, [TODO, who submits]
Patrice Pinardo, ppinar01 [TODO, who submits]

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
    - requirements.txt: The Python packages needed to run the project 
    (numpy, scipy, scikit-learn, mido, matplotlib).


# Algorithm overview:
1. Advance one step/ frame in the Game of Life. Each step corresponds to 1 measure of duration in the output piece.
2. Within the grid snapshot representing a step in the Game of Life, the y coordinate of a cell denotes
pitch across n notes of a predetermined scale (higher y position is higher pitch), with each row of cells
all having the same pitch. x position denotes time, which is relative to the ragion of space occupied by critters.
This means a grid state with a small region of activated cells will play melodies slower than one with activated
cells spread out horizontally.
3. Form clusters across all the activated cells via agglomerative (heirarchical) clustering, such that all touching pixels (diagonal included) are in the same cluster. Assign instruments to each cluster depending on cluster shape, density, and height of the grid.
4. For each cluster of cells left to right across grid, we create a 2 voice melody (of the same instrument) from the highest and lowest activated cells in that cluster at each vertical slice, which sonifies the countour of the cluster. This  moves left to right across the cluster.

# Additional Details
1. Distance between two cells is caculated using Chebyshev distance.
2) Distance between the two groups is the distance between their closest pair of cells.

