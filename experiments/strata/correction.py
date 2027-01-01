"""Verify the original receipt and limit the repair to the import and its audit hook."""
from pathlib import Path
from hashlib import sha256
import json


def analysis_time():
    root = Path(__file__).resolve().parent
    receipt = json.loads((root/"receipts/analysis.json").read_text())
    frozen = (root/"incident/analyze_strata.py").read_bytes()
    if receipt["files"]!={"analyze_strata.py":sha256(frozen).hexdigest()}:
        raise ValueError("archived analysis does not match its pre-draw receipt")
    fixed = frozen.replace(b"from design import LOCK,",b"from correction import analysis_time\nfrom design import PARENTS,LOCK,",1)
    fixed = fixed.replace(b'seal("analysis",[ROOT/"analyze_strata.py"],True)',b'analysis_time()',1)
    if fixed!=(root/"analyze_strata.py").read_bytes():
        raise ValueError("changes outside documented import fix")
    return receipt["time"]
