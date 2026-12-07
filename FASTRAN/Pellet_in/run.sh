# Perlmutter login node: bash "$SCRATCH/FASTRAN_Pellets/FASTRAN/Pellet_in/run.sh" [pam pam_nodrift gauss pellet_k0 pellet_k5]
# (default all five, one after the other, ~2 min each). Environment: FASTRAN/setup/env.sh (conda dev, FASTRAN 1.1,
# overlay with the pellet components, PAM python, xpellet). Runs in $PFS_WORK/runs/FASTRAN_Pellets/pellet_in/<case>.
H=$(cd "$(dirname "$0")" && pwd)
. "$H/../setup/env.sh" || exit 1
for C in ${@:-pam pam_nodrift gauss pellet_k0 pellet_k5}; do
  D=$PFS_WORK/runs/FASTRAN_Pellets/pellet_in/$C
  rm -rf $D && mkdir -p $D && cp -r "$H/fastran_scenario.config" "$H/perlmutter.conf" "$H/input" $D/ && cd $D || exit 1
  case $C in
    pam)       PEL=pellet_pam;   rm input/inpellet input/inpellet_gauss ;;
    pam_nodrift) PEL=pellet_pam; rm input/inpellet input/inpellet_gauss   # PAM's ablation profile: no drift
               sed -i 's/^\( *drift *= *\)[0-9]*/\10/' input/inpam ;;
    gauss)     PEL=pellet_model; mv input/inpellet_gauss input/inpellet; rm input/inpam ;;
    pellet_k*) PEL=pellet;       rm input/inpam input/inpellet_gauss
               sed -i "s/^\( *k_pel *= *\)[0-9]*/\1${C#pellet_k}/" input/inpellet ;;
    *) echo "run.sh: case is pam, pam_nodrift, gauss, pellet_k0 or pellet_k5"; exit 1 ;;
  esac
  sed -i -e "s/PEL_COMPONENT/$PEL/" -e "s/^RUN_COMMENT = .*/& ($C)/" fastran_scenario.config
  echo "== $C ($PEL)"
  ips.py --simulation=fastran_scenario.config --platform=perlmutter.conf --log=ips.log > ips.out 2> ips.err
  echo "exit code $?"; grep -h -E "ablated|deposited" SCAN/work/fastran_pellet_*/*.log 2>/dev/null | tail -2
done
