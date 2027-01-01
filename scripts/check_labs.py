"""Run standalone, dependency-free 2027 Python labs in isolated interpreters."""

import subprocess
import sys
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    labs = sorted(
        path for path in (root / "labs" / "2027").rglob("*.py") if not path.name.startswith("_")
    )
    if not labs:
        print("No standalone 2027 labs on this branch.")
        return

    for lab in labs:
        print(f"Running {lab.relative_to(root)}", flush=True)
        subprocess.run([sys.executable, "-I", str(lab)], cwd=root, check=True, timeout=60)
    print(f"Passed {len(labs)} standalone lab(s).")


if __name__ == "__main__":
    main()
