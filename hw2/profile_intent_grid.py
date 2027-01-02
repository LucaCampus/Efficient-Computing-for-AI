"""Benchmark a gatekeeper or intent grid run on Raspberry Pi 4 using the HW2 profiler."""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--gatekeeper", action="store_true", help="Benchmark the gatekeeper candidates")
    parser.add_argument("--model-dir", type=Path, default=Path("models"))
    parser.add_argument(
        "--text", default="Let's disconnect the humidity sensor from the cloud."
    )
    args = parser.parse_args()
    run = args.run.resolve()
    logs = run / "rpi_logs"
    logs.mkdir(exist_ok=True)
    profiler = Path(__file__).resolve().with_name("profile_onnx_runtime.py")
    failures = 0
    manifests = [("gatekeeper_candidates.csv", "gatekeeper_rpi.csv")] if args.gatekeeper else [
        ("baselines.csv", "baselines_rpi.csv"),
        ("grid.csv", "ranking.csv"),
    ]
    for source, output in manifests:
        with (run / source).open(encoding="utf-8") as stream:
            rows = [
                r
                for r in csv.DictReader(stream)
                if r.get("status", "ok") == "ok" and not r.get("duplicate_of")
            ]
        measured = []
        for i, row in enumerate(rows, 1):
            model = run / row["file"]
            print(f"{i}/{len(rows)} {model.name}", flush=True)
            log = logs / (model.stem + ".txt")
            with (
                tempfile.TemporaryDirectory() as work,
                log.open("w", encoding="utf-8") as f,
            ):
                # The profiler writes its large raw trace in the working directory.
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(profiler),
                        args.text,
                        "--repeat",
                        "100",
                        "--model-dir",
                        str(args.model_dir.resolve()),
                        "--onnx-path",
                        str(model),
                        "--summary-json",
                        "summary.json",
                    ],
                    cwd=work,
                    stdout=f,
                    stderr=subprocess.STDOUT,
                )
                if proc.returncode:
                    failures += 1
                    print(f"Failed, see {log}", file=sys.stderr)
                    continue
                metrics = json.loads(
                    (Path(work) / "summary.json").read_text(encoding="utf-8")
                )
            peak = metrics["arena_peak_bytes"]
            measured.append(
                dict(
                    candidate=row["candidate"],
                    file=row["file"],
                    accuracy_pct=row.get("accuracy_pct", ""),
                    delta_pp=row.get("delta_pp", ""),
                    size_MB=metrics["size_bytes"] / 1e6,
                    median_ms=metrics["median_ms"],
                    arena_peak_MB=None if peak is None else peak / 1e6,
                )
            )
            measured.sort(key=lambda r: (r["size_MB"], r["median_ms"]))
            write_rows(run / output, measured)
    if failures:
        raise SystemExit(f"{failures} benchmarks failed. Check rpi_logs.")


if __name__ == "__main__":
    main()
