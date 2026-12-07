"""Mac: python3 plot_cont.py RES RES_CONT   (results/ of run.sh, results_cont/ of run_cont.sh)
Each continued case = its 5 main-loop steps in RES followed by the steps in RES_CONT (restart from step 5's state).
RES_CONT/history.png/pdf:     ne, Te, Ti on axis after every loop step (no pellet: 5 steps, for reference)
RES_CONT/profiles.png/pdf:    ne, Te, Ti after the last step, each radius
RES_CONT/convergence.png/pdf: FASTRAN residuals per iteration, all steps in sequence
RES_CONT/summary.txt:         final axis values and last residuals
Line style: solid, thick = that FASTRAN call converged (last iteration meets ERROR_* for every SOLVE_* channel in
infastran_<k>.used); dashed = not converged. Points: filled / open."""
import glob
import os
import re
import sys
import netCDF4
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size': 11})

RES, CONT = sys.argv[1], sys.argv[2]
TR = 'fastran_tr_fastran_*'
COL = '#257de0'
key = lambda x: int(re.findall(r'_(\d+)\.[a-z]+$', x)[0])


def calls(root, c):
    """per FASTRAN call: (axis ne, te, ti, final profiles, residual rows, converged)"""
    d = glob.glob(os.path.join(root, c, 'SCAN', 'simulation_results', TR))
    if not d:
        return []
    out = []
    for f in sorted(glob.glob(os.path.join(d[0], 'fastran_*.nc')), key=key):
        k = key(f)
        n = netCDF4.Dataset(f)
        prof = {q: np.array(n[q][-1], dtype=float) for q in ('ne', 'te', 'ti')}
        prof['rho'] = np.array(n['rho'][:], dtype=float)
        tc = open(os.path.join(d[0], 'transport_conv_%d.dat' % k)).read()
        r = np.array(re.findall(r'^# step .*?res_e=(\S+) res_i=(\S+) res_n=(\S+)', tc, re.M), dtype=float)
        u = open(os.path.join(d[0], 'infastran_%d.used' % k)).read()
        ok = len(r) > 0
        for i, (ch, so) in enumerate((('E', 'TE'), ('I', 'TI'), ('N', 'NE'))):
            if int(re.search(r'^\s*SOLVE_%s\s*=\s*(\d+)' % so, u, re.M).group(1)):
                ok &= r[-1, i] < float(re.search(r'^\s*ERROR_%s\s*=\s*(\S+)' % ch, u, re.M).group(1))
        out.append(dict(prof=prof, res=r, ok=bool(ok)))
    return out


CASES = sorted(os.path.basename(x.rstrip('/')) for x in glob.glob(os.path.join(CONT, 'pam_r*/')))
H = {c: calls(RES, c) + calls(CONT, c) for c in CASES}
N0 = calls(RES, 'nopel')
n5 = len(calls(RES, CASES[0])) if CASES else 5
cmap = matplotlib.colors.LinearSegmentedColormap.from_list('pam', ['#d9d9d9', COL])
shade = {c: cmap((j + 1) / len(CASES)) for j, c in enumerate(CASES)}
lab = lambda c: c.split('_r')[1] + ' mm'
ls = lambda ok, lw: dict(ls='-', lw=lw + 0.8) if ok else dict(ls='--', lw=lw)
PROF = (('ne', '$n_e(0)$ [$10^{19}$ m$^{-3}$]'), ('te', '$T_e(0)$ [keV]'), ('ti', '$T_i(0)$ [keV]'))


def style(a, xl, yl):
    a.set_xlabel(xl)
    a.set_ylabel(yl)
    a.grid(color='#e6e6e6', lw=0.5)
    a.spines[['top', 'right']].set_visible(False)


# history of axis values
fig, ax = plt.subplots(1, 3, figsize=(12, 3.2), layout='constrained')
for a, (q, yl) in zip(ax, PROF):
    for c in CASES:
        x = np.arange(1, len(H[c]) + 1)
        a.plot(x, [h['prof'][q][0] for h in H[c]], color=shade[c], lw=1.4, label=lab(c))
        for xx, h in zip(x, H[c]):
            a.plot(xx, h['prof'][q][0], 'o', ms=4, color=shade[c], mfc=shade[c] if h['ok'] else 'white')
    if N0:
        a.plot(np.arange(1, len(N0) + 1), [h['prof'][q][0] for h in N0], color='#333333', lw=1.2, ls=':', marker='o',
               ms=3, mfc='white', label='no pellet')
    a.axvline(n5 + 0.5, color='#999999', lw=0.8)
    style(a, 'loop step', yl)
ax[0].text(n5 + 0.7, 1, 'restart', transform=ax[0].get_xaxis_transform(), va='top', fontsize=8, color='#666666')
fig.legend(*ax[0].get_legend_handles_labels(), frameon=False, fontsize=9, loc='outside right center')
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(CONT, 'history.' + ext), dpi=150)

# final profiles
fig, ax = plt.subplots(1, 3, figsize=(12, 3.2), layout='constrained')
for a, (q, yl) in zip(ax, PROF):
    if N0:
        p = N0[-1]['prof']
        a.plot(p['rho'], p[q], color='#333333', **ls(N0[-1]['ok'], 1.2), label='no pellet (step %d)' % len(N0))
    for c in CASES:
        p = H[c][-1]['prof']
        a.plot(p['rho'], p[q], color=shade[c], **ls(H[c][-1]['ok'], 1.6), label='%s (step %d)' % (lab(c), len(H[c])))
    style(a, r'$\rho$', yl.replace('(0)', ''))
    a.set_xlim(0, 1)
    a.set_ylim(0, None)
ax[0].legend(frameon=False, fontsize=8)
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(CONT, 'profiles.' + ext), dpi=150)

# convergence
nr = -(-len(CASES) // 3)
fig, ax = plt.subplots(nr, 3, figsize=(12, 3 * nr), layout='constrained', squeeze=False)
for a in ax.ravel()[len(CASES):]:
    a.set_visible(False)
for a, c in zip(ax.ravel(), CASES):
    x0 = 0
    for k, h in enumerate(H[c]):
        r = h['res']
        x = x0 + np.arange(len(r))
        for i, (nm, col) in enumerate((('res$_e$', '#f47230'), ('res$_i$', '#2a9d5c'), ('res$_n$', '#257de0'))):
            a.semilogy(x, np.where(r[:, i] > 0, r[:, i], np.nan), color=col, lw=1, label=nm if k == 0 else None)
        if k:
            a.axvline(x0 - 0.5, color='#999999' if k == n5 else '#dddddd', lw=1.2 if k == n5 else 0.5)
        x0 += len(r)
    a.set_title(lab(c), fontsize=10)
    style(a, 'FASTRAN iteration', 'residual')
ax[0, 0].legend(frameon=False, fontsize=8)
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(CONT, 'convergence.' + ext), dpi=150)

L = ['%-10s %6s %7s %7s %7s %10s %10s %10s %10s' % ('case', 'steps', 'ne0', 'Te0', 'Ti0', 'res_e', 'res_i', 'res_n',
                                                   'converged')]
for c in (['nopel'] if N0 else []) + CASES:
    h = N0 if c == 'nopel' else H[c]
    p, r = h[-1]['prof'], h[-1]['res'][-1]
    L.append('%-10s %6d %7.2f %7.2f %7.2f %10.2e %10.2e %10.2e %10s' % (c, len(h), p['ne'][0], p['te'][0], p['ti'][0],
                                                                       r[0], r[1], r[2], 'yes' if h[-1]['ok'] else 'no'))
L.append('converged steps per case: ' + ', '.join('%s %d/%d' % (c, sum(h['ok'] for h in H[c]), len(H[c])) for c in CASES))
open(os.path.join(CONT, 'summary.txt'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
