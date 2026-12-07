# Perlmutter, once per FASTRAN version (PFS_FASTRAN in env.sh) and again after editing a component:  bash setup_overlay.sh
# a private copy of the installed fastran package with the pellet components added (nothing else changed)
. $(dirname $0)/env.sh || exit 1
DEV=$PFS_OVERLAY
SRC=$(env -u PYTHONPATH python -c "import fastran, os; print(os.path.dirname(fastran.__file__))")
if [ ! -d "$SRC/solver" ]; then echo "setup_overlay.sh: installed fastran not found"; exit 1; fi
mkdir -p $DEV/fastran
rsync -a --delete --exclude=__pycache__ $SRC/ $DEV/fastran/
cp $PFS/Pellet_Models/PELLET/pellet.py $PFS/Pellet_Models/PAM/pellet_pam.py $PFS/Pellet_Models/Gaussian/pellet_model.py $DEV/fastran/heating/
python -c "import fastran; print('fastran from', fastran.__file__)"
python -c "import fastran.heating.pellet, fastran.heating.pellet_pam, fastran.heating.pellet_model; print('pellet, pellet_pam, pellet_model import OK')"
