"""Verify deployed bytes and fail closed on missing or corrupt policy data."""
from pathlib import Path
import shutil
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
from run import check_package


def main():
    meta = check_package(root)
    if "scripts/policy.py" not in meta["files"]:
        raise ValueError("unregistered policy")
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)/"copy"
        shutil.copytree(root,work)
        policy = work/"scripts/policy.py"
        policy.unlink()
        for payload in (None,b"damaged"):
            if payload:
                policy.write_bytes(payload)
            try:
                check_package(work)
            except (ValueError,FileNotFoundError):
                continue
            raise ValueError("integrity check accepted invalid source")
    print("OK",meta["route"],meta["weights"])


if __name__=="__main__":
    main()
