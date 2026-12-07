# Mac: bash pull.sh   copies the Section 7 runs to results/ and runs plot.py
H=$(cd "$(dirname "$0")" && pwd)
rsync -amL --exclude='simulation_setup/' --exclude='simulation_log/' --include='*/' --include='ips.*' --include='job.*' \
  --include='fastran_scenario.config' --exclude='input/*_restart' --include='input/*' \
  --include='**/simulation_results/fastran_tr_fastran_*/*' \
  --exclude='*' perlmutter:/pscratch/sd/b/blakemc/pellet_fastran/runs/FASTRAN_Pellets/sat0_convergence/ "$H/results/"
/opt/miniconda3/bin/python3 -I -B "$H/plot.py" "$H/results"
