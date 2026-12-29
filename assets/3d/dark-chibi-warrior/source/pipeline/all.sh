set -e
python3 assemble.py > a.log 2>&1 || { tail -5 a.log; exit 1; }
python3 bake.py ${1:-all} 2>&1 | grep -E 'rror' || true
python3 hairtex.py; python3 anim.py > an.log; python3 export.py ../../runtime 2>&1 | grep -iE 'error' || true; python3 catalog.py ../../runtime
