# Perlmutter. Source in every shell:   . FASTRAN/setup/env.sh        (the jobs source it themselves)
# Once:   bash Pellet_Models/PAM/setup_pamenv.sh     python for PAM
#         bash Pellet_Models/PELLET/build.sh         ORNL PELLET binary
#         bash FASTRAN/setup/setup_overlay.sh        private copy of fastran with the pellet components (again after
#                                                    editing pellet.py or pellet_pam.py)
# Run:    bash FASTRAN/<run folder>/run.sh

# ========================= EDIT THIS BLOCK =========================
# where this folder is
export PFS=$SCRATCH/FASTRAN_Pellets
# where the setup scripts build (PAM python, fastran copy) and where the runs go.
export PFS_WORK=$SCRATCH/pellet_fastran
# Slurm account
export PFS_ACCOUNT=atom
# FASTRAN version: new = rewritten xfastran_ver1.1_prerelease with AToM's dev environment (as in ORNL's
# ips-fastran-doc TGLF example); old = xfastran_ver1.00 with the latest environment.  export PFS_FASTRAN=old to switch
export PFS_FASTRAN=${PFS_FASTRAN:-new}
# ===================================================================
if [ "$PFS_FASTRAN" = new ]; then
  PFS_ATOM_ENV=/global/common/software/atom/perlmutter/cesol/conda/dev
  export PFS_OVERLAY=$PFS_WORK/fastran_dev_new
else
  PFS_ATOM_ENV=/global/common/software/atom/perlmutter/cesol/conda/latest
  export PFS_OVERLAY=$PFS_WORK/fastran_dev
fi

if [ ! -f $PFS/Pellet_Models/PAM/PAM/SCRIPTS/run_pam.py ]; then
  echo "env.sh: this folder is not at PFS=$PFS; edit the block at the top of env.sh"
  return 1 2>/dev/null || exit 1
fi

module load python
conda activate $PFS_ATOM_ENV
export SHOT_NUMBER=000001
export TIME_ID=00001
export HDF5_USE_FILE_LOCKING=FALSE
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1

# libsci link for FASTRAN
SCI=/opt/cray/pe/libsci/24.07.0/GNU/12.3/x86_64/lib
mkdir -p $PFS_WORK/lib
ln -sf $SCI/libsci_gnu.so.6 $PFS_WORK/lib/libsci_gnu_123.so.6
export LD_LIBRARY_PATH=$PFS_WORK/lib:$SCI:$LD_LIBRARY_PATH

# new: ${FASTRAN_BIN_NAME} = the Jul 2026 build in default/ (as ORNL's example); FASTRAN/cases name the
# newer latest/xfastran_ver1.1g_mpich_prerelease (23 Oct 2026) in their configs. Preprocess: dev's serial ver1.07
[ "$PFS_FASTRAN" = new ] && export FASTRAN_BIN_NAME=xfastran_ver1.1_prerelease

# copy of the installed fastran with the pellet components added (made by setup_overlay.sh, one per version)
export PYTHONPATH=$PFS_OVERLAY:$PYTHONPATH

# ORNL PELLET binary (made by Pellet_Models/PELLET/build.sh)
export PELLET_BIN_DIR=$PFS/Pellet_Models/PELLET/bin
