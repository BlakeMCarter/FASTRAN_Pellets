#!/bin/bash -l
# Slurm job submitted by run.sh, in the run folder. Environment as 1.1pre_Runs/run.sh (conda dev, FASTRAN 1.1).
module load python
conda activate /global/common/software/atom/perlmutter/cesol/conda/dev || exit 1
unset PYTHONPATH
export FASTRAN_BIN_NAME=xfastran_ver1.1_prerelease
export SHOT_NUMBER=000001 TIME_ID=00001 HDF5_USE_FILE_LOCKING=FALSE OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export SRUN_CPUS_PER_TASK=2
SCI=/opt/cray/pe/libsci/24.07.0/GNU/12.3/x86_64/lib
mkdir -p $W/lib && ln -sf $SCI/libsci_gnu.so.6 $W/lib/libsci_gnu_123.so.6
export LD_LIBRARY_PATH=$W/lib:$SCI:$LD_LIBRARY_PATH
python -c "import fastran; print('fastran package:', fastran.__file__)"
time ips.py --simulation=fastran_scenario.config --platform=perlmutter.conf --log=ips.log > ips.out 2> ips.err
echo "exit code $?"
