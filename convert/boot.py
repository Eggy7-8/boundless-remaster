"""The logo shown when the game starts: its pictures (art/boot, our own) and its sound, made here. Needs nothing from the ROM. The film itself: Source/Remaster/Boot.cpp."""
import shutil, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).parent.parent; RATE = 32728      # USpeaker::RATE
SLAM, SWEEP, BURST = 0.45, 0.75, 1.55                  # as in Boot.cpp
for f in ('bound', 'less', 'fill'): shutil.copy(ROOT / 'art/boot' / f'{f}.png', ROOT / 'extracted/ui' / f'boot_{f}.png')

long = 4.2; t = np.arange(int(long*RATE))/RATE; mix = np.zeros((len(t), 2)); luck = np.random.default_rng(5)
def add(at, sound, left=1., right=1.):
    i = int(at*RATE); n = min(len(sound), len(t) - i); mix[i:i + n] += sound[:n, None]*(left, right)
def soft(x, n): return np.convolve(x, np.ones(n)/n, 'same')
def thump(power, low, fall):      # a drum whose pitch drops
    u = t[:int(1.2*RATE)]; return power*np.sin(2*np.pi*(low*u + low*1.8/18*(1 - np.exp(-18*u))))*np.exp(-fall*u)
noise = luck.uniform(-1, 1, len(t))
u = t[:int(.4*RATE)]; add(SLAM - .3, .30*soft(noise[:int(.3*RATE)], 9)*np.linspace(0, 1, int(.3*RATE))**3, 1, .5)      # it rushes in
add(SLAM, thump(.75, 52, 7)); add(SLAM, .35*soft(noise[:len(u)], 3)*np.exp(-38*u))
for i in range(5): add(SWEEP + i*.06, .13*np.sin(2*np.pi*(1180 + 130*i)*u)*np.exp(-45*u), 1 - i*.12, .5 + i*.12)      # the five letters
rise = int(.42*RATE); r = np.linspace(0, 1, rise); add(BURST - .42, .22*soft(noise[:rise], 5)*r**2.5 + .10*np.sin(2*np.pi*(110*r + 130*r**2)*.42)*r**2)
add(BURST, thump(.95, 46, 4)); add(BURST, .45*soft(noise[:len(u)], 2)*np.exp(-22*u))
v = t[:int(2.6*RATE)]
for k, note in enumerate((130.81, 196.00, 293.66, 392.00, 587.33)):      # an open chord, wide, that rings out
    for side in (0, 1):
        f = note*(1 + (.0016 if side else -.0016)); s = sum(np.sin(2*np.pi*f*h*v + k)/h**1.7 for h in range(1, 7))*np.minimum(1, v/.012)*np.exp(-(1.25 + .18*k)*v)*.085; add(BURST, s, 1 - side, side)
mix *= np.minimum(1, (long - t)/.4)[:, None]; mix = np.tanh(mix*1.1)*.62
assert .3 < abs(mix).max() < .7 and abs(mix[:int(.1*RATE)]).max() < .01 and abs(mix[-1]).max() < .001
with wave.open(str(ROOT / 'extracted/sound/90000.wav'), 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((mix*32767).astype('<i2').tobytes())
print('logo: 3 pictures,', long, 'seconds of sound')
