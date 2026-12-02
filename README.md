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
1. Advance one step in the Game of Life.  Each step is 2 measures.  y position denotes pitch.
2. Form clusters across all the activated cells. 
3. For each cluster of cells left to right in x position, we play intervals corresponding to the
bottom and top cells of each vertical slice of the cluster, moving left to right across the cluster.
