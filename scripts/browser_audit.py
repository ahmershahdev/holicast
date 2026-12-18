"""Run five isolated browser users against a private Docker test deployment."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4


def main():
    root = Path(__file__).resolve().parents[1]
    compose = [
        "docker", "compose", "-f", str(root / "tests/browser/compose.yml"),
        "-p", f"holicast-audit-{uuid4().hex[:10]}",
    ]
    subprocess.run([sys.executable, "scripts/build_site.py"], cwd=root, check=True)
    results = []
    try:
        subprocess.run([*compose, "up", "-d", "--build", "--wait", "web"], cwd=root, check=True)
        with ThreadPoolExecutor(max_workers=5) as pool:
            def user(profile):
                return subprocess.run(
                    [*compose, "run", "--rm", "-T", "--no-deps", "-e", f"PROFILE={profile}", "user"],
                    cwd=root, text=True, capture_output=True, timeout=240,
                )

            for index, result in enumerate(pool.map(user, range(5))):
                print(f"User {index + 1}: {result.stdout}", flush=True)
                if result.stderr:
                    print(result.stderr, file=sys.stderr, flush=True)
                if result.returncode == 0:
                    results.append(json.loads(result.stdout.strip().splitlines()[-1]))
        if len(results) != 5:
            raise RuntimeError(f"Only {len(results)} of 5 browser users passed")
        print(json.dumps({"users": len(results), "results": results}, indent=2))
    finally:
        subprocess.run([*compose, "down", "--remove-orphans", "--volumes"], cwd=root, check=True)


if __name__ == "__main__":
    main()
