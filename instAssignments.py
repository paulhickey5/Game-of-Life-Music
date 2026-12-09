# instAssignments.py
# This file contains arrays of constructors for instantiating new Music21
# Instruments, each sorted based (loosely) on frequency range.
import music21 as m21

# Pitched Instruments
PIANOISH = [
    m21.instrument.Piano,
    m21.instrument.Organ,
    m21.instrument.Harp,
    m21.instrument.Clavichord
]
PITCHEDPERC = [
    m21.instrument.Timpani,
    m21.instrument.TubularBells,
    m21.instrument.Marimba,
    m21.instrument.Glockenspiel
]
PLUCKED = [
    m21.instrument.AcousticBass,
    m21.instrument.AcousticGuitar,
    m21.instrument.Banjo,
    m21.instrument.Mandolin
]
ORCHSTR = [
    m21.instrument.Bass,
    m21.instrument.Violoncello,
    m21.instrument.Viola,
    m21.instrument.Violin
]
BRASS = [
    m21.instrument.Tuba,
    m21.instrument.Trombone,
    m21.instrument.Saxophone,
    m21.instrument.Trumpet
]
AIRY = [
    m21.instrument.Oboe,
    m21.instrument.Vocalist,
    m21.instrument.Clarinet,
    m21.instrument.Flute
]
