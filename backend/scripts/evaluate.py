"""Run the detection pipeline on SIMULATED seeds and print the metrics.  python backend/scripts/evaluate.py"""
import sys, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT), str(ROOT / "backend")]
from simulation.generate import generate, GenConfig
from analytics.pipeline import run_pipeline
from analytics.evaluation import evaluate

out = {}
for name, cfg in {"seed42_dev": GenConfig(seed=42), "seed7_heldout": GenConfig(seed=7, scale=1.3, n_base=1600)}.items():
    fr = generate(cfg)
    r = run_pipeline(fr["works"], fr["payments"], fr["progress_updates"], fr["evidence"], fr["districts"], devices=fr["devices"], readings=fr["readings"])
    out[name] = evaluate(r["assessments"], r["engine_results"], fr["ground_truth"], r["config"])
print(json.dumps(out, indent=1))
