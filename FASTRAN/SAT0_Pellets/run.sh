# Perlmutter login node: bash "$SCRATCH/FASTRAN_Pellets/FASTRAN/SAT0_Pellets/run.sh" [CASE ...]   submits one job per case
# CASE = nopel | pam_rR | pellet_rR (R = pellet radius [mm]; pellet = ORNL PELLET, k_pel 0). Default: nopel and both models
# at 1.0 1.5 2.0 2.5 3.0 mm. Each job: shared QOS, 40 tasks, 1 h, account atom; FASTRAN/setup/job.sbatch (env.sh: conda dev
# + overlay with the pellet components). Runs in $PFS_WORK/runs/FASTRAN_Pellets/sat0_pellets/<case>.
H=$(cd "$(dirname "$0")" && pwd)
. "$H/../setup/env.sh" || exit 1
ALL="nopel"; for R in 1.0 1.5 2.0 2.5 3.0; do ALL="$ALL pam_r$R pellet_r$R"; done
for C in ${@:-$ALL}; do
  D=$PFS_WORK/runs/FASTRAN_Pellets/sat0_pellets/$C
  rm -rf $D && mkdir -p $D && cp -r "$H/fastran_scenario.config" "$H/perlmutter.conf" "$H/input" $D/ && cd $D || exit 1
  case $C in
    nopel)     sed -i -e 's/ EQ HCD PEL TR BC$/ EQ HCD TR BC/' -e '/\[\[PEL\]\]/,+1d' fastran_scenario.config; rm input/inpam input/inpellet ;;
    pam_r*)    sed -i 's/PEL_COMPONENT/pellet_pam/' fastran_scenario.config; rm input/inpellet; F=input/inpam ;;
    pellet_r*) sed -i 's/PEL_COMPONENT/pellet/' fastran_scenario.config; rm input/inpam; F=input/inpellet ;;
    *) echo "run.sh: case is nopel, pam_rR or pellet_rR"; exit 1 ;;
  esac
  [ $C != nopel ] && sed -i "s/^\( *radius *= *\)[0-9.]*/\1${C#*_r}/" $F
  sed -i "s/^RUN_COMMENT = .*/& ($C)/" fastran_scenario.config
  sbatch -A $PFS_ACCOUNT -C cpu -q shared -n 40 -c 2 -t 01:00:00 -J s6_$C -o job.out -e job.err $PFS/FASTRAN/setup/job.sbatch
done
