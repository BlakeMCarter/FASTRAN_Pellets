"""Mac: python3 show.py RUN   (RUN = results/ from pull.sh)
profiles.png/pdf: ne, Te, Ti at the start of the TGLF loop (end of the H98 initialisation), after each loop step, final.
convergence.png/pdf: FASTRAN's residuals per iteration in each loop step (transport_conv_<k>.dat, else xfastran_<k>.log)
density.png/pdf: step 1, iterations 0 and 1: ne, TGLF particle diffusivity D_n and flux (transport_conv_0.dat)
Line style: solid, thick = that FASTRAN call converged (last iteration meets ERROR_* for every SOLVE_* channel in
infastran_<k>.used); dashed = not converged; H98 start dotted.
summary.txt: 0-D results next to published UCR-P and the Section 2 run, iterations per step, last residuals."""
import glob
import os
import re
import sys
import netCDF4
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RUN = sys.argv[1]
PUB = dict(H98=0.85, Pfus=804.0, Q=27.2, Wth=253.0, betaN=1.83, nebar=23.73, ne0=27.09, Te0=27.45, Ti0=20.52, q0=0.9)
SEC2 = dict(H98=0.852, Pfus=740, Q=24.7, Wth=248, betaN=1.72, nebar=23.6, ne0=27.8, Te0=29.9, Ti0=21.0, q0=0.973)
RES_DIR = glob.glob(os.path.join(RUN, '**', 'simulation_results', 'fastran_tr_fastran_*'), recursive=True)[0]
num = lambda f: int(re.findall(r'_(\d+)\.[a-z]+$', f)[0])
steps = sorted(glob.glob(os.path.join(RES_DIR, 'fastran_*.nc')), key=num)
ds = [netCDF4.Dataset(f) for f in steps]
g = lambda d, k, i=-1: np.array(d[k][i], dtype=float)
rho = np.array(ds[0]['rho'][:], dtype=float)


def residuals(k):
    """list of dicts (one per iteration) with res_e, res_i, res_n"""
    f = os.path.join(RES_DIR, 'transport_conv_%d.dat' % k)
    pat = r'res_(\w)=\s*([-+.\deE]+|nan|-?inf)'
    if os.path.exists(f):
        lines = [l for l in open(f) if re.match(r'#\s*step\s+\d+\s+iter', l)]
    else:
        lines = [l for l in open(os.path.join(RES_DIR, 'xfastran_%d.log' % k)) if re.match(r'\s*(relax|iter)\s+\d+:', l)]
    return [dict((a, float(b)) for a, b in re.findall(pat, l)) for l in lines]


def converged(k):
    """FASTRAN call k: last iteration meets ERROR_X for every solved channel"""
    r, u = residuals(k), open(os.path.join(RES_DIR, 'infastran_%d.used' % k)).read()
    ok = bool(r)
    for ch, so in (('e', 'TE'), ('i', 'TI'), ('n', 'NE'), ('v', 'V')):
        if r and int(re.search(r'^\s*SOLVE_%s\s*=\s*(\d+)' % so, u, re.M).group(1)):
            ok &= r[-1].get(ch, np.inf) < float(re.search(r'^\s*ERROR_%s\s*=\s*(\S+)' % ch.upper(), u, re.M).group(1))
    return ok


CV = [converged(k) for k in range(len(ds))]
ls = lambda k, lw: dict(ls='-', lw=lw + 0.8) if CV[k] else dict(ls='--', lw=lw)

# ---- 0-D
d = ds[-1]
pfus = 5 * (float(g(d, 'pfuse')) + float(g(d, 'pfusi')))
paux = sum(float(g(d, k)) for k in ('pnbe', 'pnbi', 'prfe', 'prfi'))
res = dict(H98=g(d, 'tauth') / g(d, 'tau98'), Pfus=pfus, Q=pfus / paux, Wth=g(d, 'we') + g(d, 'wi'), betaN=g(d, 'betan'),
           nebar=g(d, 'nebar'), ne0=g(d, 'ne')[0], Te0=g(d, 'te')[0], Ti0=g(d, 'ti')[0], q0=g(d, 'q')[0])
L = ['UCR-P, Rhea config, FASTRAN 1.1, TGLF SAT0 (final = output of loop step %d)' % (len(ds) - 1),
     '%-7s %10s %10s %10s' % ('', 'SAT0', 'Section 2', 'published')]
L += ['%-7s %10.3g %10.3g %10.3g' % (k, float(res[k]), SEC2[k], PUB[k]) for k in PUB]
L += ['', 'step  iterations  res_e(last)  res_i(last)  res_n(last)  ne0_in -> out   Te0_in -> out   Ti0_in -> out  converged']
R = [residuals(k) for k in range(len(ds))]
for k, (r, d) in enumerate(zip(R, ds)):
    last = r[-1] if r else {}
    L.append('%4d  %10d  %11.2e  %11.2e  %11.2e  %5.1f -> %5.1f   %5.1f -> %5.1f   %5.1f -> %5.1f' % (
        k, len(r), last.get('e', np.nan), last.get('i', np.nan), last.get('n', np.nan),
        g(d, 'ne', 0)[0], g(d, 'ne')[0], g(d, 'te', 0)[0], g(d, 'te')[0], g(d, 'ti', 0)[0], g(d, 'ti')[0]) +
        '  %s' % ('yes' if CV[k] else 'no'))
open(os.path.join(RUN, 'summary.txt'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))

# ---- profiles
fig, ax = plt.subplots(1, 3, figsize=(9, 2.8), layout='constrained')
for a, k, lab, col in zip(ax, ('ne', 'te', 'ti'), ('$n_e$ [$10^{19}$ m$^{-3}$]', '$T_e$ [keV]', '$T_i$ [keV]'),
                          ('#257de0', '#f47230', '#2a9d5c')):
    for j, d in enumerate(ds[:-1]):
        a.plot(rho, g(d, k), color='#b0b0b0', **ls(j, 1), label='loop steps 1-%d' % (len(ds) - 1) if j == 0 else None)
    a.plot(rho, g(ds[-1], k), color=col, **ls(len(ds) - 1, 2), label='final (step %d)' % len(ds))
    a.plot(rho, g(ds[0], k, 0), color='#333333', lw=1.4, ls=':', label='H98 start')
    a.set_ylabel(lab)
    a.set_xlabel(r'$\rho$')
    a.set_xlim(0, 1)
    a.set_ylim(0, None)
    a.grid(color='#e6e6e6', lw=0.5)
    a.spines[['top', 'right']].set_visible(False)
ax[0].legend(frameon=False, fontsize=7)
ax[1].plot([], [], color='#555555', ls='-', lw=2.8, label='converged')
ax[1].plot([], [], color='#555555', ls='--', lw=2, label='not converged')
ax[1].legend(frameon=False, fontsize=7)
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(RUN, 'profiles.' + ext), dpi=150)

# ---- convergence
fig, ax = plt.subplots(figsize=(9, 2.6), layout='constrained')
x0 = 0
for k, r in enumerate(R):
    x = x0 + np.arange(len(r))
    for ch, col in (('e', '#f47230'), ('i', '#2a9d5c'), ('n', '#257de0')):
        y = np.array([abs(it.get(ch, np.nan)) for it in r])
        if np.any(np.isfinite(y) & (y > 0)):
            ax.semilogy(x, np.where(y > 0, y, np.nan), color=col, lw=1.5, marker='o', ms=2.5,
                        label='res$_%s$' % ch if k == 0 else None)
    ax.axvline(x0 - 0.5, color='#cccccc', lw=0.8)
    ax.text(x0 + 0.2, 1, 'step %d' % (k + 1), transform=ax.get_xaxis_transform(), va='top', fontsize=7, color='#555555')
    x0 += len(r)
ax.set_xlabel('FASTRAN iteration (all loop steps in sequence)')
ax.set_ylabel('residual')
ax.grid(color='#e6e6e6', lw=0.5)
ax.spines[['top', 'right']].set_visible(False)
ax.legend(frameon=False, fontsize=8, loc='upper right')
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(RUN, 'convergence.' + ext), dpi=150)


def conv_blocks(k):
    """transport_conv_<k>.dat: list of dicts column -> array, one per iteration"""
    out, hdr = [], None
    for l in open(os.path.join(RES_DIR, 'transport_conv_%d.dat' % k)):
        if l.startswith('# step'):
            out.append([])
        elif l.startswith('# k'):
            hdr = l[1:].split()
        elif l.strip() and out:
            out[-1].append([float(v) for v in l.split()])
    return [dict(zip(hdr, np.array(b).T)) for b in out]


if os.path.exists(os.path.join(RES_DIR, 'transport_conv_0.dat')):
    b = conv_blocks(0)
    fig, ax = plt.subplots(1, 3, figsize=(10, 3), layout='constrained')
    for it, col, ls in ((0, '#333333', '--'), (1, '#257de0', '-')):
        r = b[it]
        lab = 'iteration %d' % it
        ax[0].plot(r['rho_n'], r['ne'], color=col, ls=ls, lw=2, label=lab)
        ax[1].plot(r['rho_n'], r['turb_n'], color=col, ls=ls, lw=2, label=lab)
        ax[2].plot(r['rho_n'], r['fluxn_turb'], color=col, ls=ls, lw=2, label=lab)
    for a, yl in zip(ax, ('$n_e$ [$10^{19}$ m$^{-3}$]', 'TGLF $D_n$ [m$^2$/s]', r'TGLF $\Gamma_n$ (transport_conv.dat units)')):
        a.axhline(0, color='#999999', lw=0.6)
        a.set_xlabel(r'$\rho$')
        a.set_ylabel(yl)
        a.set_xlim(0, 1)
        a.grid(color='#e6e6e6', lw=0.5)
        a.spines[['top', 'right']].set_visible(False)
    ax[0].set_ylim(0, None)
    ax[0].legend(frameon=False, fontsize=9)
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(RUN, 'density.' + ext), dpi=150)
