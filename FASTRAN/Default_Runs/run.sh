# Perlmutter login node, ~2 min: bash "$SCRATCH/FASTRAN_Pellets/FASTRAN/Default_Runs/run.sh"
# The published default: AToM conda `latest` (IPS-FASTRAN v0.16.1, FASTRAN xfastran_ver1.00_ser) on the installed
# fastran package (no overlay), AToM example1 deck, UCR-P instate and inhcd. Run in $W/runs/FASTRAN_Pellets/default.
H=$(cd "$(dirname "$0")" && pwd)
W=${PFS_WORK:-$SCRATCH/pellet_fastran}
D=$W/runs/FASTRAN_Pellets/default
module load python
conda activate /global/common/software/atom/perlmutter/cesol/conda/latest || exit 1
unset PYTHONPATH
export SHOT_NUMBER=000001 TIME_ID=00001 HDF5_USE_FILE_LOCKING=FALSE OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
# ver1.00 asks for libsci_gnu_123.so.6, no longer on Perlmutter: the same library (LibSci 24.07, GCC 12.3) under that name
SCI=/opt/cray/pe/libsci/24.07.0/GNU/12.3/x86_64/lib
mkdir -p $W/lib && ln -sf $SCI/libsci_gnu.so.6 $W/lib/libsci_gnu_123.so.6
export LD_LIBRARY_PATH=$W/lib:$SCI:$LD_LIBRARY_PATH
rm -rf $D && mkdir -p $D && cp -r "$H/fastran_scenario.config" "$H/perlmutter.conf" "$H/input" $D/ && cd $D || exit 1
python -c "import fastran; print('fastran package:', fastran.__file__)"
echo "FASTRAN: $FASTRAN_BIN_DIR/$FASTRAN_SERIAL_BIN_NAME"
time ips.py --simulation=fastran_scenario.config --platform=perlmutter.conf --log=ips.log > ips.out 2> ips.err
echo "exit code $?; result: $D/summary/f000001.00001"
