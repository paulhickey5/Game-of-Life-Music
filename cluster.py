import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import sklearn as sk
import scipy as sci
import random

class Critter:
    next_id = 0
    def __init__(self, points, dist):
        self.points = points
        self.size = len(points)
        self.dist = dist
        self.color = None
        self.centroid = np.mean(points, axis=0)
        self.min = np.min(points, axis=0)
        self.max = np.max(points, axis=0)
        self.shape = [1,1] + self.max - self.min
        self.form = np.full(self.shape, False)
        self.form[tuple((points - self.min).T)] = True

    def newCritter(parent):
        pass

    def inheritCritter(crit):
        pass

class CritterList:
    def __init__(self, children, distances, points, threshold=2):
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
        self.kdtree = sk.neighbors.KDTree(self.centroids, metric='l1')


    # make_critters makes a ~random ordered list of critters from an agglomerative clusteing tree
    # childs: children array from agglomerative clustering
    # dist: distances array from agglometative clustering
    def _make_critters(self, ldist, rdist, node):
        idx = node - self.npoints
        if idx < 0: self.critters.append(Critter([self.points[node]], ldist))
        elif self.distances[idx] <= self.threshold: 
            self.critters.append(Critter(self._getpoints(node), ldist))
        else:
            # randomizes tree traversal order
            kids = self.children[idx][::random.choice([1,-1])]
            self._make_critters(self.distances[idx], ldist, kids[0])
            self._make_critters(ldist, rdist, kids[1])
        
    
    def _getpoints(self, node):
        if node >= self.npoints:
            kids = self.children[node - self.npoints]
            return [*self._getpoints(kids[0]), *self._getpoints(kids[1])]
        else:
            return [self.points[node]]


# TODO make clist from grid and match new critters to old ones
def cluster_grid(grid, prevCrits = None):
    points = np.argwhere(grid)

    if len(points) >= 2:
        cmodel = sk.cluster.AgglomerativeClustering(metric='l1', 
                                                    linkage='single',
                                                    distance_threshold=0,
                                                    n_clusters=None)
        cmodel.fit(points)
        crits = CritterList(cmodel.children_, cmodel.distances_, points)
    elif len(points == 1): crits = CritterList(None, None, points)
    else: return None

    clist = crits.critters
    if prevCrits == None:
        [crit.newCritter(None) for crit in clist]
        return crits

    # remove duplicate critters
    parents = prevCrits.query(crits.centroids, return_distance=False)
    sort = np.argsort([cr.size for cr in clist])

    _, indices = np.unique(parents[sort])
    inherits = np.full(parents.shape, False)
    inherits[indices] = True
    pastList = prevCrits.critters

    for i, crit in enumerate(clist):
        if inherits[i]:
            crit.inheritCritter(pastList[parents[i]])
        else:
            crit.newCritter(pastList[parents[i]])

    return crits
