# Mac: run PELLET stand-alone on each test plasma (HFS midplane pellet) and compare with expected_source.dat.
#   bash run.sh          needs ../bin/xpellet (bash ../build.sh) and ORNL's ips-fastran python (Namelist, g-file reader)
T=$(cd "$(dirname "$0")" && pwd)
F=${IPS_FASTRAN:-$HOME/Desktop/Projects/IPS-FASTRAN_Wrappers/ips-fastran}
export PYTHONPATH=$F/lib/namelist:$F/src
PY=${PY:-/opt/miniconda3/bin/python3}
for C in ucrp iter_15MA d3d_183244; do
  [ -d $T/$C ] || continue
  cd $T/$C && echo "== $C" && $PY -W ignore -B $T/../pellet.py $T/../bin/xpellet instate geqdsk || exit 1
  $PY -c "import numpy as np; a, b = np.loadtxt('pellet_source.dat'), np.loadtxt('expected_source.dat'); print('   source matches expected' if np.allclose(a, b, rtol=1e-3, atol=1e-3 * b[:, 1].max()) else '   SOURCE DIFFERS from expected_source.dat')"
done
