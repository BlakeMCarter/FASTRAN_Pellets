# Mac: bash pull.sh   copies each case (plasma state, pellet and FASTRAN output, logs) to results/, runs plot.py
H=$(cd "$(dirname "$0")" && pwd)
rsync -amL --exclude='simulation_setup/' --exclude='simulation_log/' --include='*/' --include='ips.*' \
  --include='fastran_scenario.config' --include='input/*' --include='SCAN/work/plasma_state/s000001.00001' \
  --include='SCAN/work/fastran_pellet_*/*' --include='**/simulation_results/fastran_post_fastran_*/*' \
  --exclude='*' perlmutter:/pscratch/sd/b/blakemc/pellet_fastran/runs/FASTRAN_Pellets/h98_pellets/ "$H/results/"
/opt/miniconda3/bin/python3 -I -B "$H/plot.py" "$H/results"
