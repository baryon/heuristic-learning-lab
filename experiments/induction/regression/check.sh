set -e
bash experiments/routes/regression/check.sh
python3 -ISB experiments/routes/verify.py
