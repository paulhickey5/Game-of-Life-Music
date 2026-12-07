from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import sklearn as sk
from sklearn.cluster import AgglomerativeClustering
from sklearn.neighbors import KDTree

class Critter:
    def __init__(self, points:np.ndarray, dist:int):
        self.points = np.array(points, dtype=int)  # Each point is (row, column).
        self.size = len(points)
        self.dist = dist
        self.centroid = np.mean(points, axis=0)
        self.min = np.min(points, axis=0)
        self.max = np.max(points, axis=0)
        self.shape = [1,1] + self.max - self.min
        self.form = np.full(self.shape, False)
        self.form[tuple((points - self.min).T)] = True

        self.color = None
        self.instrument = None

    last_id = 0
    @classmethod
    def newID(cls):
        cls.last_id += 1
        return cls.last_id


    def newCritter(self, parent:Critter):
        self.parent = parent
        self.id = self.newID()

    def inheritCritter(self, crit:Critter):
        self.parent = crit.parent
        self.id = crit.id
        self.color = crit.color
        self.instrument = crit.instrument

class CritterList:
    def __init__(self, children:np.ndarray, distances:np.ndarray, points:np.ndarray, # old default was threshold=2 (Manhattan).
                 threshold=1):
        self.children = children
        self.distances = distances
        self.points = points
        self.threshold = threshold
        self.npoints = len(points)
        self.critters = []
        if self.npoints > 1:
            self._make_critters(self.distances[-1], 0, (2 * self.npoints) - 2)
        else:
            [self.critters.append(Critter([point], 0)) for point in self.points]

        self.centroids = [cr.centroid for cr in self.critters]
        # Keep Manhattan centroid distance for inheritance
        # old version was self.kdtree = sk.neighbors.KDTree(self.centroids, metric='l1')
        self.kdtree = KDTree(self.centroids, metric='l1') if self.centroids else None

    # make_critters makes a ~random ordered list of critters from an agglomerative clusteing tree
    # childs: children array from agglomerative clustering
    # dist: distances array from agglometative clustering
    def _make_critters(self, ldist, rdist, node):
        idx = node - self.npoints
        if idx < 0: self.critters.append(Critter([self.points[node]], ldist))
        elif self.distances[idx] <= self.threshold: 
            self.critters.append(Critter(self._getpoints(node), ldist))
        else:
            # no longer uses random tree order
            kids = self.children[idx]
            self._make_critters(self.distances[idx], ldist, kids[0])
            self._make_critters(ldist, rdist, kids[1])
        
    def _getpoints(self, node):
        if node >= self.npoints:
            kids = self.children[node - self.npoints]
            return [*self._getpoints(kids[0]), *self._getpoints(kids[1])]
        else:
            return [self.points[node]]

# TODO make clist from grid and match new critters to old ones
def cluster_grid(grid:np.ndarray, prevCrits = None):
    points = np.argwhere(grid)

    if len(points) >= 2:
        # Chebyshev <= 1 groups precisely the eight-neighbor connected cells.
        cmodel = AgglomerativeClustering(metric='chebyshev', 
                                                    linkage='single',
                                                    distance_threshold=0,
                                                    n_clusters=None)
        cmodel.fit(points)
        crits = CritterList(cmodel.children_, cmodel.distances_, points)
    elif len(points) == 1: crits = CritterList(None, None, points)
    else: return None 

    clist = crits.critters
    if prevCrits is None:
        [crit.newCritter(None) for crit in clist]
        return crits
        
    # remove duplicate critters
    parents = prevCrits.kdtree.query(crits.centroids, return_distance=False).flatten()
    sort = np.argsort([cr.size for cr in clist])[::-1]  # largest first

    _, indices = np.unique(parents[sort], return_index=True)
    inherits = np.full(parents.shape, False)
    inherits[sort[indices]] = True
    pastList = prevCrits.critters

    for i, crit in enumerate(clist):
        if inherits[i]:
            crit.inheritCritter(pastList[parents[i]])
        else:
            crit.newCritter(pastList[parents[i]])

    return crits
