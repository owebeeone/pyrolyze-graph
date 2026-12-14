"""Build and test installed artifacts using published dependencies."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument("--collect", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
env.pop("PYTHONPATH", None)


def run(*args):
    subprocess.run(["uv", *args], cwd=root, env=env, check=True)


with tempfile.TemporaryDirectory() as tmp:
    run("build", "--out-dir", tmp)
    wheel, = Path(tmp).glob("*.whl")
    source, = Path(tmp).glob("*.tar.gz")
    isolated = ("run", "--isolated", "--no-project", "--python", "3.12", "--with")
    run(*isolated, str(source), "python", "-I", "-c", "import pyrolyze_graph")
    run(*isolated, f"{wheel}[qt6,tk,test]", "python", "-m", "pytest",
        "-q", "-rs", "-o", "pythonpath=", "tests")
    if args.collect:
        dist = root / "dist"
        dist.mkdir(exist_ok=False)
        for artifact in (source, wheel):
            shutil.copy2(artifact, dist)
