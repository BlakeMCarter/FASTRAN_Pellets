# Run PAM without OMFIT (still need OMFIT access)
import json
import os
import sys
import types
import warnings

import matplotlib
matplotlib.use('Agg')
import numpy as np
import omfit_classes.utils_fusion
from omfit_classes.omfit_eqdsk import OMFITgeqdsk
from omfit_classes.sortedDict import SortedDict

# two imports that only exist inside OMFIT
sys.modules['classes'] = types.ModuleType('classes')
sys.modules['classes'].utils_fusion = omfit_classes.utils_fusion
sys.modules['classes.utils_fusion'] = omfit_classes.utils_fusion
sys.modules['aurora'] = types.ModuleType('aurora')  # Aurora not included here 

# OMFIT PAM file setup
OMFIT_NS = """
from pylab import *
import copy
from matplotlib import pyplot as plt
import numpy, numpy as np
import scipy, scipy.interpolate, scipy.integrate, scipy.constants
from omfit_classes.utils_base import *
from omfit_classes.utils_math import *
from omfit_classes.sortedDict import SortedDict as OMFITtree
"""
LIBS = ['OMFITlib_pelletInfo', 'OMFITlib_functions', 'OMFITlib_pelletAblationModel',
        'OMFITlib_plasmaInfo', 'OMFITlib_pelletDriftModel', 'OMFITlib_pelletDensityModel',
        'OMFITlib_aurora']


def namespace():
    ns = {}
    exec(OMFIT_NS, ns)
    ns['ascii_progress_bar'] = lambda it, *a, **k: it
    return ns


def crossings(p0, d, bR, bZ):
    """distances from p0 along d at which the boundary polygon is crossed"""
    out = []
    for i in range(len(bR) - 1):
        e = np.array([bR[i + 1] - bR[i], bZ[i + 1] - bZ[i]])
        M = np.array([[d[0], -e[0]], [d[1], -e[1]]])
        if abs(np.linalg.det(M)) > 1e-14:
            s, u = np.linalg.solve(M, np.array([bR[i], bZ[i]]) - p0)
            if s > 0 and 0 <= u <= 1:
                out.append(s)
    return sorted(out)


case = json.load(open(sys.argv[1]))
pam_dir = case['pam_dir']

# PAM library, each file as a module (PAM imports them by name)
mods = []
for name in LIBS:
    m = types.ModuleType(name)
    m.__dict__.update(namespace())
    sys.modules[name] = m
    path = os.path.join(pam_dir, 'LIB', name + '.py')
    exec(compile(open(path).read(), path, 'exec'), m.__dict__)
    mods.append(m)

# launch point 5 cm outside the LCFS at poloidal angle 'angle' seen from the axis,
# flying at the axis, turned by 'tilt' (counter-clockwise)
g = OMFITgeqdsk(case['geqdsk'])
g.load()
bR, bZ = np.append(g['RBBBS'], g['RBBBS'][0]), np.append(g['ZBBBS'], g['ZBBBS'][0])
axis = np.array([g['RMAXIS'], g['ZMAXIS']])
a = np.deg2rad(case['angle'])
ray = np.array([np.cos(a), np.sin(a)])
p0 = axis + (crossings(axis, ray, bR, bZ)[0] + 0.05) * ray
t = np.deg2rad(case['tilt'])
d = -np.array([ray[0] * np.cos(t) - ray[1] * np.sin(t), ray[0] * np.sin(t) + ray[1] * np.cos(t)])
if case.get('path'):  # straight line (r0, z0) -> (r1, z1), lab coordinates, replaces angle and tilt
    r0, z0, r1, z1 = case['path']
    p0, d = np.array([r0, z0]), np.array([r1 - r0, z1 - z0]) / np.hypot(r1 - r0, z1 - z0)
v, dt = case['speed'], case['dt']  # m/s, ms
t_end = np.ceil(1.15 * crossings(p0, d, bR, bZ)[-1] / v * 1e3 / dt) * dt  # to the far LCFS + 15 %, ms
fd, cloud = case['frac_d'], case['cloud']
DRIFT = {0: 0.0, 1: 'HPI2 scaling', 2: 'Parks simplified', 3: 'PRL ITER scaling'}

pam = {
    'input': dict(time_start=0.0, time_end=t_end, dt=dt, numPelletTypes=1, ntheta=case['ntheta'],
                  ntransport=201, save2Ddata=False, Bt_exp=-0.35, btDepend=True, use_aurora=False,
                  update_plasma=bool(case['update_plasma']), coupled=False, field=3, generateODS=False,
                  updateODS=False, save_time_data=False, D_z=1.0, k_z=1.0, nimrod_diffusion=False,
                  n_rep_nimrod=5),
    'equilibrium': dict(rho=np.array(case['rho']), ne=np.array(case['ne']) * 0.1,  # 1e19 -> 1e20
                        Te=np.array(case['te'])),
    'pellet1': dict(nlayers=1, velocity=[v * d[0], v * d[1], 0.0], vcoordsys=2,
                    position=[p0[0], p0[1], 0.0], pcoordsys=2, injection_times=[0.0],
                    Rshift=DRIFT[case['drift']], source_model='2DGaussian', cloudFactor=cloud,
                    cloudFactorR=cloud, cloudFactorZ=cloud, xpo=2.0, cloud_delay=0.0, cloud_mach=1.0,
                    c_perp=0.02, rigid_shift=0.0,
                    layer1=dict(ncomponents=2, model='dt', ratiolist=[fd, 1 - fd], complist=['d', 't'],
                                thickness=case['radius'] * 0.1)),  # mm -> cm
    'aurora': dict(n_rep=10, D_z=1.0, V_z=0.0, k_z=1.0, imp='Ne'),
}

# the OMFIT tree that run_pam.py reads and writes
root = SortedDict()
root['INPUTS'] = SortedDict()
root['INPUTS']['gEQDSK'] = g
root['INPUTS']['pam.in'] = pam
root['OUTPUTS'] = SortedDict()
root['SETTINGS'] = {'EXPERIMENT': {'runid': 'ips', 'device': 'IPS'}}
root['RUN_DB'] = SortedDict()
for m in mods:
    m.root = root
sys.modules['OMFITlib_aurora'].scratch = {}

ns = namespace()
ns['root'] = root
ns['defaultVars'] = lambda **kw: [ns.setdefault(k, x) for k, x in kw.items()]
path = os.path.join(pam_dir, 'SCRIPTS', 'run_pam.py')
with warnings.catch_warnings():
    warnings.simplefilter('ignore')
    exec(compile(open(path).read(), path, 'exec'), ns)

# deposition of one pellet: electrons / m^3 on PAM's rho grid
out = root['OUTPUTS']['pellet1'][0.0]
real = lambda x: np.real(np.asarray(x, dtype=complex)).ravel()
n = sum(real(out['n' + k[1:]]) for k in out if k.startswith('G'))  # all species
n = np.where(np.isfinite(n), n, 0.0)
rho = real(root['OUTPUTS']['plasma']['rho_transport'])
vol = real(root['OUTPUTS']['plasma']['vol'])
n_dep = float(np.trapz(n, vol))
n_abl = sum(real(out[k]).sum() for k in out if k.startswith('G')) * dt * 1e-3  # electrons/s x s, as PAM adds them
json.dump(dict(rho=rho.tolist(), vol=vol.tolist(), n_dep=n.tolist(), N_deposited=n_dep, N_ablated=n_abl),
          open(sys.argv[2], 'w'))
print('PAM: %.4g electrons ablated, %.4g deposited inside the LCFS, peak at rho %.3f' % (n_abl, n_dep, rho[np.argmax(n)]))
