"""ORNL PELLET with its PRL cloudlet drift, as the pellet source for IPS-FASTRAN.

Code: ORNL-Fusion/Pellets, branch prl-edits, commit 5be218a = stock d262f42 + bug fixes, and PRL's mass shedding on
(its documented default; ORNL ships it off). Source in src/ (its COMMIT file names the commit), build with build.sh. Input: inpellet.

One call = one pellet:
  1. write PELLET's inputs from the profiles and the g-file: nml_pellet.dat, pellet_prof, pellet_eq
  2. run xpellet (it stops with exit code 1 on any error)
  3. source = freq x (particles deposited by one pellet), on FASTRAN's rho grid [1e19 /m^3/s]

Equilibrium: PELLET gets the g-file's flux surfaces as Fourier moments on rho (k_equil 1), so its radial label is rho,
as the profiles. That file holds only up-down symmetric surfaces: the half of the plasma the pellet flies into is
mirrored. PELLET's cell volumes are then not the real ones; the particle number is what is passed on.
Deposition: k_prl 1 = after PRL's cloudlet drift (PELLET column ne(prl)); k_prl 0 = where ablated (delta_ne).
PRL's cloudlets that leave the plasma are lost (printed, not put back).

IPS: component pellet on the pellet port, INPUT_FILES = inpellet, BIN_PATH / BIN = xpellet; profiles from the
plasma state, source into its sn_trans (as ORNL's pellet_model).
Stand-alone, in the current folder:  python pellet.py XPELLET INSTATE GEQDSK
"""
import glob
import os
import subprocess
import sys
import numpy as np
from scipy.interpolate import RectBivariateSpline
from Namelist import Namelist
from fastran.equilibrium.efit_eqdsk import readg
try:
    from ipsframework import Component
except ImportError:  # stand-alone
    Component = object

NPRLCLD = 20  # only scales PELLET's printed 'Fueling efficiency' (> 0); PRL launches one cloudlet per ablating step


def read_input(nml):
    """inpellet namelist -> dict with lower-case keys"""
    return {k.lower(): v[0] for k, v in nml['inpellet'].items()}


def profiles_instate(f):
    """rho, ne [1e19 m^-3], Te, Ti [keV] from an instate"""
    i = Namelist(f)['instate']
    return [np.array(i[k], float) for k in ('rho', 'ne', 'te', 'ti')]


def profiles_state(ps):
    """the same from the plasma state: its zone values put on the rho nodes"""
    return [ps['rho'][:]] + [abs(ps.cell2node_bdry(v)) for v in (ps['ns'][0, :] * 1e-19, ps['Ts'][0, :], ps['Ti'][:])]


def crossings(g, p, d):
    """distances from point p along unit vector d at which the plasma boundary is crossed; Z from the axis"""
    bR = np.append(g['rbdry'], g['rbdry'][0])
    bZ = np.append(g['zbdry'], g['zbdry'][0]) - g['zmaxis']
    eR, eZ = np.diff(bR), np.diff(bZ)
    det = d[1] * eR - d[0] * eZ
    with np.errstate(divide='ignore', invalid='ignore'):
        s = ((bZ[:-1] - p[1]) * eR - (bR[:-1] - p[0]) * eZ) / det
        u = ((bZ[:-1] - p[1]) * d[0] - (bR[:-1] - p[0]) * d[1]) / det
    return np.sort(s[(s > 0) & (u >= 0) & (u <= 1)])


def flight_line(g, angle, tilt):
    """start 5 cm outside the plasma boundary at poloidal angle 'angle' seen from the magnetic axis, fly towards the
    axis turned by 'tilt', end 5 cm past the far boundary. Returns start and end (R, Z) [m], Z from the axis."""
    a, t = np.radians(angle), np.radians(tilt)
    axis = np.array([g['rmaxis'], 0.])
    ray = np.array([np.cos(a), np.sin(a)])
    start = axis + (crossings(g, axis, ray)[0] + 0.05) * ray
    d = -np.array([ray[0] * np.cos(t) - ray[1] * np.sin(t), ray[0] * np.sin(t) + ray[1] * np.cos(t)])
    end = start + (crossings(g, start, d)[-1] + 0.05) * d
    return start, end


def write_surfaces(g, start, end, fname, nrho=51, nray=512, mmax=12):
    """PELLET's k_equil 1 file (READEQ in setup_ajax.f90): toroidal flux, 1/q, and the flux surfaces of nrho values of
    rho as Fourier moments R = sum rmn cos(m theta), Z = sum zmn sin(m theta), theta = equal arc length"""
    nw, nh = g['nw'], g['nh']
    R = g['rgrid'] + g['xdim'] * np.arange(nw) / (nw - 1)
    Z = g['zmid'] - g['zmaxis'] + g['ydim'] * (np.arange(nh) / (nh - 1) - 0.5)
    dpsi = g['ssibry'] - g['ssimag']
    psin = RectBivariateSpline(Z, R, (g['psirz'].reshape(nh, nw) - g['ssimag']) / dpsi)  # readg's array is (Z, R) data

    # rho = sqrt(normalised toroidal flux) on the g-file's psi grid: d(phi) = q d(psi)
    x = np.linspace(0, 1, nw)
    phi = np.append(0., np.cumsum(0.5 * (g['qpsi'][1:] + g['qpsi'][:-1]) * np.diff(x)))
    rho_x = np.sqrt(phi / phi[-1])
    rho = np.linspace(0, 1, nrho)

    # the half the pellet flies into (up to its closest point to the axis), on rays from the axis
    axis = np.array([g['rmaxis'], 0.])
    d = (end - start) / np.hypot(*(end - start))
    upper = start[1] + 0.5 * np.dot(axis - start, d) * d[1] >= -1e-9
    theta = 2 * np.pi * np.arange(nray) / nray
    Rh, Zh = np.zeros((nrho, nray // 2 + 1)), np.zeros((nrho, nray // 2 + 1))
    for j, t in enumerate(theta[:nray // 2 + 1] * (1 if upper else -1)):
        ray = np.array([np.cos(t), np.sin(t)])
        dist = crossings(g, axis, ray)[0] * np.linspace(0, 1, 400)
        p = np.maximum.accumulate(psin.ev(dist * ray[1], axis[0] + dist * ray[0]))
        p[0], p[-1] = 0., max(p[-1], 1.)
        dj = np.interp(rho, np.interp(p, x, rho_x), dist)
        Rh[:, j], Zh[:, j] = axis[0] + dj * ray[0], abs(dj * ray[1])

    # mirror the half, resample each closed surface at equal arc length, Fourier transform
    rmn, zmn = np.zeros((nrho, mmax + 1)), np.zeros((nrho, mmax + 1))
    rmn[0, 0] = axis[0]
    for i in range(1, nrho):
        Rc = np.r_[Rh[i], Rh[i, -2::-1]]
        Zc = np.r_[Zh[i], -Zh[i, -2::-1]]
        arc = np.append(0., np.cumsum(np.hypot(np.diff(Rc), np.diff(Zc))))
        arc *= 2 * np.pi / arc[-1]
        cR = np.fft.rfft(np.interp(theta, arc, Rc)) / nray
        cZ = np.fft.rfft(np.interp(theta, arc, Zc)) / nray
        rmn[i] = np.append(cR[0].real, 2 * cR[1:mmax + 1].real)
        zmn[i] = -2 * cZ[:mmax + 1].imag

    row = lambda v: ' '.join('%.8e' % a for a in v) + '\n'
    with open(fname, 'w') as f:
        f.write('%.8e\n%d\n' % (2 * np.pi * abs(dpsi) * phi[-1], nw))
        f.write(row(rho_x) + row(1. / g['qpsi']))
        f.write('%d\n' % nrho + row(rho) + row(rho) + '%d\n' % (mmax + 1))
        for m in range(mmax + 1):
            f.write('%d 0\n' % m + row(rmn[:, m]) + row(-zmn[:, m]) + row(0 * rho))


def write_inputs(rho, ne, te, ti, f_geqdsk, p):
    """PELLET's input files in the current folder"""
    with open('pellet_prof', 'w') as f:
        f.write('rho ne[1e19] te[keV] ti[keV]\n%d\n' % len(rho))
        for row in zip(rho, ne, te, ti):
            f.write('%.6f %.6e %.6e %.6e\n' % row)

    g = readg(f_geqdsk)
    start, end = flight_line(g, p['angle'], p['tilt'])
    write_surfaces(g, start, end, 'pellet_eq')

    # r0, a0, bt0: PRL's circular plasma (major and minor radius, field at r0); cur only enters an unused q1
    R = g['rbdry']
    a0, r0 = (R.max() - R.min()) / 2, (R.max() + R.min()) / 2
    nml = dict(cn_runid="'ips'", cn_eq="'pellet_eq'", cn_prof="'pellet_prof'", cn_device="'IPS'",
               k_equil=1, k_readd=1, k_seg_p=0, k_pel=int(p['k_pel']), k_prl=int(p['k_prl']), nprlcld=NPRLCLD,
               fpelprl=1.0, prlinjang=np.radians(p['angle']),
               ncplas=int(p['ncplas']), ncsol=0, amu_pel=p['amu'], r_pel=p['radius'] * 1e-3, v_pel=p['speed'],
               r0=r0, a0=a0, bt0=abs(g['bcentr']) * g['rzero'] / r0, cur=abs(g['cpasma']))
    with open('nml_pellet.dat', 'w') as f:
        f.write(' &indata\n')
        for k, v in nml.items():
            f.write('  %s = %s\n' % (k, v))
        f.write('  rseg_p(1:3,1) = %.6f 0.0 %.6f\n' % tuple(start))
        f.write('  rseg_p(1:3,2) = %.6f 0.0 %.6f\n /\n' % tuple(end))


def read_sum(fname):
    """the tables of PELLET's summary file (each headed 'i name name ...', then a units line): column name -> array;
    a repeated name (the 'dummy' padding columns) keeps its first column"""
    lines = open(fname).read().splitlines()
    out = {}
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


def read_source(rho, p):
    """particles/s deposited inside each rho, and the source on the rho nodes [1e19 /m^3/s] on PELLET's volumes"""
    out = read_sum(glob.glob('sum_pellet*')[0])
    for f in glob.glob('PRL*_Run*') + glob.glob('fort.15') + glob.glob('pressout.dat'):  # PRL's debug files
        os.remove(f)
    n = int(p['ncplas'])
    label, dvol = out['rho_t'][:n], out['dVol'][:n]
    ablated = np.sum(out['delta_ne'][:n] * dvol)
    deposited = np.nan_to_num(out['ne(prl)' if p['k_prl'] else 'delta_ne'][:n]) * dvol

    # the pellet's electrons: 2 per molecule, molecular density of the ice as in PELLET
    A = p['amu']
    n_pellet = 4 * np.pi / 3 * (p['radius'] * 1e-3)**3 * 2 * (-8.6857e26 * A**2 + 6.3023e27 * A + 2.12e28)
    if abs(ablated / n_pellet - 1) > 0.01:
        raise RuntimeError('PELLET ablated %.3g of the pellet\'s %.3g electrons' % (ablated, n_pellet))
    print('pellet: %.4g electrons ablated, %.4g deposited in the plasma' % (ablated, deposited.sum()))

    # particles/s and volume inside each label, onto FASTRAN's rho nodes; density per zone, then on the nodes
    edge = np.r_[0., (label[1:] + label[:-1]) / 2, 1.]
    n_in = np.interp(rho, edge, np.r_[0., np.cumsum(deposited)]) * p['freq']
    v_in = np.interp(rho, edge, np.r_[0., np.cumsum(dvol)])
    s = np.interp(rho, (rho[1:] + rho[:-1]) / 2, np.diff(n_in) / np.diff(v_in)) * 1e-19
    return n_in, s


class pellet(Component):
    def __init__(self, services, config):
        Component.__init__(self, services, config)

    def init(self, timeid=0):
        pass

    def step(self, timeid=0):
        from fastran.plasmastate.plasmastate import plasmastate
        from fastran.util import dakota_io
        self.services.stage_state()
        self.services.stage_input_files(self.INPUT_FILES)
        f_state = self.services.get_config_param('CURRENT_STATE')
        f_geqdsk = self.services.get_config_param('CURRENT_EQDSK')

        inpellet = Namelist('inpellet', case='upper')
        dakota_io.update_namelist(self, inpellet)
        p = read_input(inpellet)

        ps = plasmastate('ips', 1)
        ps.read(f_state)
        rho, ne, te, ti = profiles_state(ps)
        write_inputs(rho, ne, te, ti, f_geqdsk, p)
        task = self.services.launch_task(1, self.services.get_working_dir(), os.path.join(self.BIN_PATH, self.BIN),
                                         logfile='xpellet.log')
        if self.services.wait_task(task):
            raise RuntimeError('xpellet failed: see xpellet.log and msg_pellet*')
        n_in, s = read_source(rho, p)

        ps['sn_trans'][0, :] = np.diff(n_in)  # particles/s per zone, what load_vol_profile stores (not mirrored dVol)
        s = ps.dump_vol_profile(rho, 'rho', 'sn_trans', k=0) * 1e-19  # as FASTRAN reads it (as pam_source.dat)
        ps.store(f_state)
        np.savetxt('pellet_source.dat', np.column_stack([rho, s]), header='rho  source [1e19/m^3/s]')
        self.services.update_state()
        self.services.stage_output_files(timeid, self.OUTPUT_FILES)

    def finalize(self, timeid=0):
        pass


if __name__ == '__main__':
    xpellet, f_instate, f_geqdsk = sys.argv[1:4]
    p = read_input(Namelist('inpellet', case='upper'))
    rho, ne, te, ti = profiles_instate(f_instate)
    write_inputs(rho, ne, te, ti, f_geqdsk, p)
    with open('xpellet.log', 'w') as log:
        if subprocess.run([xpellet], stdout=log, stderr=log).returncode:
            raise RuntimeError('xpellet failed: see xpellet.log and msg_pellet*')
    n_in, s = read_source(rho, p)
    np.savetxt('pellet_source.dat', np.column_stack([rho, s]), header='rho  source [1e19/m^3/s]')
