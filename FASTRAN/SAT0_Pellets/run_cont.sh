# Perlmutter login node: bash "$SCRATCH/FASTRAN_Pellets/FASTRAN/SAT0_Pellets/run_cont.sh" [NSTEP] [CASE ...]
# Continues finished main-loop runs (default the PAM cases) for NSTEP (default 10) more steps from their final plasma
# state, g-file and instate, with ORNL's fastran_init_restart (no H98 preprocess). Same jobs as run.sh.
# Runs in $PFS_WORK/runs/FASTRAN_Pellets/sat0_pellets_cont/<case>.
H=$(cd "$(dirname "$0")" && pwd)
. "$H/../setup/env.sh" || exit 1
N=${1:-10}; shift
for C in ${@:-pam_r1.0 pam_r1.5 pam_r2.0 pam_r2.5 pam_r3.0}; do
  S=$PFS_WORK/runs/FASTRAN_Pellets/sat0_pellets/$C
  D=$PFS_WORK/runs/FASTRAN_Pellets/sat0_pellets_cont/$C
  [ -f $S/SCAN/work/plasma_state/s000001.00001 ] || { echo "$C: no finished run in $S"; continue; }
  rm -rf $D && mkdir -p $D && cp -r $S/fastran_scenario.config $S/perlmutter.conf $S/input $D/ && cd $D || exit 1
  for f in s:ps_restart g:g_restart i:i_restart; do cp $S/SCAN/work/plasma_state/${f%%:*}000001.00001 input/${f#*:}; done
  sed -i -e 's/IMPLEMENTATION = fastran_init$/IMPLEMENTATION = fastran_init_restart/' \
    -e "s/^\( *NSTEP *= *\)[0-9]*/\1$N/" -e 's/^\( *NSTEP_PREPROCESS *= *\)[0-9]*/\10/' \
    -e "s/^RUN_COMMENT = .*/& (continued $N steps)/" fastran_scenario.config
  cat "$H/restart_block.config" >> fastran_scenario.config
  sbatch -A $PFS_ACCOUNT -C cpu -q shared -n 40 -c 2 -t 01:30:00 -J s6c_$C -o job.out -e job.err $PFS/FASTRAN/setup/job.sbatch
done
