#!/usr/bin/env python3
"""Report the on-disk handoff status of a numbered ICM pipeline. Read-only.

    python -I _tools/status.py [ROOT]

ROOT defaults to the folder that holds _tools/. Standard library only.
Reads template-style Inputs and Outputs bullets in stages/*/CONTEXT.md and the
first line of each output/check.md. An absent verdict is reported as unrecorded.
"""
import argparse
import re
from pathlib import Path


STAGE = re.compile(r"^(\d+)[_-]")
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
INPUT = re.compile(r"^\s*[-*]\s+(Working|Reference|Example)\b[^:]*:\s*`([^`]+)`", re.I)
OUTPUT = re.compile(r"^\s*[-*]\s+`([^`]+)`\s*->\s*`([^`]+)`")


def declared_paths(contract):
    inputs, outputs = [], []
    section = ""
    for line in contract.read_text(encoding="utf-8-sig").splitlines():
        heading = HEADING.match(line)
        if heading:
            section = heading.group(1).lower()
        elif section == "inputs":
            item = INPUT.match(line)
            if item:
                inputs.append(item.groups())
        elif section == "outputs":
            item = OUTPUT.match(line)
            if item:
                filename, folder = item.groups()
                outputs.append(Path(folder) / filename)
    return inputs, outputs


def verdict(stage):
    check = stage / "output" / "check.md"
    if not check.is_file():
        return "unrecorded (see the stage contract for its check)"
    with check.open(encoding="utf-8-sig") as file:
        first_line = file.readline().strip()
    if first_line == "pass" or first_line.startswith("fail:"):
        return first_line
    return "unrecognized first line in output/check.md"


def presence(path, exists):
    if "{" in str(path) or "}" in str(path):
        return "placeholder"
    return "present" if exists else "missing"


def report(stage, root):
    print(stage.name)
    contract = stage / "CONTEXT.md"
    if not contract.is_file():
        print("  Contract: missing CONTEXT.md")
    else:
        inputs, outputs = declared_paths(contract)
        if not inputs:
            print("  Inputs: no template-style paths declared")
        for kind, path in inputs:
            exists = (stage / path).exists() or (root / path).exists()
            print(f"  {kind}: {path} [{presence(path, exists)}]")
        if not outputs:
            print("  Outputs: no template-style paths declared")
        for path in outputs:
            print(f"  Output: {path.as_posix()} [{presence(path, (stage / path).is_file())}]")
    print(f"  Check: {verdict(stage)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parent.parent)
    root = parser.parse_args().root.resolve()
    pipeline = root / "stages"
    if not pipeline.is_dir():
        parser.error(f"no stages/ directory under {root}")
    numbered = []
    for stage in pipeline.iterdir():
        match = STAGE.match(stage.name)
        if match and stage.is_dir():
            numbered.append((int(match.group(1)), stage.name, stage))
    if not numbered:
        parser.error(f"no numbered stage folders under {pipeline}")
    for _, _, stage in sorted(numbered):
        report(stage, root)


if __name__ == "__main__":
    main()
