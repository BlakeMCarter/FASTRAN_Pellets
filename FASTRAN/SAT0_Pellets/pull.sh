# Mac: bash pull.sh   copies each case (plasma state, pellet and main-loop FASTRAN output, logs) to results/, runs
# ../H98_Pellets/plot.py on the main-loop FASTRAN (fastran_tr_fastran_*)
H=$(cd "$(dirname "$0")" && pwd)
rsync -amL --exclude='simulation_setup/' --exclude='simulation_log/' --include='*/' --include='ips.*' --include='job.*' \
  --include='fastran_scenario.config' --include='input/*' --include='SCAN/work/plasma_state/s000001.00001' \
  --include='SCAN/work/fastran_pellet_*/*' --include='**/simulation_results/fastran_tr_fastran_*/*' \
  --exclude='*' perlmutter:/pscratch/sd/b/blakemc/pellet_fastran/runs/FASTRAN_Pellets/sat0_pellets/ "$H/results/"
/opt/miniconda3/bin/python3 -I -B "$H/../H98_Pellets/plot.py" "$H/results" 'fastran_tr_fastran_*'
