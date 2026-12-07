# Mac: bash pull.sh   copies the 1.1pre run back to results/ and runs Default_Runs/show.py on it
H=$(cd "$(dirname "$0")" && pwd)
rsync -amL --exclude='simulation_setup/' --exclude='simulation_log/' --include='*/' --include='summary/*' --include='ips.*' \
  --include='fastran_scenario.config' --include='input/*' \
  --include='**/simulation_results/fastran_tr0_fastran_*/*' \
  --exclude='*' perlmutter:/pscratch/sd/b/blakemc/pellet_fastran/runs/FASTRAN_Pellets/1.1pre/ "$H/results/"
/opt/miniconda3/bin/python3 -I -B "$H/../Default_Runs/show.py" "$H/results" 'FASTRAN 1.1 (example1 deck, xfastran_ver1.1_prerelease), UCR-P'
