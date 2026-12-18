# Excerpts from Lemo-Opuscar core/audio/sfx.py (MIT, see third_party/Lemo-MIT.txt)
import numpy as np
SR = 48000
def t_(d): return np.arange(int(round(d * SR))) / SR   # rounds the same way as noise(), so multiplying them doesn't fail on an off-by-one length
def env_exp(d, tau): return np.exp(-t_(d) / tau)
def norm(x, p=1.0): m = np.abs(x).max(); return x * (p / m) if m > 0 else x

def ding(v=1.0):
    d = 1.6; tt = t_(d)
    x = sum(a * np.sin(2 * np.pi * f * tt) * env_exp(d, tau) for f, a, tau in [(1318, 1, .6), (2637, .5, .35), (3951, .3, .2), (1976, .25, .5), (5274, .15, .1)])
    return norm(x) * v


def pop(v=1.0):
    d = .18; tt = t_(d); f = 500 + 1400 * tt / d
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(d, .05)) * v


