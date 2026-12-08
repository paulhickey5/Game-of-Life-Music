"""Game of Life simulation extracted from gol.ipynb.

All arrays use grid[row, column] = grid[y, x], row zero at the top.
"""
import numpy as np
from scipy.ndimage import convolve


class GOL:
    def __init__(self, start_grid, is_torus=False):
        # Copy the initial grid so later edits to the caller's grid cannot change history.
        grid = np.asarray(start_grid, dtype=bool)
        if grid.ndim != 2 or min(grid.shape) < 1:
            raise ValueError("Expected a nonempty rectangular 2D grid")
        self.states = [grid.copy()]
        self.torus = is_torus
        # Count the eight Moore neighbors, excluding the center cell.
        self.kernel = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]])

    def step(self):
        # Finite dead boundaries by default; optional wraparound for standalone experiments.
        curr = self.states[-1]
        edge = 'wrap' if self.torus else 'constant'
        neighbors = convolve(curr.astype(int), self.kernel, mode=edge, cval=0)
        # Conway B3/S23: birth at 3 neighbors, survival at 2 or 3.
        next_state = (neighbors == 3) | ((neighbors == 2) & curr)
        self.states.append(next_state)
        return next_state

    def simulate(self, numsteps=50):
        # Unlike the notebook version, actually execute numsteps updates.
        # The returned history includes the initial state, so a fresh simulation
        # with numsteps=50 returns 51 snapshots.
        if not isinstance(numsteps, (int, np.integer)) or numsteps < 0:
            raise ValueError("numsteps must be a nonnegative integer")
        for _ in range(numsteps):
            self.step()
            if not np.any(self.states[-1]): # end early if empty grid
                break
        return self.states

# Original notebook simulation method (replaced above):
# def simulate(self, numsteps=50):
#     edge = 'wrap' if self.torus else 'constant'
#     curr_state = self.states[-1]
#     neibrs = sci.ndimage.convolve(curr_state.astype(int), self.kernel, mode=edge)
#     next_state = np.logical_or(neibrs == 3, np.logical_and(neibrs == 2, curr_state))
#     self.states = np.append(self.states, next_state[np.newaxis,:,:], axis=0)
