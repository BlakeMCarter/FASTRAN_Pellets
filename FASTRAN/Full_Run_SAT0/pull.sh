# Mac: bash pull.sh [IRELAX]   copies the run back to results/ (or results_<IRELAX>/: summary, logs, each main-loop
# FASTRAN's output) and runs show.py
H=$(cd "$(dirname "$0")" && pwd)
R=$H/results${1:+_$1}
rsync -amL --exclude='simulation_setup/' --exclude='simulation_log/' --include='*/' --include='summary/*' --include='ips.*' \
  --include='job.*' --include='fastran_scenario.config' --include='input/*' \
  --include='**/simulation_results/fastran_tr_fastran_*/*' --include='**/simulation_results/fastran_tr0_fastran_*/fastran_*.nc' \
  --exclude='*' perlmutter:/pscratch/sd/b/blakemc/pellet_fastran/runs/FASTRAN_Pellets/full_sat0${1:+_$1}/ "$R/"
/opt/miniconda3/bin/python3 -I -B "$H/show.py" "$R"
