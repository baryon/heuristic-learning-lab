"""Run this file for the first few outcomes, or import games('base') for RGB traces."""
from pathlib import Path
import base64
import json
import zlib

HERE = Path(__file__).resolve().parent


def games(name="base"):
    items = json.loads((HERE/(name+".visible.json")).read_text())
    for row in items:
        for frame in row["frames"]:
            if frame[0]:
                frame[0] = zlib.decompress(base64.b64decode(frame[0]))
    return items


if __name__=="__main__":
    for item in games()[:6]:
        print(item["index"],item["variant"],item["status"],item["score"],len(item["frames"]))
