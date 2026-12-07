# Perlmutter login node, a few min: bash "$SCRATCH/FASTRAN_Pellets/FASTRAN/1.1pre_Runs/run.sh"
# Default_Runs with FASTRAN 1.1 (xfastran_ver1.1_prerelease) and AToM conda dev (IPS-FASTRAN v0.16.2), installed
# fastran package (no overlay). Run in $W/runs/FASTRAN_Pellets/1.1pre.
H=$(cd "$(dirname "$0")" && pwd)
W=${PFS_WORK:-$SCRATCH/pellet_fastran}
D=$W/runs/FASTRAN_Pellets/1.1pre
module load python
conda activate /global/common/software/atom/perlmutter/cesol/conda/dev || exit 1
unset PYTHONPATH
export FASTRAN_BIN_NAME=xfastran_ver1.1_prerelease
export SHOT_NUMBER=000001 TIME_ID=00001 HDF5_USE_FILE_LOCKING=FALSE OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
SCI=/opt/cray/pe/libsci/24.07.0/GNU/12.3/x86_64/lib
mkdir -p $W/lib && ln -sf $SCI/libsci_gnu.so.6 $W/lib/libsci_gnu_123.so.6
export LD_LIBRARY_PATH=$W/lib:$SCI:$LD_LIBRARY_PATH
rm -rf $D && mkdir -p $D && cp -r "$H/fastran_scenario.config" "$H/perlmutter.conf" "$H/input" $D/ && cd $D || exit 1
python -c "import fastran; print('fastran package:', fastran.__file__)"
echo "FASTRAN: $FASTRAN_BIN_DIR/xfastran_ver1.1_prerelease"
time ips.py --simulation=fastran_scenario.config --platform=perlmutter.conf --log=ips.log > ips.out 2> ips.err
echo "exit code $?; result: $D/summary/f000001.00001"
