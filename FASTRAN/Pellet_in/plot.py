"""Mac: python3 plot.py RES   (RES = results/ from pull.sh: one folder per case)
Ablation and deposition of each model as a source [1e19 /m^3/s] on the plasma state's zones (particles / zone volume):
  deposition = sn_trans[0] of the final plasma state (what FASTRAN gets)
  ablation   = PAM: the pam_nodrift case (drift 0); PELLET: delta_ne of the same run (before PRL's drift), remapped
               as pellet.py remaps ne(prl); Gaussian: prescribed, no ablation
Writes RES/source.png/pdf and RES/summary.txt. The y range is set off-axis: an axis spike can be off scale."""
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
PANELS = [('pam', 'PAM (HPI2 drift)', '#257de0'), ('gauss', 'Gaussian', '#8c8c8c'),
          ('pellet_k0', 'PELLET k_pel 0 (NGS), PRL drift', '#f47230'),
          ('pellet_k5', 'PELLET k_pel 5 (Parks NGS), PRL drift', '#2a9d5c')]


def state(c):
    """rho nodes, zone volumes, electrons/s per zone"""
    d = netCDF4.Dataset(os.path.join(RES, c, 'SCAN', 'work', 'plasma_state', 's000001.00001'))
    return np.array(d['rho'][:]), np.diff(np.array(d['vol'][:])), np.array(d['sn_trans'][0, :])


def read_sum(f):
    """PELLET summary file: column name -> values (as pellet.py reads it)"""
    lines, out = open(f).read().splitlines(), {}
    for k, l in enumerate(lines):
        if l.split()[:1] != ['i']:
            continue
        rows = []
        for row in lines[k + 2:]:
            if not (row.split() and row.split()[0].isdigit()):
                break
            rows.append([float(v) for v in row.split()[1:]])
        for name, col in zip(l.split()[1:], np.array(rows).T):
            out.setdefault(name, col)
    return out


def pellet_zones(c, rho, column):
    """electrons/s per plasma-state zone from a PELLET column (delta_ne or ne(prl)), remapped as pellet.py"""
    w = glob.glob(os.path.join(RES, c, 'SCAN', 'work', 'fastran_pellet_*'))[0]
    out = read_sum(glob.glob(os.path.join(w, 'sum_pellet*'))[0])
    nml = open(os.path.join(w, 'inpellet')).read()
    freq = float(re.search(r'^\s*freq\s*=\s*([-+.\deE]+)', nml, re.M | re.I).group(1))
    n = int(re.search(r'^\s*ncplas\s*=\s*(\d+)', nml, re.M | re.I).group(1))
    label, dvol = out['rho_t'][:n], out['dVol'][:n]
    edge = np.r_[0., (label[1:] + label[:-1]) / 2, 1.]
    n_in = np.interp(rho, edge, np.r_[0., np.cumsum(np.nan_to_num(out[column][:n]) * dvol)]) * freq
    return np.diff(n_in)


if __name__ == '__main__':
    L = ['%-10s %14s %12s %14s' % ('case', 'deposited', 'dep. peak', 'ablation peak'),
         '%-10s %14s %12s %14s' % ('', '[e/s]', 'rho > 0.15', 'rho'),
         'ablated: PELLET = deposited (log); PAM: see pam/SCAN/work/fastran_pellet_*/pam.log']
    fig, axs = plt.subplots(2, 2, figsize=(8, 4.6), layout='constrained', sharex=True)
    for ax, (c, title, col) in zip(axs.ravel(), PANELS):
        if not os.path.exists(os.path.join(RES, c)):
            continue
        rho, dv, dep = state(c)
        rc = 0.5 * (rho[1:] + rho[:-1])
        abl = None
        if c == 'pam' and os.path.exists(os.path.join(RES, 'pam_nodrift')):
            abl = state('pam_nodrift')[2]
        elif c.startswith('pellet'):
            abl = pellet_zones(c, rho, 'delta_ne')
        S = lambda n: n / dv * 1e-19
        off = rc > 0.15
        top = max(S(dep)[off].max(), S(abl)[off].max() if abl is not None else 0)
        if abl is not None:
            ax.plot(rc, S(abl), color='#333333', ls='--', lw=1.5, label='ablation' + (' (drift-0 run)' if c == 'pam' else ''))
        ax.plot(rc, S(dep), color=col, lw=2, label='deposition')
        k = np.argmax(np.where(off, S(dep), 0))
        ka = np.argmax(S(abl)) if abl is not None else None
        L.append('%-10s %14.3e %12.3f %14s' % (c, dep.sum(), rc[k], '%.3f' % rc[ka] if ka is not None else '-'))
        ax.set_title(title, fontsize=10)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.25 * top)
        ax.grid(color='#e6e6e6', lw=0.5)
        ax.spines[['top', 'right']].set_visible(False)
        ax.legend(frameon=False, fontsize=9, loc='upper left')
    for ax in axs[1]:
        ax.set_xlabel(r'$\rho$')
    for ax in axs[:, 0]:
        ax.set_ylabel(r'$S_e$ [$10^{19}$ m$^{-3}$ s$^{-1}$]')
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(RES, 'source.' + ext), dpi=150)
    open(os.path.join(RES, 'summary.txt'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L))
