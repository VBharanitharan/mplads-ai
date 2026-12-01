from simulation.generate import generate, GenConfig

def test_deterministic():
    a = generate(GenConfig(seed=5, n_base=500, scale=0.4)); b = generate(GenConfig(seed=5, n_base=500, scale=0.4))
    assert a["works"].equals(b["works"]) and a["ground_truth"].equals(b["ground_truth"])

def test_labels_and_ids(sim):
    w, gt = sim["works"], sim["ground_truth"]
    assert w.work_id.is_unique and set(w.work_id) == set(gt.work_id)
    c = gt.scenario_type.value_counts()
    for s in ["photo_location_mismatch", "cost_outlier", "payment_gap", "stalled_delay", "duplicate", "split_work", "repeated_photo", "phased_legit", "data_error", "normal"]:
        assert c.get(s, 0) > 0, s
    assert 0.10 < gt.is_anomaly.mean() < 0.25
    assert not gt[gt.is_legit_unusual].is_anomaly.any()
