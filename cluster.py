import numpy as np
import sklearn as sk
import instAssignments as inst
import random
GRIDHEIGHT = None

class Critter:
    def __init__(self, points: np.ndarray, grid_height):
        self.points = np.array(points, dtype=int).reshape(-1, 2)
        self.size = len(self.points)
        self.centroid = np.mean(self.points, axis=0)
        self.min = np.min(self.points, axis=0)
        self.max = np.max(self.points, axis=0)
        self.shape = [1, 1] + self.max - self.min
        self.form = np.full(self.shape, False)
        self.form[tuple((self.points - self.min).T)] = True
        self.grid_height = grid_height
        
        self.color = None
        self.instrument = None
        self.unpitched = False
        self.upInst = None
        self.oneShot = False

    def makeMelody(self):
        localPoints = self.points - self.min
        xs = localPoints[:, 1]
        ys = localPoints[:, 0]

        unique_x, inverse_idx = np.unique(xs, return_inverse=True)
        highs = np.array([np.min(ys[inverse_idx == i]) for i in unique_x],dtype=int)
        lows = np.array([np.max(ys[inverse_idx == i]) for i in unique_x],dtype=int)
        return highs, lows

    last_id = 0
    @classmethod
    def newID(cls):
        cls.last_id += 1
        return cls.last_id

    # Assign new instrument, color, id to critter without a parent
    def newCritter(self):
        self.unpitched = False
        self.id = self.newID()
        self._newPitchedInst()
        self.color = random.random()

    # Inherit some properties (id, color, instrument) from a parent critter
    def inheritCritter(self, crit:Critter):
        self.id = crit.id
        self.color = crit.color
        self.instrument = crit.instrument
        self.unpitched = crit.unpitched
        if (not self.unpitched) and np.array_equal(self.form, crit.form):
            self.unpitched = True
            if crit.unpitched:
                # retain the previous percussion instrument.
                self.upInst = crit.upInst
                self.oneShot = crit.oneShot
            else:
                # assign a new percussion instrument
                self._newUnpitched()
        else:
            # Return to the original pitched instrument
            self.unpitched = False
            self.upInst = None
            self.oneShot = False


def _instrumentIndex(self, instArr):
    # normalize vertical position to [0, 1].
    # 0 = bottom of grid, 1 = top of grid
    relative_pitch = 1 - (self.centroid[0] / max(self.grid_height - 1, 1))
    relative_pitch = np.clip(relative_pitch, 0, 1)
    return int(round(relative_pitch * (len(instArr) - 1)))

    
    # assign instrument based on properties of critter:
    # Properties: global height -> bassy vs high
    #             width/height  -> string, percussion, wind/brass
    #             density       -> subcategory of type
    def _newPitchedInst(self):
        # not sure which is height vs width and pitch
        height = self.shape[0]
        width = self.shape[1]
        density = self.size / (height * width)
        whRatio = width / height
        pitch = 1 - (self.centroid[0] / GRIDHEIGHT)
        if whRatio == 1: # pitched percussion
            if density < 0.5:
                instArr = inst.PIANOISH
            else:
                instArr = inst.PITCHEDPERC
        elif whRatio > 1: # Strings
            if density < 0.5:
                instArr = inst.PLUCKED
            else:
                instArr = inst.ORCHSTR
        else: # Winds
            if density < 0.5:
                instArr = inst.BRASS
            else:
                instArr = inst.AIRY

        index = int(pitch * len(instArr))
        self.instrument = instArr[index]()

    
    # Assign unpitched instrument based on properties of critter:
    def _newUnpitched(self):
        # not sure which is height vs width and pitch
        height = self.shape[0]
        width = self.shape[1]
        whRatio = width / height
        pitch = 1 - self.centroid[0] / GRIDHEIGHT
        if whRatio == 1: # One hit Instruments
            instArr = inst.ONESHOT
            self.oneShot=True
        elif whRatio > 1: # Classical Percussion
            instArr = inst.BANDPERC
            self.oneShot=False
        else: # Auxiliary/Latin Percussion
            instArr = inst.AUXPERC
            self.oneShot=False

        index = int(pitch * len(instArr))
        self.upInst = instArr[index]()


class CritterList:
    def __init__(self, points:np.ndarray, threshold=2):
        self.points = points
        self.grid_height = grid_height
        self.threshold = threshold
        self.npoints = len(points)
        self._make_critters()
        self.centroids = np.array([cr.centroid for cr in self.critters])
        self.kdtree = (sk.neighbors.KDTree(self.centroids)
            if len(self.centroids) > 0
            else None)
    

    # make_critters makes a ~random ordered list of critters from an
    # agglomerative clusteing tree.
    # 
    # childs: children array from agglomerative clustering
    # dist: distances array from agglometative clustering
    def _make_critters(self):
        if self.npoints == 0:
            self.critters = []
            return
        elif self.npoints == 1:
            self.critters = [Critter(self.points, self.grid_height)]
            return
        cmodel = sk.cluster.AgglomerativeClustering(
            metric='chebyshev',
            linkage='single',
            distance_threshold=self.threshold,
            n_clusters=None)
        labels = cmodel.fit_predict(self.points)
        self.critters = [
            Critter(self.points[labels == i],
                self.grid_height)
            for i in range(labels.max() + 1)]

# TODO make clist from grid and match new critters to old ones
def cluster_grid(grid:np.ndarray, prevCrits = None):
    points = np.argwhere(grid)
    global GRIDHEIGHT
    GRIDHEIGHT = grid.shape[0]
    if len(points) >= 1:
        crits = CritterList(points)
    else: return None

    crits = CritterList(points, grid.shape[0])
    if prevCrits is None:
        [crit.newCritter() for crit in clist]
        return crits

    # Separate critters that inherit from a parent versus newly created ones
    parents = prevCrits.kdtree.query(crits.centroids, return_distance=False).flatten()
    pastList = prevCrits.critters
    order = np.argsort([cr.size for cr in clist])[::-1] #Descending size order

    inherits = np.zeros(len(clist), dtype=bool) #boolean mask for crits with parents
    claimed_parents = set()

    for idx in order:
        parent_idx = parents[idx]
        if parent_idx not in claimed_parents:
            claimed_parents.add(parent_idx)
            inherits[idx] = True

    for i, crit in enumerate(clist):
        if inherits[i]:
            crit.inheritCritter(pastList[parents[i]])
        else:
            crit.newCritter()
    return crits

