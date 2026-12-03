# Game-of-Life-Music
Sonification of the Game of Life

# Things to include in README:
1. List the names and UTLNs of everyone in your final project group. Specifically call out the UTLN
2. of the group member who submitted your code (so Richard can easily find it).
3. A clear explanation of what command-line arguments your project.py file takes.
4. A list of the different code files that together make up your project and, for each file, a single
sentence capturing that file’s purpose in the overall project.
5. A paragraph giving a high-level summary of your overall compositional approach.
(Optional) any additional interesting details you’d like to share about your approach or how you
implemented it.

# Algorithm overview:
1. Advance one step in the Game of Life on an n x n grid.  Each step corresponds to 2 measures of
duration in the output piece.
2. Within the grid snapshot representing a step in the Game of Life, the y coordinate of a cell denotes
pitch across n notes of a predetermined scale (higher y position is higher pitch), with each row of cells
all having the same pitch.  x position denotes time: so each column of cells is 2/n of a measure.
3. Form clusters across all the activated cells via agglomerative (heirarchical) clustering.  Assign
instruments to each cluster depending on cluster size and overall pitch.
4. For each cluster of cells left to right across grid, we capture the bottommost and topmost cells within
each column intersecting the cluster as a musical interval, moving left to right across the cluster.
