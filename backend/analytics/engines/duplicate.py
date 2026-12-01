"""Engine 1: duplicate and potential split-work detection.

Multi-signal pair scoring (text fuzzy + semantic, geo, cost, time, quantity) over blocked candidates, plus
split-work cluster detection (same vendor/category/place/window, each just under a sanction threshold).
Candidates are for human comparison only; nothing is labelled fraudulent.
"""
from __future__ import annotations
import re
import numpy as np, pandas as pd
from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from ..common import result, clip01, haversine_km

ABBR = [(r"\bconst\.?\b", "construction"), (r"\bc\.c\.?\b", "cc"), (r"\brd\b", "road"), (r"\bprovision of\b", "providing"),
        (r"\bwork near\b", "works at"), (r"\bworks? (at|in|near)\b", " at "), (r"\bproviding\b", "construction of")]

def norm(s: str) -> str:
    s = str(s).lower()
    for a, b in ABBR: s = re.sub(a, b, s)
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s)).strip()

def _semantic(texts: list[str], use_embeddings: bool):
    """Returns function (i,j)->cosine. Sentence-Transformers if requested & installed, else TF-IDF."""
    if use_embeddings:
        try:  # optional path; not exercised in the default tests
            from sentence_transformers import SentenceTransformer
            E = SentenceTransformer("all-MiniLM-L6-v2").encode(texts, normalize_embeddings=True)
            return lambda i, j: float(E[i] @ E[j]), "sentence-transformers"
        except Exception:
            pass
    X = TfidfVectorizer(ngram_range=(1, 2)).fit_transform(texts)
    return lambda i, j: float(X[i].multiply(X[j]).sum()), "tfidf"

def run(f: pd.DataFrame, cfg: dict) -> list[dict]:
    c = cfg["duplicate"]; W = c["weights"]
    ids = list(f.index); pos = {w: i for i, w in enumerate(ids)}
    texts = [norm(f.at[w, "name"]) + " " + norm(f.at[w, "description"]) for w in ids]
    sem, sem_name = _semantic(texts, c["use_embeddings"])
    best = {w: {"sev": 0.0, "reasons": [], "evidence": {"pairs": [], "splits": []}} for w in ids}
    def bump(w, sev, reason, ev_key, ev):
        b = best[w]; b["sev"] = max(b["sev"], sev); b["reasons"].append(reason); b["evidence"][ev_key].append(ev)
    # ---- pairwise (blocked by category + district) ----
    for (cat, dist), g in f.groupby(["category", "district"]):
        gi = list(g.index)
        for a in range(len(gi)):
            for b in range(a + 1, len(gi)):
                x, y = gi[a], gi[b]; rx, ry = f.loc[x], f.loc[y]
                lat_ok = not (pd.isna(rx.latitude) or pd.isna(ry.latitude))
                dkm = float(haversine_km(rx.latitude, rx.longitude, ry.latitude, ry.longitude)) if lat_ok else None
                same_block = rx.block == ry.block
                if lat_ok and dkm > c["radius_km"]: continue
                if not lat_ok and not same_block: continue
                geo = max(0.0, 1 - dkm / c["radius_km"]) if lat_ok else 0.4
                fz = max(fuzz.token_set_ratio(norm(rx["name"]), norm(ry["name"])), fuzz.token_sort_ratio(norm(rx["name"]), norm(ry["name"]))) / 100
                sm = sem(pos[x], pos[y]); text = 0.5 * fz + 0.5 * sm
                if text < c["min_text"]: continue
                sa, sb = rx.sanctioned_amount, ry.sanctioned_amount
                cost = 1 - abs(sa - sb) / max(sa, sb) if sa and sb else None
                if cost is None or cost < c["min_cost_sim"]: continue
                days = abs((rx.sanction_date - ry.sanction_date).days) if not (pd.isna(rx.sanction_date) or pd.isna(ry.sanction_date)) else None
                tim = max(0.0, 1 - days / c["window_days"]) if days is not None else None
                qty = 1 - abs(rx.quantity - ry.quantity) / max(rx.quantity, ry.quantity) if not (pd.isna(rx.quantity) or pd.isna(ry.quantity)) else None
                parts = {"text": text, "geo": geo, "cost": cost, "time": tim, "qty": qty}
                avail = {k: v for k, v in parts.items() if v is not None}
                score = sum(W[k] * v for k, v in avail.items()) / sum(W[k] for k in avail)
                if score < c["pair_score"]: continue
                sev = 0.5 + 0.5 * clip01((score - c["pair_score"]) / 0.20)
                note = ""
                if isinstance(rx["phase"], str) and isinstance(ry["phase"], str) and rx["phase"] != ry["phase"]:
                    sev *= c["phase_damping"]; note = f" Both works document different phases ({rx['phase']} / {ry['phase']}) - verify the phase plan."
                ev = {"pair": [x, y], "score": round(score, 3), "indicators": {k: (None if v is None else round(v, 3)) for k, v in parts.items()},
                      "fuzzy": round(fz, 3), "semantic": round(sm, 3), "semantic_method": sem_name,
                      "distance_km": None if dkm is None else round(dkm, 3), "sanction_gap_days": days}
                for me, other in ((x, y), (y, x)):
                    bump(me, sev, f"Similar to {other} (score {score:.2f}: text {text:.2f}, geo {geo:.2f}, cost {cost:.2f})."
                         + note, "pairs", ev)
    # ---- split-work clusters ----
    lo, hi = c["split_band"] * c["threshold_amount"], c["threshold_amount"]
    cand = f[(f.sanctioned_amount >= lo) & (f.sanctioned_amount < hi) & f.vendor_id.notna()]
    for (vend, cat), g in cand.groupby(["vendor_id", "category"]):
        if len(g) < 2: continue
        idx = list(g.index); parent = {i: i for i in idx}
        def find(i):
            while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
            return i
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                ra, rb = g.loc[idx[a]], g.loc[idx[b]]
                near = (haversine_km(ra.latitude, ra.longitude, rb.latitude, rb.longitude) <= c["radius_km"]) if not (pd.isna(ra.latitude) or pd.isna(rb.latitude)) else ra.block == rb.block
                close = abs((ra.sanction_date - rb.sanction_date).days) <= c["split_window_days"] if not (pd.isna(ra.sanction_date) or pd.isna(rb.sanction_date)) else False
                if near and close: parent[find(idx[a])] = find(idx[b])
        groups = {}
        for i in idx: groups.setdefault(find(i), []).append(i)
        for members in groups.values():
            tot = float(f.loc[members, "sanctioned_amount"].sum())
            if len(members) < 2 or tot <= hi: continue
            sev = clip01(0.5 + 0.15 * (len(members) - 2))
            phases = [f.at[m, "phase"] for m in members]
            if all(isinstance(p, str) for p in phases): sev *= c["phase_damping"]
            ev = {"members": members, "vendor": vend, "category": cat, "combined_amount": tot, "threshold": hi}
            for m in members:
                bump(m, sev, f"Part of a cluster of {len(members)} works by vendor {vend} in the same area and window, each just under "
                     f"the {hi:,.0f} threshold (combined {tot:,.0f}). Verify scope and procurement basis.", "splits", ev)
    out = []
    for w in ids:
        b = best[w]; has_geo = not pd.isna(f.at[w, "latitude"])
        out.append(result(w, "duplicate", True, b["sev"], 0.8 if has_geo else 0.5, b["reasons"][:4], b["evidence"], None))
    return out
