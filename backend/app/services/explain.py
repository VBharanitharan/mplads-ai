"""Plain-language explanations for each detection engine (what it means, innocent explanations, what to check)."""
EXPLAIN = {
    "cost": ("Cost looks high compared with similar works",
             "The cost per unit is much higher than other works of the same kind, in the same terrain and area.",
             "Special specifications, difficult or remote terrain, recent price rises, or a different scope than the comparison works.",
             "Compare the unit rate with the schedule of rates; ask for the technical estimate and any special-specification note."),
    "duplicate": ("Work may overlap with another work",
                  "This work is very similar to another work (or part of a group of works) in name, place, cost and timing.",
                  "A documented later phase, a genuinely separate stretch or building, or a repeat requirement approved on its own merits.",
                  "Compare scope, location and asset details of the matched works; check the phase plan and any joint inspection record."),
    "payment": ("Money paid looks ahead of work done",
                "The amount paid is more than the reported physical progress, after allowing for documented advances.",
                "Milestone or advance terms, material procurement, or progress that has not yet been updated.",
                "Reconcile payment vouchers with the measurement book and payment terms; confirm current progress on site."),
    "delay": ("Work is late or has gone quiet",
              "The work is well past its expected completion date, or no progress update has been recorded for a long time.",
              "Weather, court orders, land or utility clearances, or late reporting rather than late work.",
              "Ask for the latest progress report and any documented reason for delay; consider a site visit."),
    "iot": ("Asset does not appear to be in use",
            "A monitoring device on this completed work reports little or no activity (lighting hours, water flow or power use) in the last 30 days, or is registered away from the site.",
            "Scheduled maintenance, a power or network outage, seasonal low use, or a faulty sensor.",
            "Ask for the maintenance log and device status; confirm on site that the asset is installed and being used."),
    "evidence": ("Photographs or evidence look inconsistent",
                 "Photos attached to this work match photos on other works, or are geotagged far from the site, or are dated before work began.",
                 "A shared site, an upload mix-up, a template image or a wrong geotag from the device.",
                 "Request the original photo files with metadata and the uploader's account; consider a field visit."),
}

def level(sev: float) -> tuple[str, str]:
    if sev >= 0.7: return "strong", "Needs attention"
    if sev >= 0.4: return "moderate", "Worth a closer look"
    return "mild", "Minor indicator"

def explain(snapshot: dict) -> list[dict]:
    out = []
    contrib = snapshot.get("contributions", {})
    for r in snapshot.get("reasons", []):
        e = r["engine"]
        if e not in EXPLAIN: continue
        title, meaning, innocent, check = EXPLAIN[e]; lv, label = level(contrib.get(e, {}).get("severity", r.get("severity", 0)))
        out.append({"engine": e, "title": title, "meaning": meaning, "found": r["reasons"], "innocent": innocent, "check": check, "level": lv, "level_label": label})
    return sorted(out, key=lambda x: {"strong": 0, "moderate": 1, "mild": 2}[x["level"]])
