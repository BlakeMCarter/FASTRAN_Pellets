# Perlmutter login node: bash "$SCRATCH/FASTRAN_Pellets/FASTRAN/Full_Run_SAT0/run.sh" [time limit, default 01:00:00] [IRELAX]
# Copies this deck to $W/runs/FASTRAN_Pellets/full_sat0 and submits job.sh there (shared QOS, 40 tasks, account atom).
# IRELAX (e.g. flux_match): sets irelax in infastran; run folder full_sat0_<IRELAX>.
H=$(cd "$(dirname "$0")" && pwd)
W=${PFS_WORK:-$SCRATCH/pellet_fastran}
D=$W/runs/FASTRAN_Pellets/full_sat0${2:+_$2}
rm -rf $D && mkdir -p $D && cp -r "$H/fastran_scenario.config" "$H/perlmutter.conf" "$H/input" $D/ && cd $D || exit 1
[ -n "$2" ] && sed -i "s/^\( *irelax *= *\)'[a-z_]*'/\1'$2'/" input/infastran && grep -i irelax input/infastran
sbatch -A atom -C cpu -q shared -n 40 -c 2 -t ${1:-01:00:00} -J full_sat0${2:+_$2} -o job.out -e job.err --export=ALL,W=$W "$H/job.sh"
