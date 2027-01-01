set -e
bash experiments/crossover/regression/check.sh
python3 -ISB experiments/crossover/verify.py
python3 -ISB experiments/crossover/test_study.py -v
python3 -ISB docs/audits/T36-T37/check.py
