# Mac: bash pull.sh   copies the Default_Runs run back to results/ (summary, logs, FASTRAN's output of each step) and runs show.py
H=$(cd "$(dirname "$0")" && pwd)
rsync -amL --exclude='simulation_setup/' --exclude='simulation_log/' --include='*/' --include='summary/*' --include='ips.*' \
  --include='run.log' --include='fastran_scenario.config' --include='input/*' \
  --include='**/simulation_results/fastran_tr0_fastran_*/fastran_*.nc' --include='**/simulation_results/fastran_tr0_fastran_*/xfastran_*.log' \
  --exclude='*' perlmutter:/pscratch/sd/b/blakemc/pellet_fastran/runs/FASTRAN_Pellets/default/ "$H/results/"
/opt/miniconda3/bin/python3 -I -B "$H/show.py" "$H/results"
