# draw.py - interactive matplotlib grid editor
# Tufts CS150
# Paul, Rowan, Patrice 11/17/2026

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import sys
import argparse


# draw() makes an interactive plot for graph drawing
# Function Inputs:
#   savefile: name of a file to load data from, None if making a new array
#   shape:    (int, int) tuple giving dimensions of the new grid to use,
#             only works if savefile is None
#
# User Inputs:
#   w -> prompts user to enter a file to save the drawing as
#        a 2D numpy array of Booleans
# 
def draw(savefile, shape):
    if savefile is None:
        start_grid = np.full(shape, False)
    else:
        with open(savefile, 'rb') as f:
            start_grid = np.load(f, allow_pickle=False).astype(bool)

    if start_grid.ndim != 2 or min(start_grid.shape) < 1:
        raise ValueError("Expected a nonempty rectangular 2D grid")
    plt.ion()
    fig, ax = plt.subplots()
    ax.set_axis_off()
    im = ax.imshow(start_grid, origin="upper", vmin=0, vmax=1, 
                   cmap=ListedColormap(['whitesmoke', 'black']))

    def save_drawing():
        fname = input("Specify file to save to:\n")
        with open(fname,"wb") as f:
            np.save(f, start_grid)
        print(f"Saved as {fname}")
    
    def onClick(event):
        # ignore clicks outside the drawing axes.
        if event.inaxes != ax or event.xdata is None or event.ydata is None:
            return
        x = round(event.xdata)
        y = round(event.ydata)
        if not (0 <= y < start_grid.shape[0] and 0 <= x < start_grid.shape[1]):
            return
        start_grid[y,x] = not start_grid[y,x]
        im.set_data(start_grid)
        fig.canvas.draw_idle()

    def onKey(event):
        if event.key == 'w':
            save_drawing()

    key_cid = fig.canvas.mpl_connect('key_press_event', onKey)
    cid = fig.canvas.mpl_connect('button_press_event', onClick)
    while len(plt.get_fignums()) > 0:
        plt.pause(0.1)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Draw a Life grid; press w to save')
    parser.add_argument('-i', help='Load a saved NumPy grid')
    parser.add_argument('-d', nargs=2, type=int, default=(22,20), metavar=('ROWS','COLS'))
    args = parser.parse_args()
    draw(args.i, tuple(args.d))

