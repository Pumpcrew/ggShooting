"""Weapon budget tool — reference implementation (Character & Weapon Archetypes F2).

Offline only. Uses the Damage F1/F2 integer rules, the one-Fire cap and the Turn Delay
hit discount on flat ground (approximate landing points). The shipping tool must run the real
core Ballistics/Damage code on a flat test arena and store a golden CSV (Archetypes AC).

Run: python3 budget_reference.py   (seed 7, 20,000 trials; prints the F2 Output Range table)
"""
import math, random

N, NUM = 2, 20                 # 1:1, damage scale x10
RANGE, POWER = 100.0, 60.0      # reference range (m) and power
TANK_R, CY = 3000, 1500         # hit sphere radius and centre height (mm)
CAP = 1250                      # standard target (2,500) MISS one-Fire cap
SIGMAS, SEED, TRIALS = (2, 4, 7), 7, 20000
E_TARGET = 3.6
HP_BP = {'light': 8500, 'standard': 10000, 'heavy': 11500}

def falloff(hmm, rmm):
    d = math.isqrt(hmm * hmm + CY * CY)
    if d < TANK_R:
        return 10000
    ds = d - TANK_R
    return 0 if ds >= rmm else 10000 - (2 * 5000 * ds + rmm) // (2 * rmm)

def shell_damage(b, fbp):
    if fbp == 0:
        return 0
    p, q = b * NUM * fbp, N * 10000
    return max(1, (2 * p + q) // (2 * q))

def fire(w, ox, oz):
    total = 0
    for daz, _dang, dpow, _delay in w['pattern']:
        x = ox + RANGE * math.tan(math.radians(daz / 10))
        z = oz + RANGE * 2 * (dpow / 10) / POWER
        hmm = int(round(math.hypot(x, z) * 1000))
        if 'beam' in w:
            fbp = 10000 if hmm < int(round(w['beam'] * 1000)) else 0
        else:
            fbp = falloff(hmm, int(round(w['R'] * 1000)))
        total += shell_damage(w['B'], fbp)
    return total

def evaluate(w, sigma):
    rng = random.Random(SEED)
    dmg = delay = 0
    for _ in range(TRIALS):
        d = min(fire(w, rng.gauss(0, sigma), rng.gauss(0, sigma)), CAP)
        c = w['cost']
        delay += c - ((2 * c * 2000 + 10000) // 20000) if d > 0 else c
        dmg += d
    return dmg / TRIALS, dmg / delay

METEOR = [(da, 0, dp, 3 * i) for i, (dp, da) in enumerate((dp, da) for dp in (-20, 20) for da in (-40, -13, 13, 40))]
ROSTER = {
    'Nova': ('light', [
        dict(name='Scatter Missile', B=8, R=5, cost=60, pattern=[(0,0,0,0), (-30,0,-15,0), (30,0,15,0), (-15,0,8,0), (15,0,-8,0)]),
        dict(name='Twin Heavy Missile', B=23, R=5, cost=80, pattern=[(-15,0,0,0), (15,0,0,6)]),
        dict(name='Meteor Rain', B=17, R=6, cost=110, pattern=METEOR)]),
    'Titan': ('heavy', [
        dict(name='Heavy Shell', B=20, R=7, cost=60, pattern=[(0,0,0,0)]),
        dict(name='Piercer Shell', B=32, R=5, cost=80, pattern=[(0,0,0,0)]),
        dict(name='Giga Impact', B=37, R=12, cost=110, pattern=[(0,0,0,0)])]),
    'Lumen': ('standard', [
        dict(name='Photon Beam', B=46, beam=3.5, cost=60, pattern=[(0,0,0,0)]),
        dict(name='Hyper Beam', B=56, beam=4.0, cost=80, pattern=[(0,0,0,0)]),
        dict(name='Prism Burst', B=44, beam=3.5, cost=110, pattern=[(0,0,0,0), (-20,0,0,0), (20,0,0,0)])]),
    'Sylva': ('light', [
        dict(name='Bolt Arrow', B=35, R=3.5, cost=60, pattern=[(0,0,0,0)]),
        dict(name='Heavy Bolt', B=47, R=4, cost=80, pattern=[(0,0,0,0)]),
        dict(name='Triple Arrow', B=42, R=3.5, cost=110, pattern=[(0,0,-20,0), (0,0,0,0), (0,0,20,0)])]),
}

if __name__ == '__main__':
    for char, (frame, weapons) in ROSTER.items():
        target = E_TARGET * 10000 / HP_BP[frame]
        base = None
        for w in weapons:
            r = [evaluate(w, s) for s in SIGMAS]
            eff = sum(e for _, e in r) / 3
            shot = r[1][0]
            base = base or (eff, shot)
            print(f"{char:6} {w['name']:19} B{w['B']:3} eff {eff:.2f} "
                  f"({' / '.join(f'{e:.2f}' for _, e in r)}) x{eff/base[0]:.2f}  shot {shot:.0f} x{shot/base[1]:.2f}  target {target:.2f}")
