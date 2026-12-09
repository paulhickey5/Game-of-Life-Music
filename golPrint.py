import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import numpy as np

# Suppose `arrays` is a 3D array of shape (num_frames, height, width)
# or a list of 2D arrays of matching shape.

def printGif(history, states, fname, bpm):
    frames = []
    for step in range(len(states)):
        im = np.zeros(states[0].shape)
        for crit in history[step].critters:
            im[*crit.points.T] = crit.color
        im = np.ma.masked_where(np.logical_not(states[step]), im)
        frames.append(im)

    fig, ax = plt.subplots()
    im = ax.imshow(frames[0], animated=True, cmap="gist_rainbow", vmin=0, vmax=1)
    ax.set_axis_off()

    def update(frame_idx):
        im.set_data(frames[frame_idx])
        return [im]

    # one generation = one measure = 4 beats
    seconds_per_frame = 240 / bpm
    fps = 1 / seconds_per_frame   # same as bpm / 240

    ani = FuncAnimation(fig, update, frames=len(frames), blit=True,
        interval=1000 * seconds_per_frame)
    writer = PillowWriter(fps=fps)
    ani.save(fname, writer=writer)

    plt.close(fig)
