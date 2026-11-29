# draw.py - interactive matplotlib grid editor
# Tufts CS150
# Paul, Rowan, Patrice 11/17/2026

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import sys


# draw() makes an interactive plot for graph drawing
# Function Inputs:
#   savefile: name of a file to load data from, None if making a new array
#   shape:    (int, int) tuple giving dimensions of the new grid to use,
#             only works if savefile is None
#
# User Inputs:
#   w -> prompts user to enter a file to save the drawing as
#        a 2D numpy array of Booleans
#   TODO r -> runs GoL simulation
# 
def draw(savefile, shape):
    if savefile is None:
        start_grid = np.full(shape, False)
    else:
        with open(savefile, 'rb') as f:
            start_grid = np.load(f)

    plt.ion()
    fig, ax = plt.subplots()
    ax.set_axis_off()
    im = ax.imshow(start_grid.T, vmin=0, vmax=1, 
                   cmap=ListedColormap(['whitesmoke', 'black']))

    def save_drawing():
        fname = input("Specify file to save to:\n")
        with open(fname,"wb") as f:
            np.save(f, start_grid)
        print(f"Saved as {fname}")
    
    def onClick(event):
        x = round(event.xdata)
        y = round(event.ydata)
        start_grid[x,y] = not start_grid[x,y]
        im.set_data(start_grid.T)
        # im.autoscale() # this fixes colors if empty

    def onKey(event):
        if 'w' in event.key:
            save_drawing()

    cid = fig.canvas.mpl_connect('key_press_event', onKey)
    cid = fig.canvas.mpl_connect('button_press_event', onClick)
    while len(plt.get_fignums()) > 0:
        plt.pause(0.1)

if __name__ == '__main__':
    filename = None
    shape = (25, 25)
    if ('-i' in sys.argv):
        filename = sys.argv[sys.argv.index('-i') + 1]
    if ('-d' in sys.argv):
        idx = sys.argv.index('-d')
        shape = (int(sys.argv[idx+1]), int(sys.argv[idx+2]))
    draw(filename, shape)