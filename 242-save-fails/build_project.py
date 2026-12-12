"""Write the made-up project this scenario saves.

The project has the shape of the reported one: a folder name with apostrophes, one magnetic
structure whose file still holds its view settings, one experiment, an analysis file, a project
record with only its metadata, s.u. rule and a report setting, and reports/report.edi. The entity
files have Windows line endings, as the reported ones did.

The structure, experiment and analysis files are edi's own Co2SiO4 example as it was at the 26.18
release (BSD-3-Clause, https://github.com/enhantica/edi). Its measured intensities are replaced by
made-up numbers, so no measurement is used.

    python build_project.py <parent folder>
"""

import math
import sys
import urllib.request
from pathlib import Path

EDI_COMMIT = "7be7828c5a8e9782df9b30f6d8162acc7931c90c"  # the 26.18 release
EXAMPLE = "docs/user/cli/pd-neut-cwl_cosio-d20_2k/project"
NAME = "P6_3c'm'_example"

PROJECT_RECORD = """_metadata.name             example
_metadata.title            "Untitled Project"
_metadata.description      ?
_metadata.created          "1 Dec 2026 10:00:00"
_metadata.last_modified    "1 Dec 2026 10:30:00"
_metadata.timestamp        ?

_su_format.rule iucr_99

_edi.schema_version 3
_report.html_offline false
"""

REPORT_RECORD = "_edi.schema_version 3\n"


def fetch(relative):
    url = f"https://raw.githubusercontent.com/enhantica/edi/{EDI_COMMIT}/{EXAMPLE}/{relative}"
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read().decode("utf-8")


def made_up_data(text):
    # The rows of the _data loop keep their angle; intensity and its s.u. become a smooth made-up curve.
    lines = text.split("\n")
    out = []
    in_data = False
    for line in lines:
        if line.startswith("_data."):
            in_data = True
            out.append(line)
            continue
        fields = line.split()
        if in_data and len(fields) == 3:
            angle = float(fields[0])
            intensity = 200.0 + 800.0 * math.exp(-(((angle - 40.0) / 3.0) ** 2))
            out.append(f"{fields[0]} {intensity:.1f} {math.sqrt(intensity):.2f}")
            continue
        if in_data and fields:
            in_data = False
        out.append(line)
    return "\n".join(out)


def write_crlf(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))


def main():
    folder = Path(sys.argv[1]) / NAME
    if folder.exists():
        raise SystemExit(f"{folder} exists already")
    write_crlf(folder / "structures" / "cosio.edi", fetch("structures/cosio.edi"))
    write_crlf(folder / "experiments" / "d20.edi", made_up_data(fetch("experiments/d20.edi")))
    write_crlf(folder / "analysis" / "analysis.edi", fetch("analysis/analysis.edi"))
    (folder / "project.edi").write_bytes(PROJECT_RECORD.encode("utf-8"))
    (folder / "reports").mkdir()
    (folder / "reports" / "report.edi").write_bytes(REPORT_RECORD.encode("utf-8"))
    print(folder)


if __name__ == "__main__":
    main()
