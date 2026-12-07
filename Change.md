# Settings to change

## Perlmutter
`FASTRAN/setup/env.sh`, top block:
- `PFS` – where this repo sits on Perlmutter (`$SCRATCH/FASTRAN_Pellets`)
- `PFS_WORK` – where setup builds and runs go (`$SCRATCH/pellet_fastran`)
- `PFS_ACCOUNT` – your NERSC project (`atom`)
- `PFS_FASTRAN` – `new` (FASTRAN 1.1, AToM conda `dev`) or `old` (1.00, `latest`)

Also `FASTRAN/Full_Run_SAT0/run.sh`: `sbatch -A atom`.

FASTRAN, EFIT and the conda environments come from `/global/common/software/atom`: you need to be in an AToM NERSC project.

## Mac
- `FASTRAN/setup/push.sh`: `perlmutter:/pscratch/sd/b/blakemc/` → your `$SCRATCH`
- `FASTRAN/*/pull.sh`, `FASTRAN/SAT0_Pellets/pull_cont.sh`:
  - `perlmutter:/pscratch/sd/b/blakemc/pellet_fastran/` → your `$PFS_WORK`
  - `/opt/miniconda3/bin/python3` → a python with numpy, matplotlib, netCDF4
- `perlmutter` is an ssh host name in `~/.ssh/config`
- `Pellet_Models/PELLET/build.sh` (Mac only): MacPorts `gfortran-mp-15` and netCDF in `/opt/local`
- `Pellet_Models/PELLET/tests/run.sh`: `IPS_FASTRAN` (clone of github.com/ORNL-Fusion/ips-fastran), `PY`

## Not in this repo
- PELLET source: `git clone -b prl-edits https://github.com/BlakeMCarter/Pellets`, copy its `src/` to
  `Pellet_Models/PELLET/src/`, then `bash Pellet_Models/PELLET/build.sh`.
- PAM source (OMFIT, private: github.com/gafusion/OMFIT-source, needs OMFIT access): copy `modules/PAM/LIB`,
  `modules/PAM/SCRIPTS` to `Pellet_Models/PAM/PAM/`. Runs here used commit `f51815e93b`; branch `HPI2_Fix` differs in
  `OMFITlib_pelletDensityModel.py` and `OMFITlib_pelletDriftModel.py`.
