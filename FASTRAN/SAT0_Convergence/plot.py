"""Mac: python3 plot.py RES   (RES = results/ from pull.sh: v0 ... v3)
Steps 1-15 of PAM 2.0 mm (../SAT0_Pellets/results and results_cont) followed by each case's 10 steps.
RES/history.png/pdf:     ne, Te, Ti on axis after every loop step
RES/profiles.png/pdf:    ne, Te, Ti after the last step
RES/convergence.png/pdf: FASTRAN residuals per iteration, steps 16-25, with each case's ERROR_E
RES/summary.txt:         per case: iterations per step, converged steps, final axis values, last residuals
Line style: solid, thick = that FASTRAN call converged (last iteration meets ERROR_* of its infastran_<k>.used for every
SOLVE_* channel); dashed = not converged. Points: filled / open."""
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

RES = sys.argv[1]
PRE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'SAT0_Pellets')
CASES = (('v0', 'v0 control', '#8c8c8c'), ('v1', 'v1 under-relaxed', '#257de0'), ('v2', 'v2 miniter 1', '#f47230'),
         ('v3', 'v3 ORNL example', '#2a9d5c'))
key = lambda x: int(re.findall(r'_(\d+)\.[a-z]+$', x)[0])
PROF = (('ne', '$n_e(0)$ [$10^{19}$ m$^{-3}$]'), ('te', '$T_e(0)$ [keV]'), ('ti', '$T_i(0)$ [keV]'))


def calls(run):
    """per FASTRAN call: final profiles, residual rows (e, i, n), iterations, converged, ERROR_E"""
    d = glob.glob(os.path.join(run, 'SCAN', 'simulation_results', 'fastran_tr_fastran_*'))
    out = []
    for f in sorted(glob.glob(os.path.join(d[0], 'fastran_*.nc')), key=key) if d else []:
        k = key(f)
        n = netCDF4.Dataset(f)
        prof = {q: np.array(n[q][-1], dtype=float) for q in ('ne', 'te', 'ti')}
        prof['rho'] = np.array(n['rho'][:], dtype=float)
        r = np.array(re.findall(r'^# step .*?res_e=(\S+) res_i=(\S+) res_n=(\S+)',
                                open(os.path.join(d[0], 'transport_conv_%d.dat' % k)).read(), re.M), dtype=float)
        u = open(os.path.join(d[0], 'infastran_%d.used' % k)).read()
        err = lambda ch: float(re.search(r'^\s*ERROR_%s\s*=\s*(\S+)' % ch, u, re.M).group(1))
        ok = len(r) > 0
        for i, (ch, so) in enumerate((('E', 'TE'), ('I', 'TI'), ('N', 'NE'))):
            if int(re.search(r'^\s*SOLVE_%s\s*=\s*(\d+)' % so, u, re.M).group(1)):
                ok &= r[-1, i] < err(ch)
        out.append(dict(prof=prof, res=r, iters=len(r), ok=bool(ok), err=err('E')))
    return out


def style(a, xl, yl):
    a.set_xlabel(xl)
    a.set_ylabel(yl)
    a.grid(color='#e6e6e6', lw=0.5)
    a.spines[['top', 'right']].set_visible(False)


P = calls(os.path.join(PRE, 'results', 'pam_r2.0')) + calls(os.path.join(PRE, 'results_cont', 'pam_r2.0'))
V = {c: calls(os.path.join(RES, c)) for c, _, _ in CASES}
n0 = len(P)

# history
fig, ax = plt.subplots(1, 3, figsize=(12, 3.2), layout='constrained')
for a, (q, yl) in zip(ax, PROF):
    a.plot(np.arange(1, n0 + 1), [h['prof'][q][0] for h in P], color='#333333', lw=1.2, ls=':', marker='o', ms=3,
           mfc='white', label='steps 1-%d (6f, 6h)' % n0)
    for c, lab, col in CASES:
        h = V[c]
        x = np.arange(n0 + 1, n0 + len(h) + 1)
        w = 4.5 if c == 'v0' else 1.6
        a.plot(x, [v['prof'][q][0] for v in h], color=col, lw=w, label=lab)
        for xx, v in zip(x, h):
            a.plot(xx, v['prof'][q][0], 'o', ms=8 if c == 'v0' else 4, color=col, mfc=col if v['ok'] else 'white')
    a.axvline(n0 + 0.5, color='#999999', lw=0.8)
    style(a, 'loop step', yl)
fig.legend(*ax[0].get_legend_handles_labels(), frameon=False, fontsize=9, loc='outside right center')
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(RES, 'history.' + ext), dpi=150)

# final profiles
fig, ax = plt.subplots(1, 3, figsize=(12, 3.2), layout='constrained')
for a, (q, yl) in zip(ax, PROF):
    p = P[-1]['prof']
    a.plot(p['rho'], p[q], color='#333333', ls=':', lw=1.4, label='step %d (start)' % n0)
    for c, lab, col in CASES:
        if V[c]:
            p, ok = V[c][-1]['prof'], V[c][-1]['ok']
            a.plot(p['rho'], p[q], color=col, ls='-' if ok else '--', lw=4.5 if c == 'v0' else 2.4 if ok else 1.6,
                   label='%s, step %d' % (lab, n0 + len(V[c])))
    style(a, r'$\rho$', yl.replace('(0)', ''))
    a.set_xlim(0, 1)
    a.set_ylim(0, None)
fig.legend(*ax[0].get_legend_handles_labels(), frameon=False, fontsize=9, loc='outside right center')
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(RES, 'profiles.' + ext), dpi=150)

# convergence
fig, ax = plt.subplots(2, 2, figsize=(12, 5.6), layout='constrained')
for a, (c, lab, col) in zip(ax.ravel(), CASES):
    x0 = 0
    for k, h in enumerate(V[c]):
        r = h['res']
        x = x0 + np.arange(len(r))
        for i, (nm, cc) in enumerate((('res$_e$', '#f47230'), ('res$_i$', '#2a9d5c'), ('res$_n$', '#257de0'))):
            a.semilogy(x, np.where(r[:, i] > 0, r[:, i], np.nan), color=cc, lw=1, label=nm if k == 0 else None)
        if k:
            a.axvline(x0 - 0.5, color='#dddddd', lw=0.5)
        x0 += len(r)
    if V[c]:
        a.axhline(V[c][0]['err'], color='#333333', ls=':', lw=1, label='ERROR_E')
    a.set_title(lab, fontsize=10)
    style(a, 'FASTRAN iteration (steps %d-%d)' % (n0 + 1, n0 + len(V[c])), 'residual')
ax[0, 0].legend(frameon=False, fontsize=8)
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(RES, 'convergence.' + ext), dpi=150)

L = ['%-4s %-22s %9s %7s %7s %7s %10s %10s %10s  %s' % ('case', '', 'converged', 'ne0', 'Te0', 'Ti0', 'res_e', 'res_i',
                                                       'res_n', 'iterations per step')]
for c, lab, _ in CASES:
    h = V[c]
    if not h:
        continue
    p, r = h[-1]['prof'], h[-1]['res'][-1]
    L.append('%-4s %-22s %9s %7.2f %7.2f %7.2f %10.2e %10.2e %10.2e  %s' % (
        c, lab, '%d/%d' % (sum(v['ok'] for v in h), len(h)), p['ne'][0], p['te'][0], p['ti'][0], r[0], r[1], r[2],
        ' '.join(str(v['iters']) for v in h)))
open(os.path.join(RES, 'summary.txt'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
