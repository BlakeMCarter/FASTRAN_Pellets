# Mac: bash pull_cont.sh   copies the continued runs (run_cont.sh) to results_cont/ and runs plot_cont.py
H=$(cd "$(dirname "$0")" && pwd)
rsync -amL --exclude='simulation_setup/' --exclude='simulation_log/' --include='*/' --include='ips.*' --include='job.*' \
  --include='fastran_scenario.config' --include='input/*' --include='SCAN/work/plasma_state/s000001.00001' \
  --include='SCAN/work/fastran_pellet_*/*' --include='**/simulation_results/fastran_tr_fastran_*/*' \
  --exclude='*' perlmutter:/pscratch/sd/b/blakemc/pellet_fastran/runs/FASTRAN_Pellets/sat0_pellets_cont/ "$H/results_cont/"
/opt/miniconda3/bin/python3 -I -B "$H/plot_cont.py" "$H/results" "$H/results_cont"
