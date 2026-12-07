# Mac: bash pull.sh   copies each case's final plasma state, pellet-component output and logs to results/, runs plot.py
H=$(cd "$(dirname "$0")" && pwd)
rsync -amL --include='*/' --include='ips.*' --include='fastran_scenario.config' --include='input/*' \
  --include='SCAN/work/plasma_state/s000001.00001' --include='SCAN/work/fastran_pellet_*/*' \
  --exclude='*' perlmutter:/pscratch/sd/b/blakemc/pellet_fastran/runs/FASTRAN_Pellets/pellet_in/ "$H/results/"
/opt/miniconda3/bin/python3 -I -B "$H/plot.py" "$H/results"
