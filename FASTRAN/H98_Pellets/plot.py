"""Mac: python3 plot.py RES   (RES = results/ from pull.sh; also used by SAT0_Pellets/pull.sh with a second argument)
RES/pellets.png/pdf:     ne, Te, Ti with no pellet, PAM and PELLET at 3 mm, and their sources (plasma state sn_trans /
                         zone volume; y range from rho > 0.15, so PELLET's axis spike is off scale)
RES/scan.png/pdf:        ne, Te, Ti and source for each pellet radius, PAM and PELLET; their axis values (source: total)
                         against radius
RES/convergence.png/pdf: FASTRAN's residuals per iteration for every case (transport_conv*.dat), loop steps in sequence
RES/steps.png/pdf:       (main loop only, > 1 FASTRAN output per case) ne and Te on axis after each loop step, per case
Line style of a FASTRAN result: solid, thick = converged (last iteration of the last step meets ERROR_* for every
SOLVE_* channel in infastran*.used); dashed = not converged. Start profile: dotted. Axis-value points: filled / open.
RES/summary.txt:         per case: source total and peak, ne on axis and at rho 0.5, Te and Ti on axis, FASTRAN iterations"""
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
TR = sys.argv[2] if len(sys.argv) > 2 else 'fastran_post_fastran_*'  # FASTRAN component folder in simulation_results
MODELS = (('pam', 'PAM', '#257de0'), ('pellet', 'PELLET k_pel 0', '#f47230'))
SIZES = ['1.0', '1.5', '2.0', '2.5', '3.0']


def case(c):
    """final FASTRAN output (rho, ne, te, ti), its input ne, source rho/S [1e19/m3/s] and total [e/s], iterations"""
    f = sorted(glob.glob(os.path.join(RES, c, 'SCAN', 'simulation_results', TR, 'fastran_*.nc')),
               key=lambda x: [int(n) for n in re.findall(r'\d+', os.path.basename(x))] or [0])
    if not f:
        return None
    d, d0 = netCDF4.Dataset(f[-1]), netCDF4.Dataset(f[0])
    r = dict(rho=np.array(d['rho'][:]), ne=np.array(d['ne'][-1]), te=np.array(d['te'][-1]), ti=np.array(d['ti'][-1]),
             ne_in=np.array(d0['ne'][0]), te_in=np.array(d0['te'][0]), ti_in=np.array(d0['ti'][0]), S=None, tot=0.)
    ps = os.path.join(RES, c, 'SCAN', 'work', 'plasma_state', 's000001.00001')
    if os.path.exists(ps):
        p = netCDF4.Dataset(ps)
        rho, vol, sn = np.array(p['rho'][:]), np.array(p['vol'][:]), np.array(p['sn_trans'][0, :])
        r['rs'], r['S'], r['tot'] = 0.5 * (rho[1:] + rho[:-1]), sn / np.diff(vol) * 1e-19, sn.sum()
    logs = glob.glob(os.path.join(RES, c, 'SCAN', 'simulation_results', TR, 'xfastran_*.log'))
    r['iters'] = sum(len(re.findall(r'^\s*(?:iter|relax)\s+\d+:', open(x).read(), re.M)) for x in logs)
    return r


def converged(c):
    """last iteration of the last FASTRAN call meets ERROR_X for every solved channel (infastran*.used)"""
    d = os.path.join(RES, c, 'SCAN', 'simulation_results', TR)
    key = lambda x: [int(n) for n in re.findall(r'\d+', os.path.basename(x))] or [0]
    tc, used = sorted(glob.glob(os.path.join(d, 'transport_conv*.dat')), key=key), sorted(glob.glob(os.path.join(d, 'infastran*.used')), key=key)
    if not tc or not used:
        return False
    u = open(used[-1]).read()
    last = re.findall(r'^# step .*', open(tc[-1]).read(), re.M)[-1]
    ok = True
    for ch, so in (('e', 'TE'), ('i', 'TI'), ('n', 'NE'), ('v', 'V')):
        if int(re.search(r'^\s*SOLVE_%s\s*=\s*(\d+)' % so, u, re.M).group(1)):
            ok &= float(re.search(r'res_%s=(\S+)' % ch, last).group(1)) < float(re.search(r'^\s*ERROR_%s\s*=\s*(\S+)' % ch.upper(), u, re.M).group(1))
    return bool(ok)


def ls(c, lw=2):
    """line style for case c: solid and thicker if converged, dashed if not"""
    return dict(ls='-', lw=lw + 0.8) if CV.get(c) else dict(ls='--', lw=lw)


def style(a, xl=r'$\rho$', yl='$n_e$ [$10^{19}$ m$^{-3}$]'):
    a.set_xlabel(xl)
    a.set_ylabel(yl)
    a.grid(color='#e6e6e6', lw=0.5)
    a.spines[['top', 'right']].set_visible(False)


C = {c: case(c) for c in ['nopel'] + ['%s_r%s' % (m, s) for m, _, _ in MODELS for s in SIZES]}
CV = {c: converged(c) for c in C if C[c]}
L = ['%-12s %12s %10s %7s %7s %7s %7s %7s %6s' % ('case', 'source[e/s]', 'S_peak', 'rho_pk', 'ne0', 'ne(.5)', 'Te0',
                                                  'Ti0', 'iters') + '  converged']
for c, r in C.items():
    if r is None:
        continue
    k = np.argmax(r['S']) if r['S'] is not None else None
    L.append('%-12s %12.3e %10.1f %7.3f %7.2f %7.2f %7.2f %7.2f %6d' % (
        c, r['tot'], r['S'][k] if k is not None else 0, r['rs'][k] if k is not None else np.nan, r['ne'][0],
        np.interp(0.5, r['rho'], r['ne']), r['te'][0], r['ti'][0], r['iters']) + '  %s' % ('yes' if CV[c] else 'no'))
open(os.path.join(RES, 'summary.txt'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))

PROF = (('ne', '$n_e$ [$10^{19}$ m$^{-3}$]'), ('te', '$T_e$ [keV]'), ('ti', '$T_i$ [keV]'))
n0 = C['nopel']

# baseline and 3 mm: ne, Te, Ti, source
fig, ax = plt.subplots(1, 4, figsize=(13, 3), layout='constrained')
for a, (q, yl) in zip(ax, PROF):
    if n0:
        a.plot(n0['rho'], n0[q + '_in'], color='#333333', ls=':', lw=1.4, label='start (H98 initialisation)')
        a.plot(n0['rho'], n0[q], color='#8c8c8c', **ls('nopel'), label='no pellet')
    for m, lab, col in MODELS:
        r = C.get(m + '_r3.0')
        if r:
            a.plot(r['rho'], r[q], color=col, **ls(m + '_r3.0'), label=lab + ', 3 mm')
    style(a, yl=yl)
    a.set_xlim(0, 1)
    a.set_ylim(0, None)
ax[0].legend(frameon=False, fontsize=8)
ax[1].plot([], [], color='#555555', ls='-', lw=2.8, label='converged')
ax[1].plot([], [], color='#555555', ls='--', lw=2, label='not converged')
ax[1].legend(frameon=False, fontsize=8)
top = 0.
for m, lab, col in MODELS:
    r = C.get(m + '_r3.0')
    if r and r['S'] is not None:
        ax[3].plot(r['rs'], r['S'], color=col, lw=2, label='%s: %.2g e/s' % (lab, r['tot']))
        top = max(top, r['S'][r['rs'] > 0.15].max())
style(ax[3], yl=r'source $S_e$ [$10^{19}$ m$^{-3}$ s$^{-1}$]')
ax[3].set_xlim(0, 1)
ax[3].set_ylim(0, 1.25 * top if top else None)
ax[3].legend(frameon=False, fontsize=8, loc='upper left')
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(RES, 'pellets.' + ext), dpi=150)

# size scan: rows ne, Te, Ti, source; columns PAM, PELLET, axis value (source: total) against radius
fig, ax = plt.subplots(4, 3, figsize=(10, 10), layout='constrained')
for k, (m, lab, col) in enumerate(MODELS):
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list(m, ['#d9d9d9', col])
    for i, (q, yl) in enumerate(PROF):
        a = ax[i, k]
        if n0:
            a.plot(n0['rho'], n0[q], color='#333333', **ls('nopel', 1.2), label='no pellet')
        for j, s in enumerate(SIZES):
            r = C.get('%s_r%s' % (m, s))
            if r:
                a.plot(r['rho'], r[q], color=cmap((j + 1) / len(SIZES)), **ls('%s_r%s' % (m, s), 1.6), label='%s mm' % s)
        style(a, xl='' if i < 3 else r'$\rho$', yl=yl)
        a.set_xlim(0, 1)
        a.set_ylim(0, None)
    b, top = ax[3, k], 0.
    for j, s in enumerate(SIZES):
        r = C.get('%s_r%s' % (m, s))
        if r and r['S'] is not None:
            b.plot(r['rs'], r['S'], color=cmap((j + 1) / len(SIZES)), lw=1.8, label='%s mm' % s)
            top = max(top, r['S'][r['rs'] > 0.15].max())
    style(b, yl=r'$S_e$ [$10^{19}$ m$^{-3}$ s$^{-1}$]')
    b.set_xlim(0, 1)
    b.set_ylim(0, 1.25 * top if top else None)
    ax[0, k].set_title(lab, fontsize=11)
    ax[0, k].legend(frameon=False, fontsize=8)
for m, lab, col in MODELS:
    ok = [s for s in SIZES if C.get('%s_r%s' % (m, s))]
    x = [float(s) for s in ok]
    for i, (q, yl) in enumerate(PROF):
        ax[i, 2].plot(x, [C['%s_r%s' % (m, s)][q][0] for s in ok], color=col, lw=1.2, ls=':', label=lab)
        for s, xx in zip(ok, x):
            ax[i, 2].plot(xx, C['%s_r%s' % (m, s)][q][0], 'o', ms=6, color=col, mfc=col if CV['%s_r%s' % (m, s)] else 'white')
    ax[3, 2].plot(x, [C['%s_r%s' % (m, s)]['tot'] * 1e-21 for s in ok], color=col, lw=2, marker='s', ms=4, label=lab)
for i, (q, yl) in enumerate(PROF):
    if n0:
        ax[i, 2].axhline(n0[q][0], color='#333333', **ls('nopel', 1.2), label='no pellet')
    style(ax[i, 2], xl='', yl=yl.replace('$ [', '(0)$ ['))
ax[0, 2].legend(frameon=False, fontsize=8)
key = [ax[3, 2].plot([], [], 'o', color='#555555', label='converged')[0],
       ax[3, 2].plot([], [], 'o', color='#555555', mfc='white', label='not converged')[0]]
style(ax[3, 2], xl='pellet radius [mm]', yl=r'source [$10^{21}$ e/s]')
ax[3, 2].set_ylim(0, None)
ax[3, 2].legend(handles=key, frameon=False, fontsize=8, loc='upper left', title='FASTRAN', title_fontsize=8)
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(RES, 'scan.' + ext), dpi=150)


def residuals(c):
    """per loop step: array of (res_e, res_i, res_n) per iteration, from the transport_conv*.dat headers"""
    f = glob.glob(os.path.join(RES, c, 'SCAN', 'simulation_results', TR, 'transport_conv*.dat'))
    f.sort(key=lambda x: [int(n) for n in re.findall(r'\d+', os.path.basename(x))] or [0])
    out = []
    for x in f:
        h = re.findall(r'^# step .*?res_e=(\S+) res_i=(\S+) res_n=(\S+)', open(x).read(), re.M)
        out.append(np.array(h, dtype=float))
    return out


# convergence: one panel per case, res_e, res_i, res_n against iteration (loop steps in sequence)
cases = [c for c in C if C[c]]
nc = 4
fig, ax = plt.subplots(-(-len(cases) // nc), nc, figsize=(12, 2.4 * -(-len(cases) // nc)), layout='constrained',
                       squeeze=False)
for a, c in zip(ax.ravel(), cases):
    x0 = 0
    for k, r in enumerate(residuals(c)):
        x = x0 + np.arange(len(r))
        for i, (lab, col) in enumerate((('res$_e$', '#f47230'), ('res$_i$', '#2a9d5c'), ('res$_n$', '#257de0'))):
            y = np.where(r[:, i] > 0, r[:, i], np.nan)
            a.semilogy(x, y, color=col, lw=1.2, label=lab if k == 0 else None)
        if k:
            a.axvline(x0 - 0.5, color='#bbbbbb', lw=0.6)
        x0 += len(r)
    a.set_title(c.replace('_r', ' ').replace('nopel', 'no pellet') + ('' if c == 'nopel' else ' mm'), fontsize=10)
    a.grid(color='#e6e6e6', lw=0.5)
    a.spines[['top', 'right']].set_visible(False)
for a in ax.ravel()[len(cases):]:
    a.set_visible(False)
ax[0, 0].legend(frameon=False, fontsize=8)
for a in ax[:, 0]:
    a.set_ylabel('residual')
for a in ax[-1]:
    a.set_xlabel('FASTRAN iteration')
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(RES, 'convergence.' + ext), dpi=150)

# loop-step history (main loop: one FASTRAN output per step)
def history(c):
    f = sorted(glob.glob(os.path.join(RES, c, 'SCAN', 'simulation_results', TR, 'fastran_*.nc')),
               key=lambda x: [int(n) for n in re.findall(r'\d+', os.path.basename(x))] or [0])
    if len(f) < 2:
        return None
    d = [netCDF4.Dataset(x) for x in f]
    return np.array([x['ne'][-1][0] for x in d]), np.array([x['te'][-1][0] for x in d])


H = {c: history(c) for c in C}
if any(h is not None for h in H.values()):
    fig, ax = plt.subplots(2, 2, figsize=(9, 5), layout='constrained', sharex=True)
    for k, (m, lab, col) in enumerate(MODELS):
        cmap = matplotlib.colors.LinearSegmentedColormap.from_list(m, ['#d9d9d9', col])
        for j, s in enumerate(SIZES):
            h = H.get('%s_r%s' % (m, s))
            if h is not None:
                x = np.arange(1, len(h[0]) + 1)
                for i in range(2):
                    ax[i, k].plot(x, h[i], color=cmap((j + 1) / len(SIZES)), **ls('%s_r%s' % (m, s), 1.6), marker='o', ms=4,
                                  label='%s mm' % s)
        if H.get('nopel') is not None:
            for i in range(2):
                ax[i, k].plot(x, H['nopel'][i], color='#333333', **ls('nopel', 1.2), marker='o', ms=3, label='no pellet')
        ax[0, k].set_title(lab, fontsize=11)
        style(ax[0, k], xl='', yl='$n_e(0)$ [$10^{19}$ m$^{-3}$]')
        style(ax[1, k], xl='loop step', yl='$T_e(0)$ [keV]')
        ax[0, k].legend(frameon=False, fontsize=8, ncol=2)
        ax[1, k].set_xticks(x)
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(RES, 'steps.' + ext), dpi=150)
