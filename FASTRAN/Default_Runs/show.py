"""Mac: python3 show.py RUN [LABEL]   (RUN = results/ from pull.sh)
Initial = profiles FASTRAN got in step 0 (instate model, before any H98 scaling); final = summary/f000001.00001.
Writes RUN/summary.txt (0-D results next to the published UCR-P values, H98 per step, whether FASTRAN itself changed
Te or Ti) and RUN/profiles.png/pdf (initial and final ne, Te, Ti)."""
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
# published UCR-P, from input.gacode_UCRP_Published (guide/starter/ucrp/ucrp_design.json "targets")
PUB = dict(H98=0.85, Pfus=804.0, Q=27.2, Wth=253.0, betaN=1.83, nebar=23.73, ne0=27.09, Te0=27.45, Ti0=20.52, Zeff=1.98,
           q0=0.9)
d = netCDF4.Dataset(os.path.join(RUN, 'summary', 'f000001.00001'))
g = lambda k, i=-1, f=d: np.array(f[k][i], dtype=float)
rho = np.array(d['rho'][:], dtype=float)
paux = sum(float(g(k)) for k in ('pnbe', 'pnbi', 'prfe', 'prfi'))
pfus = 5 * (float(g('pfuse')) + float(g('pfusi')))  # alpha power x 5
res = dict(H98=g('tauth') / g('tau98'), Pfus=pfus, Q=pfus / paux, Wth=g('we') + g('wi'), betaN=g('betan'),
           nebar=g('nebar'), ne0=g('ne')[0], Te0=g('te')[0], Ti0=g('ti')[0], Zeff=g('zeff')[0], q0=g('q')[0])
unit = dict(Pfus='MW', Wth='MJ', nebar='1e19 m^-3', ne0='1e19 m^-3', Te0='keV', Ti0='keV')
LABEL = sys.argv[2] if len(sys.argv) > 2 else 'FASTRAN default (example1 deck, xfastran_ver1.00_ser), UCR-P'
L = [LABEL + '; P_aux = %.1f MW' % paux,
     '%-7s %10s %10s %-10s' % ('', 'FASTRAN', 'published', 'unit')]
L += ['%-7s %10.3g %10.3g %-10s' % (k, float(res[k]), PUB[k], unit.get(k, '')) for k in PUB]

steps = sorted(glob.glob(os.path.join(RUN, '**', 'fastran_tr0_fastran_*', 'fastran_*.nc'), recursive=True),
               key=lambda f: int(re.findall(r'_(\d+)\.nc$', f)[0]))
if steps:
    s = [netCDF4.Dataset(f) for f in steps]
    L += ['', 'step  H98(FASTRAN)  Te0_in  Te0_out  max|Te_out-Te_in|  max|Ti_out-Ti_in|  max|ne_out-ne_in|']
    for k, f in enumerate(s):
        L.append('%4d  %12.3f  %6.2f  %7.2f  %17.2g  %17.2g  %17.2g' % (
            k, g('tauth', -1, f) / g('tau98', -1, f), g('te', 0, f)[0], g('te', -1, f)[0],
            np.abs(g('te', -1, f) - g('te', 0, f)).max(), np.abs(g('ti', -1, f) - g('ti', 0, f)).max(),
            np.abs(g('ne', -1, f) - g('ne', 0, f)).max()))
    L.append('in = profiles FASTRAN got in that step, out = what it returned (0 = FASTRAN changed nothing)')
open(os.path.join(RUN, 'summary.txt'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))

fig, ax = plt.subplots(1, 3, figsize=(9, 2.8), layout='constrained')
for a, k, lab, col in zip(ax, ('ne', 'te', 'ti'), ('$n_e$ [$10^{19}$ m$^{-3}$]', '$T_e$ [keV]', '$T_i$ [keV]'),
                          ('#257de0', '#f47230', '#2a9d5c')):
    a.plot(rho, g(k), color=col, lw=2.5, label='final')
    if steps:  # on top: it can lie under the final curve
        a.plot(rho, g(k, 0, s[0]), color='#333333', lw=1.2, ls='--', label='initial')
    a.set_ylabel(lab)
    a.set_xlabel(r'$\rho$')
    a.set_xlim(0, 1)
    a.set_ylim(0, None)
    a.grid(color='#e6e6e6', lw=0.5)
    a.spines[['top', 'right']].set_visible(False)
    a.legend(frameon=False, fontsize=8)
for ext in ('png', 'pdf'):
    fig.savefig(os.path.join(RUN, 'profiles.' + ext), dpi=150)
