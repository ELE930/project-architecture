"""Preview a fictional sidebar using temporary files. No desktop connection."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[1] / "scripts" / "team.py"
# The role keys come from the stand example. IDs and titles are fictional.
BINDINGS = {
    "00": ("demo-stand-lead", "Stand project", True),
    "design": ("demo-stand-design", "Mechanical design", False),
    "drawings": ("demo-stand-drawings", "Drawing revisions", False),
    "testing": ("demo-stand-tests", "Load tests", False),
    "records": ("demo-stand-records", "Measurement logs", False),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extra", action="store_true",
                        help="Include a conversation with no assigned role.")
    args = parser.parse_args()
    sample = json.loads((HERE / "项目架构" / "team.json").read_text(encoding="utf-8"))
    for node in sample["nodes"]:
        key = node.get("key", node["index"])
        node["thread"], node["original"], _ = BINDINGS[key]
    sample["inventory"] = [node["thread"] for node in sample["nodes"]]

    # Simulate a separate inventory in a different order. Real projects must
    # obtain this list independently from their host, never from team.json.
    observed = [
        {"id": tid, "projectId": "folding-stand-demo", "title": title,
         "protected": protected}
        for tid, title, protected in reversed(list(BINDINGS.values()))
    ]
    if args.extra:
        observed.append({"id": "demo-stand-extra", "projectId": "folding-stand-demo",
                         "title": "Unassigned review"})

    with tempfile.TemporaryDirectory(prefix="stand-preview-") as folder:
        path = Path(folder)
        manifest = path / "项目架构" / "team.json"
        manifest.parent.mkdir()
        inventory = path / "live.json"
        manifest.write_text(json.dumps(sample), encoding="utf-8")
        inventory.write_text(json.dumps({"project_id": "folding-stand-demo",
                                         "threads": observed}), encoding="utf-8")
        return subprocess.call([sys.executable, "-B", CLI, "layout", manifest,
                                "--live", inventory])


if __name__ == "__main__":
    raise SystemExit(main())
