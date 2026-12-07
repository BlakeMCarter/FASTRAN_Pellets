"""PAM pellet source for IPS-FASTRAN, on the plasma state.

Runs PAM (pam_run.py, in its own python) on the plasma state's ne and Te and the g-file, and
writes the source freq * eff * (deposition of one pellet) into the plasma state as sn_trans.
FASTRAN's plasma state input writer adds sn_trans to its particle source (sion).
"""
import json
import os
import numpy as np
from Namelist import Namelist
from ipsframework import Component
from fastran.plasmastate.plasmastate import plasmastate
from fastran.util import dakota_io

# PFS is set in env.sh; PAM's own python is BIN_PATH/BIN
PAM_RUN = os.environ['PFS'] + '/Pellet_Models/PAM/pam_run.py'
PAM_DIR = os.environ['PFS'] + '/Pellet_Models/PAM/PAM'


def write_case(f_state, f_geqdsk, f_inpam):
    p = Namelist(f_inpam, case='upper')['inpam']
    ps = plasmastate('ips', 1)
    ps.read(f_state)
    # zone values -> rho grid (as pellet.py)
    ne = abs(ps.cell2node_bdry(ps['ns'][0, :] * 1.e-19))  # 1e19 m^-3
    te = abs(ps.cell2node_bdry(ps['Ts'][0, :]))  # keV
    case = dict(pam_dir=PAM_DIR, geqdsk=os.path.abspath(f_geqdsk),
                rho=[float(x) for x in ps['rho'][:]], ne=[float(x) for x in ne], te=[float(x) for x in te],
                radius=p['radius'][0], speed=p['speed'][0], angle=p['angle'][0], tilt=p['tilt'][0],
                frac_d=p['frac_d'][0], drift=int(p['drift'][0]), update_plasma=int(p['update_plasma'][0]),
                ntheta=int(p['ntheta'][0]), dt=p['dt'][0], cloud=p['cloud'][0])
    if 'R_START' in [k.upper() for k in p.keys()]:  # optional straight flight line [m], e.g. a DIII-D port
        case['path'] = [float(p[k][0]) for k in ('r_start', 'z_start', 'r_aim', 'z_aim')]
    json.dump(case, open('pam_case.json', 'w'))
    return p['freq'][0] * p['eff'][0]  # fueling efficiency


def write_source(f_state, rate):
    """PAM's deposition -> sn_trans; returns rho and the source in [1e19 /m^3/s]"""
    out = json.load(open('pam_out.json'))
    ps = plasmastate('ips', 1)
    ps.read(f_state)
    rho = ps['rho'][:]
    s = rate * np.interp(rho, out['rho'], out['n_dep'])  # electrons /m^3/s
    # sum: the plasma state stores particles/s per zone; their total is set to PAM's
    ps.load_vol_profile(rho, s, 'rho', 'sn_trans', k=0, sum=rate * out['N_deposited'])
    s = ps.dump_vol_profile(rho, 'rho', 'sn_trans', k=0) * 1.e-19
    ps.store(f_state)
    return rho, s


class pellet_pam(Component):
    def __init__(self, services, config):
        Component.__init__(self, services, config)

    def init(self, timeid=0):
        pass

    def step(self, timeid=0):
        self.services.stage_state()
        self.services.stage_input_files(self.INPUT_FILES)
        f_state = self.services.get_config_param('CURRENT_STATE')
        f_geqdsk = self.services.get_config_param('CURRENT_EQDSK')

        inpam = Namelist('inpam', case='upper')
        dakota_io.update_namelist(self, inpam)
        inpam.write('inpam')
        rate = write_case(f_state, f_geqdsk, 'inpam')
        task = self.services.launch_task(1, self.services.get_working_dir(), os.path.join(self.BIN_PATH, self.BIN),
                                         '-I', PAM_RUN, 'pam_case.json', 'pam_out.json', logfile='pam.log')
        if self.services.wait_task(task):
            raise RuntimeError('PAM failed: see pam.log')
        rho, s = write_source(f_state, rate)
        np.savetxt('pam_source.dat', np.column_stack([rho, s]), header='rho  sn_trans[1e19/m^3/s]')

        self.services.update_state()
        self.services.stage_output_files(timeid, self.OUTPUT_FILES, save_plasma_state=False)

    def finalize(self, timeid=0):
        pass
