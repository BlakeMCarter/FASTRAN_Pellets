# once: the python PAM runs in (numpy < 2 and scipy < 1.14 for PAM):  bash setup_pamenv.sh
. $(dirname $0)/../../FASTRAN/setup/env.sh || exit 1
E=$PFS_WORK/pamenv
rm -rf $E
# conda only for python itself (a long package list made the solver hang for > 15 min); the rest from pip wheels
conda create -y -p $E -c conda-forge --override-channels python=3.10 pip
env -u PYTHONPATH $E/bin/python -m pip install "numpy<2" "scipy<1.14" matplotlib xarray pandas netcdf4 h5py dask \
  uncertainties pint pyyaml tqdm psutil pexpect requests omfit_classes omas fortranformat
env -u PYTHONPATH $E/bin/python -I -c "import numpy, scipy, omfit_classes; print('PAM python ready:', numpy.__version__, scipy.__version__)"
