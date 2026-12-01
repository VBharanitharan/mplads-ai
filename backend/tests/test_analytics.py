import pandas as pd
from analytics.aggregation import aggregate
from analytics.common import get_config
from analytics.evaluation import evaluate

def _sev(pipe, sim, scenario, engine):
    gt = sim["ground_truth"]; ids = set(gt[gt.scenario_type == scenario].work_id)
    er = pipe["engine_results"]; return er[(er.engine == engine) & er.work_id.isin(ids)]

def test_validation_catches_injected_data_errors(pipe, sim):
    iss = pipe["issues"]; gt = sim["ground_truth"]
    for note, rule in [("progress_gt_100", "PROGRESS_RANGE"), ("bad_latitude", "COORD_OUTSIDE_INDIA"), ("payment_mismatch", "PAYMENT_EXPENDITURE_MISMATCH"), ("completion_before_start", "DATE_ORDER")]:
        ids = set(gt[gt.note == note].work_id); hit = set(iss[iss.rule_code.isin([rule, "COORD_RANGE"])].work_id)
        assert ids <= hit, note

def test_data_errors_do_not_become_risk(pipe, sim):
    gt = sim["ground_truth"]; ids = set(gt[gt.scenario_type == "data_error"].work_id)
    a = pipe["assessments"]; sub = a[a.work_id.isin(ids)]
    assert (sub.alert.mean()) < 0.15          # data problems must not drive alerts

def test_each_engine_finds_its_scenario(pipe, sim):
    for sc, eng in [("cost_outlier", "cost"), ("payment_gap", "payment"), ("stalled_delay", "delay"), ("duplicate", "duplicate"), ("split_work", "duplicate"), ("repeated_photo", "evidence"), ("photo_location_mismatch", "evidence")]:
        r = _sev(pipe, sim, sc, eng)
        assert (r.severity >= 0.3).mean() > 0.85, (sc, (r.severity >= 0.3).mean())

def test_documented_explanations_reduce_signal(pipe, sim):
    gt = sim["ground_truth"]
    assert _sev(pipe, sim, "advance_legit", "payment").severity.max() < 0.3
    assert _sev(pipe, sim, "phased_legit", "duplicate").severity.max() < 0.3
    assert _sev(pipe, sim, "documented_delay_legit", "delay").severity.max() <= 0.4 + 1e-9

def test_cost_reports_comparison_group(pipe):
    er = pipe["engine_results"]; r = er[(er.engine == "cost") & er.applicable].iloc[0]
    assert r.comparison_group["n"] >= 8 and r.comparison_group["by"][0] == "category"

def test_missing_signal_not_inflated():
    cfg = get_config()
    base = [dict(work_id="A", engine=e, applicable=True, severity=0.0, confidence=1, reasons=[], evidence={}, comparison_group=None) for e in cfg["weights"]]
    full = pd.DataFrame(base); full.loc[full.engine == "cost", "severity"] = 1.0
    miss = full.copy(); miss.loc[miss.engine == "payment", "applicable"] = False
    a, b = aggregate(full, cfg).iloc[0], aggregate(miss, cfg).iloc[0]
    assert a.score == b.score == float(cfg["weights"]["cost"]) and b.coverage < a.coverage and "payment" in b.not_evaluable

def test_correlated_signals_discounted_and_floor():
    cfg = get_config()
    rows = [dict(work_id="A", engine=e, applicable=True, severity=s, confidence=1, reasons=["r"], evidence={}, comparison_group=None)
            for e, s in [("cost", 1.0), ("duplicate", 1.0), ("payment", 1.0), ("delay", 0.1), ("evidence", 0.0)]]
    r = aggregate(pd.DataFrame(rows), cfg).iloc[0]
    W = cfg["weights"]; assert abs(r.score - (W["cost"] + W["duplicate"] * 0.75 + W["payment"])) < 0.06 and r.contributions["delay"]["adjusted"] == 0   # delay below floor
    assert r.band == "medium"   # 22 + 16.5 + 18 = 56.5

def test_score_bounded_and_reproducible(pipe, sim):
    from analytics.pipeline import run_pipeline
    a = pipe["assessments"]; assert a.score.between(0, 100).all()
    again = run_pipeline(sim["works"], sim["payments"], sim["progress_updates"], sim["evidence"], sim["districts"], devices=sim["devices"], readings=sim["readings"])
    assert again["assessments"].score.tolist() == a.score.tolist() and again["checksum"] == pipe["checksum"]

def test_evaluation_runs(pipe, sim):
    ev = evaluate(pipe["assessments"], pipe["engine_results"], sim["ground_truth"], pipe["config"])
    assert ev["overall_alert_rule"]["recall"] > 0.9 and "SYNTHETIC" in ev["label"]
