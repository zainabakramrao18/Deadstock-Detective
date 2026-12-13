"""Keep the frontend-root Vercel function's inventory assets aligned with Streamlit."""
import argparse
import filecmp
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    assets = [path for directory in ("src", "models", "data") for path in
              (FRONTEND / directory).rglob("*") if path.is_file() and "__pycache__" not in path.parts]
    drift = []
    for deployment in sorted(assets):
        relative = deployment.relative_to(FRONTEND)
        original = ROOT / relative
        if not original.is_file():
            raise SystemExit(f"Missing source asset: {relative}")
        if not filecmp.cmp(original, deployment, shallow=False):
            drift.append(relative)
            if not args.check:
                shutil.copyfile(original, deployment)
    if args.check and drift:
        raise SystemExit("Outdated Vercel assets:\n" + "\n".join(map(str, drift)))


if __name__ == "__main__":
    main()
