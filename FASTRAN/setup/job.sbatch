#!/bin/bash -l
# submitted by run.sh, which passes PFS on
. $PFS/FASTRAN/setup/env.sh || exit 1
# one physical core per srun task
export SRUN_CPUS_PER_TASK=2
python -c "import fastran; print('fastran from', fastran.__file__)"
ips.py --simulation=fastran_scenario.config --platform=perlmutter.conf --log=ips.log > ips.out 2> ips.err
