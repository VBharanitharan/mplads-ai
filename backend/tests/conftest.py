import os, sys, pathlib, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
import pytest

@pytest.fixture(scope="session")
def sim():
    from simulation.generate import generate, GenConfig
    return generate(GenConfig(seed=42))

@pytest.fixture(scope="session")
def pipe(sim):
    from analytics.pipeline import run_pipeline
    return run_pipeline(sim["works"], sim["payments"], sim["progress_updates"], sim["evidence"], sim["districts"], devices=sim["devices"], readings=sim["readings"])
