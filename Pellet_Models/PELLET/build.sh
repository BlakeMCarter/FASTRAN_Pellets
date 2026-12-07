# ORNL PELLET (src/ = src/ of github.com/BlakeMCarter/Pellets, branch prl-edits) -> bin/xpellet next to this file.   bash build.sh
# Perlmutter: on a login node, after . FASTRAN/setup/env.sh (PELLET_BIN_DIR points at this bin/).
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=$HERE/bin
SRC=$HERE/src
if [ "$(uname)" = Darwin ]; then
  FC="gfortran-mp-15 -I/opt/local/include"; LIBS="-L/opt/local/lib -lnetcdff"; export MACOSX_DEPLOYMENT_TARGET=14.0
else  # plain gfortran: PELLET is serial, and ftn's MPI link fails on login nodes
  module load PrgEnv-gnu cray-hdf5 cray-netcdf
  FC="gfortran -I$NETCDF_DIR/include"; LIBS="-L$NETCDF_DIR/lib -lnetcdff -Wl,-rpath,$NETCDF_DIR/lib"
fi
rm -rf "$OUT" && mkdir -p "$OUT" && cp "$SRC"/*.f90 "$OUT" && cd "$OUT" || exit 1
cp "$SRC"/COMMIT "$OUT" 2>/dev/null
$FC -O1 -std=legacy -ffree-line-length-none -w -o xpellet spec_kind_mod.f90 linear1_mod.f90 spline1_mod.f90 \
  ajax_mod.f90 fluxav_mod.f90 x_mod.f90 mirth_mod.f90 prl_mod_intel.f90 pellet_mod.f90 track_mod.f90 write_mod.f90 \
  setup_ajax.f90 pellet_dr.f90 $LIBS || exit 1
ls -l "$OUT/xpellet"; cat "$OUT/COMMIT" 2>/dev/null
