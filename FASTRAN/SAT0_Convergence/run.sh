# Perlmutter login node: bash "$SCRATCH/FASTRAN_Pellets/FASTRAN/SAT0_Convergence/run.sh" [CASE ...]   one job per case
# Section 7: PAM 2.0 mm (Section 6h, sat0_pellets_cont/pam_r2.0) continued 10 more steps from its step-15 state
# (fastran_init_restart), one solver change per case in infastran:
#   v0  none (control)
#   v1  under_relax 0.5, relax_dz 0.05, relax_dz_max 0.02
#   v2  miniter_relax 1
#   v3  ORNL TGLF example: error_e/i 1e-3, maxiter_relax 100, nrho_transport 50 ([fastran] NPROC 50, NPROC_KY 1:
#       n1d = 50 radii, one ky group, so the job fits the shared QOS)
# Runs in $PFS_WORK/runs/FASTRAN_Pellets/sat0_convergence/<case>.
H=$(cd "$(dirname "$0")" && pwd)
. "$H/../setup/env.sh" || exit 1
S=$PFS_WORK/runs/FASTRAN_Pellets/sat0_pellets_cont/pam_r2.0
[ -f $S/SCAN/work/plasma_state/s000001.00001 ] || { echo "no finished run in $S"; exit 1; }
setkey() { if grep -qiE "^\s*$1\s*=" input/infastran; then sed -i -E "s/^(\s*)$1\s*=.*/\1$1 = $2/I" input/infastran
           else sed -i "s#^/\$#  $1 = $2\n/#" input/infastran; fi; }
for C in ${@:-v0 v1 v2 v3}; do
  D=$PFS_WORK/runs/FASTRAN_Pellets/sat0_convergence/$C
  rm -rf $D && mkdir -p $D && cp -r $S/fastran_scenario.config $S/perlmutter.conf $S/input $D/ && cd $D || exit 1
  for f in s:ps_restart g:g_restart i:i_restart; do cp $S/SCAN/work/plasma_state/${f%%:*}000001.00001 input/${f#*:}; done
  NP=40; T=01:00:00
  case $C in
    v0) ;;
    v1) setkey under_relax 0.5; setkey relax_dz 0.05; setkey relax_dz_max 0.02 ;;
    v2) setkey miniter_relax 1 ;;
    v3) setkey error_e 1.0e-3; setkey error_i 1.0e-3; setkey maxiter_relax 100; setkey nrho_transport 50
        sed -i -e '/^\[fastran\]/,/^\[/{s/^\( *NPROC *= *\)40/\150/;s/^\( *NPROC_KY *= *\)2/\11/}' fastran_scenario.config
        NP=52; T=02:00:00
        sed -i -E "s/^((TOTAL_PROCS|PROCS_PER_NODE|CORES_PER_NODE) *= *)40/\1$NP/" perlmutter.conf ;;
    *) echo "run.sh: case is v0, v1, v2 or v3"; exit 1 ;;
  esac
  sed -i "s/^RUN_COMMENT = .*/& (Section 7 $C)/" fastran_scenario.config
  echo "== $C"; grep -iE "under_relax|relax_dz|miniter|maxiter|error_[ei]|nrho_transport" input/infastran | tr -s ' '
  grep -A12 "^\[fastran\]" fastran_scenario.config | grep NPROC | tr -s ' ' | tr '\n' ' '; echo
  sbatch -A $PFS_ACCOUNT -C cpu -q shared -n $NP -c 2 -t $T -J s7_$C -o job.out -e job.err $PFS/FASTRAN/setup/job.sbatch
done
