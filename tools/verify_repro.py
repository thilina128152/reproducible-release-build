#!/usr/bin/env python3
"""Check that the release build is reproducible.

  python tools/verify_repro.py [--keep] [--build-cmd "python build.py"]

What it does:

1. Copies the working tree (without .git, dist, build, __pycache__) into two
   different folders inside .repro-tmp/ - the second one has a longer, different
   path, like a second machine or a CI runner would.
2. Makes the second copy look like a fresh checkout made at another time:
   every file gets a new modification time (and, on Linux/macOS, group-write
   permission, as a different umask would give).
3. Runs the build in each copy with a different environment: a different
   time zone and a different PYTHONHASHSEED. It waits two seconds between builds.
4. Compares the two dist/*.tar.gz files byte for byte and explains every
   difference it finds.

Exit code 0 = IDENTICAL, 1 = DIFFERENT, 2 = the build failed or was not found.
Your build must not need any special environment variable to pass this check.
Standard library only.
"""
import argparse
import glob
import os
import shlex
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from artifact_diff import compare, read_artifact, strip_prefix  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(REPO, ".repro-tmp")
IGNORE = shutil.ignore_patterns(".git", "dist", "build", ".repro-tmp", "__pycache__", "*.pyc")


def copy_tree(dest):
    shutil.copytree(REPO, dest, ignore=IGNORE)


def fresh_checkout_look(root):
    later = time.time() + 3 * 3600 + 17
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            path = os.path.join(dirpath, name)
            os.utime(path, (later, later))
            if os.name == "posix":
                os.chmod(path, os.stat(path).st_mode | 0o020)


def run_build(cwd, build_cmd, tz, hashseed, label):
    env = dict(os.environ)
    env["TZ"] = tz
    env["PYTHONHASHSEED"] = str(hashseed)
    env.pop("SOURCE_DATE_EPOCH", None)
    cmd = shlex.split(build_cmd, posix=(os.name == "posix"))
    if cmd and cmd[0] in ("python", "python3"):
        cmd[0] = sys.executable
    print(f"[{label}] building in {cwd}")
    print(f"[{label}] TZ={tz} PYTHONHASHSEED={hashseed}")
    result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    for line in (result.stdout + result.stderr).splitlines():
        print(f"[{label}]   {line}")
    if result.returncode != 0:
        print(f"[{label}] build failed with exit code {result.returncode}")
        return None
    found = sorted(glob.glob(os.path.join(cwd, "dist", "*.tar.gz")))
    if len(found) != 1:
        print(f"[{label}] expected exactly one dist/*.tar.gz, found {len(found)}")
        return None
    return found[0]


def gitignored_members(art):
    """Members that git would ignore: they exist only on this machine, not in CI."""
    if shutil.which("git") is None or not os.path.isdir(os.path.join(REPO, ".git")):
        return []
    # A member such as "kathavan_api/x.py" may live at "src/kathavan_api/x.py" in the repo.
    candidates = {}
    for m in art["members"]:
        name = strip_prefix(m["name"])
        for path in (name, "src/" + name):
            candidates.setdefault(path, name)
    payload = ("\0".join(candidates) + "\0").encode("utf-8")
    proc = subprocess.run(["git", "check-ignore", "--no-index", "--stdin", "-z"], cwd=REPO,
                          input=payload, capture_output=True)
    matched = [p for p in proc.stdout.decode("utf-8", errors="replace").split("\0") if p]
    return sorted({candidates[p] for p in matched if p in candidates})


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--build-cmd", default="python build.py")
    p.add_argument("--keep", action="store_true", help="keep .repro-tmp/ for inspection")
    args = p.parse_args(argv)

    if os.path.exists(WORK):
        shutil.rmtree(WORK)
    dir_a = os.path.join(WORK, "a", "kathavan-api")
    dir_b = os.path.join(WORK, "second-machine", "checkouts", "2026", "kathavan-api")
    copy_tree(dir_a)
    copy_tree(dir_b)
    fresh_checkout_look(dir_b)

    if os.name == "nt":
        tz_a, tz_b = "UTC0", "IST-5:30"
    else:
        tz_a, tz_b = "UTC", "Asia/Kolkata"

    art_a = run_build(dir_a, args.build_cmd, tz_a, 11, "build A")
    time.sleep(2.1)
    art_b = run_build(dir_b, args.build_cmd, tz_b, 4242, "build B")
    if art_a is None or art_b is None:
        print("RESULT: BUILD FAILED")
        return 2

    a, b = read_artifact(art_a), read_artifact(art_b)
    print()
    print(f"A sha256 {a['sha256']}  {os.path.basename(art_a)}")
    print(f"B sha256 {b['sha256']}  {os.path.basename(art_b)}")
    lines = compare(a, b)

    ignored = gitignored_members(a)
    if ignored:
        print()
        print("WARNING: the artefact contains files that git ignores. They exist only on this")
        print("machine, so a CI build from the repository will not contain them:")
        for name in ignored:
            print(f"    {name}")

    if not args.keep:
        shutil.rmtree(WORK, ignore_errors=True)
    print()
    if not lines:
        print("RESULT: IDENTICAL")
        return 0
    print("RESULT: DIFFERENT")
    for line in lines:
        print("  - " + line if not line.startswith("    ") else line)
    return 1


if __name__ == "__main__":
    sys.exit(main())
