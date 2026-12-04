import json, sys, wave
import numpy as np

d = sys.argv[1]
ev = json.load(open(f"{d}/events.json"))
SR, DUR = 44100, ev["dur"]
N = SR * DUR
t = np.arange(N) / SR
out = np.zeros((N, 2))
rng = np.random.default_rng(1)

def env(start, attack, decay, n):
    x = np.arange(n) / SR
    return np.minimum(x / max(attack, 1e-4), 1) * np.exp(-x / decay)

def add(sig, at, pan=0.0):
    i = int(at * SR); j = min(N, i + len(sig))
    if i >= N: return
    s = sig[: j - i]
    out[i:j, 0] += s * (1 - pan) ; out[i:j, 1] += s * (1 + pan)

def lowpass(x, a):
    y = np.empty_like(x); acc = 0.0
    for k in range(len(x)):
        acc += a * (x[k] - acc); y[k] = acc
    return y

# ominous drone across whole piece (minor feel), fades in, cuts during jump flash
drone = (np.sin(2*np.pi*55*t) + 0.6*np.sin(2*np.pi*65.4*t) + 0.4*np.sin(2*np.pi*82.4*t + np.sin(t*0.5)))
drone *= 0.12 * (0.7 + 0.3*np.sin(2*np.pi*0.25*t)) * np.clip(t/2, 0, 1)
drone *= np.where((t > 24.6) & (t < 25.4), 0.2, 1)
out += drone[:, None]

# heartbeat pulse for the dying star (0-9s)
for b in np.arange(0.4, 9, 0.85):
    n = int(0.35*SR); x = np.arange(n)/SR
    thump = np.sin(2*np.pi*48*x) * env(0, 0.005, 0.09, n) * 0.55
    add(thump, b); add(thump*0.6, b + 0.22)

# rising strings-ish pad for fleet reveal (9-14)
seg = (t > 9) & (t < 14.2)
pad = sum(np.sin(2*np.pi*f*t) for f in (220, 277.2, 329.6, 440)) * 0.035
out += (pad * seg * np.clip((t-9)/3, 0, 1))[:, None]

# lasers: descending chirps
for L in ev["lasers"]:
    n = int(0.18*SR); x = np.arange(n)/SR
    f0, f1 = (1800, 500) if L["friendly"] else (1100, 250)
    ph = 2*np.pi*np.cumsum(np.linspace(f0, f1, n))/SR
    add(np.sign(np.sin(ph)) * env(0, 0.002, 0.05, n) * 0.07, L["t"], rng.uniform(-0.5, 0.5))

# explosions: filtered noise + sub boom
for B in ev["booms"]:
    n = int(1.6*SR); x = np.arange(n)/SR
    noise = lowpass(rng.standard_normal(n), 0.08) * 2.2
    boom = noise * env(0, 0.004, 0.35, n) + np.sin(2*np.pi*(60 - 30*x)*x) * env(0, 0.003, 0.4, n)
    add(boom * 0.45 * B["size"], B["t"], rng.uniform(-0.4, 0.4))

# hyperspace whoosh build (21 -> 24.6) then impact
n = int((ev["flash"] - ev["jump"])*SR); x = np.arange(n)/SR
w = lowpass(rng.standard_normal(n), 0.15) * (x/x[-1])**2 * 0.9
w += np.sin(2*np.pi*np.cumsum(np.linspace(80, 900, n))/SR) * (x/x[-1])**2 * 0.15
add(w, ev["jump"])
n = int(2.5*SR); x = np.arange(n)/SR
add((lowpass(rng.standard_normal(n), 0.05)*2 + np.sin(2*np.pi*40*x)) * env(0, 0.002, 0.7, n) * 0.6, ev["flash"])

# eye reveal: dissonant cluster + tremolo
seg = t > ev["eye"]
eye = (np.sin(2*np.pi*98*t) + np.sin(2*np.pi*103.8*t) + 0.5*np.sin(2*np.pi*196*t)) * (0.5+0.5*np.sin(2*np.pi*6*t))
out += (eye * 0.07 * seg * np.clip((t-ev["eye"])/1.5, 0, 1))[:, None]
# end sting at title card
n = int(2*SR); x = np.arange(n)/SR
add(sum(np.sin(2*np.pi*f*x) for f in (110, 164.8, 220)) * env(0, 0.01, 0.8, n) * 0.18, 28.2)

# master: fade out, normalize, soft clip
out *= np.clip((DUR - t)/0.8, 0, 1)[:, None]
out = np.tanh(out / np.max(np.abs(out)) * 1.4) * 0.9
pcm = (out * 32767).astype(np.int16)
with wave.open(f"{d}/audio.wav", "wb") as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes(pcm.tobytes())
print("audio ok")
