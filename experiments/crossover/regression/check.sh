set -e
python3 -ISB tools/verify.py
python3 -ISB experiments/transfer/test_lab.py -v
python3 -ISB tools/verify_transfer.py --smoke
python3 -ISB experiments/blind/analyze.py
python3 -ISB experiments/blind/reader.py --check
python3 -ISB experiments/blind/offline.py --host
python3 -ISB experiments/method/analyze.py
python3 -ISB experiments/method/reader.py --check
python3 -ISB experiments/method/check_offline.py --host
python3 -ISB experiments/forecast/test_forecast.py -v
python3 -ISB experiments/forecast/analyze.py
python3 -ISB experiments/forecast/reader.py --check
python3 -ISB experiments/review/test_review.py -v
python3 -ISB experiments/review/score.py
python3 -ISB experiments/review/reader.py --check
python3 -ISB experiments/challenge/test_challenge.py -v
python3 -ISB experiments/challenge/score.py
python3 -ISB experiments/challenge/reader.py --check
python3 -ISB experiments/strata/test_strata.py -v
python3 -ISB experiments/strata/analyze_strata.py
python3 -ISB experiments/strata/reader.py --check
python3 -ISB experiments/adaptive/verify.py
python3 -ISB experiments/adaptive/test_adaptive.py -v
python3 -ISB experiments/adaptive/test_masks.py -v
python3 -ISB experiments/adaptive/accept.py
