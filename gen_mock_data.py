#!/usr/bin/env python3
"""
Generate small, deterministic mock datasets (CSV) and a matching master TTL
for the Fuseki anomaly-detection project.

Everything is driven by explicit tables below (no random noise), so the
expected answer to every competency question in validation.py is known:

  CQ1  P06 / P09 / P10 / P11 are flagged by 2+ runs with different seed/threshold
  CQ2  T01: run_1 flags, run_3 flags nothing.  T04: run_1 and run_2 flag nothing
  CQ3  T01 (1.25 ft, EPSG:6551) vs T02 (2.5 ft, EPSG:6549)
  CQ4  S01 (T01), S02 and S03 (T02) share tiles with anomalies
  CQ5  T03 is flagged by 3 runs and has no verified site
  CQ6  Confirmed anomalies: S01/S02/S03 tiles (Yes) and P11 in T03 (No)
  CQ7  Rejected anomalies: Road, NaturalFeature, Quarry
  CQ8  T04 holds site S04, which no run flagged
  CQ9  Confirmed and Rejected anomalies span a spread of reconstruction errors
  CQ10 A different top county per run (Licking for run_1/run_2, Ross for run_3)

Datasets written:
  1. lidar_tiles.csv             parent tiles
  2. patches.csv                 4 patches per tile (schema requires exactly 4)
  3. model_runs.csv              one row per model run
  4. anomalies.csv               one row per (run, patch) with error > threshold
  5. anomaly_assessments.csv     human assessments, linked to the assessed patch
  6. verified_hopewell_sites.csv ground-truth sites linked to parent tiles
  + master_data.ttl              everything above as RDF, matching schema.ttl
"""
import argparse
import csv
import re
from pathlib import Path

# ── Namespaces: taken from schema.ttl ───────────────────────────────────────
SCHEMA_NS = "http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/"
DATA_NS = SCHEMA_NS + "data/"
XSD_NS = "http://www.w3.org/2001/XMLSchema#"

# ── Tiles: (id, county, lon, lat, resolution_ft, crs) ───────────────────────
TILES = [
    ("T01", "Ross",     -83.03, 39.36, 1.25, "EPSG:6551"),
    ("T02", "Ross",     -83.00, 39.36, 2.50, "EPSG:6549"),
    ("T03", "Licking",  -82.45, 40.03, 1.25, "EPSG:6551"),  # no verified site (CQ5)
    ("T04", "Pickaway", -82.95, 39.65, 2.50, "EPSG:6549"),  # site nobody flagged (CQ8)
]
PATCH_ROWS, PATCH_COLS = 2, 2  # schema: every Tile has exactly 4 patches

# ── Model runs: (id, seed, threshold, processed tiles, trained tiles) ───────
RUNS = [
    ("run_1", 101, 0.06, ["T01", "T03", "T04"], ["T01", "T03"]),
    ("run_2", 202, 0.08, ["T02", "T03", "T04"], ["T02", "T03"]),
    ("run_3", 303, 0.10, ["T01", "T02", "T03"], ["T01", "T02", "T03"]),
]

# ── Verified sites: (id, name, patch, feature type) ─────────────────────────
SITES = [
    ("S01", "Mock Site A", "P02", "Mound"),      # T01
    ("S02", "Mock Site B", "P06", "Enclosure"),  # T02
    ("S03", "Mock Site C", "P07", "Earthwork"),  # T02
    ("S04", "Mock Site D", "P14", "Mound"),      # T04, missed by every run
]

# ── Reconstruction errors: err[run][patch]; unlisted patches use DEFAULT_ERR ─
# An anomaly exists wherever err > that run's threshold (and the run processed
# the patch's tile).
DEFAULT_ERR = 0.03
ERR = {
    "run_1": {  # threshold 0.06; T01, T03, T04
        "P02": 0.13, "P03": 0.07,
        "P09": 0.15, "P10": 0.09, "P11": 0.11,
        "P14": 0.045,                      # site S04 missed
    },
    "run_2": {  # threshold 0.08; T02, T03, T04
        "P06": 0.14, "P07": 0.12,
        "P09": 0.16, "P10": 0.10, "P11": 0.12, "P12": 0.09,
        "P14": 0.05,                       # site S04 missed
    },
    "run_3": {  # threshold 0.10; T01, T02, T03
        "P02": 0.09,                       # site S01 just under threshold
        "P06": 0.13, "P07": 0.11,
        "P09": 0.17, "P10": 0.09, "P11": 0.08,
    },
}

# ── Human assessments per flagged patch: patch -> (determination, feature) ──
# P12 is flagged but deliberately left unassessed (UnassessedFlaggedPatch).
ASSESSMENTS = {
    "P02": ("Confirmed", "Mound"),
    "P03": ("Rejected",  "Road"),
    "P06": ("Confirmed", "Enclosure"),
    "P07": ("Confirmed", "Earthwork"),
    "P09": ("Rejected",  "NaturalFeature"),
    "P10": ("Rejected",  "Quarry"),
    "P11": ("Confirmed", "Mound"),         # novel candidate: T03 has no site
}
EARTHWORK_FEATURE_TYPES = {"Mound", "Enclosure", "Earthwork"}  # FeatureType
# everything else is a NonEarthworkFeatureType (Road, Quarry, NaturalFeature)


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def build_csvs(outdir: Path):
    # ---- 1. Tiles & patches
    tile_rows, patch_rows, patches = [], [], []
    n = 0
    for tile_id, county, _lon, _lat, res, crs in TILES:
        tile_rows.append([tile_id, county, res, crs])
        for r in range(PATCH_ROWS):
            for c in range(PATCH_COLS):
                n += 1
                pid = f"P{n:02d}"
                patch_rows.append([pid, tile_id, r, c])
                patches.append({"id": pid, "tile_id": tile_id})
    tile_of = {p["id"]: p["tile_id"] for p in patches}

    write_csv(outdir / "lidar_tiles.csv",
              ["tile_serial", "county", "resolution_ft", "crs"], tile_rows)
    write_csv(outdir / "patches.csv",
              ["patch_id", "parent_tile_serial", "row", "col"], patch_rows)

    # ---- 2. Model runs ("a;b" lists)
    write_csv(outdir / "model_runs.csv",
              ["run_id", "seed", "threshold", "processed_tiles", "trained_tiles"],
              [[rid, seed, thr, ";".join(proc), ";".join(trn)]
               for rid, seed, thr, proc, trn in RUNS])

    # ---- 3. Anomalies: explicit errors, flagged when err > threshold
    anomaly_rows = []
    flagged = {}  # patch -> [run ids]
    for rid, _seed, thr, processed, _trained in RUNS:
        for p in patches:
            if p["tile_id"] not in processed:
                continue
            err = ERR[rid].get(p["id"], DEFAULT_ERR)
            if err > thr:
                anomaly_rows.append([f"anom_{rid}_{p['id']}", rid, p["id"],
                                     p["tile_id"], err])
                flagged.setdefault(p["id"], []).append(rid)
    write_csv(outdir / "anomalies.csv",
              ["anomaly_id", "run_id", "patch_id", "parent_tile_serial",
               "reconstruction_error"], anomaly_rows)

    # ---- 4. Assessments (one per assessed, flagged patch)
    assess_rows = []
    i = 0
    for pid in sorted(ASSESSMENTS):
        assert pid in flagged, f"{pid} is assessed but never flagged"
        i += 1
        det, ftype = ASSESSMENTS[pid]
        assess_rows.append([f"A{i:02d}", pid, det, ftype])
    write_csv(outdir / "anomaly_assessments.csv",
              ["assessment_id", "patch_id", "determination", "feature_type"],
              assess_rows)

    # ---- 5. Verified sites
    site_rows = [[sid, name, tile_of[pid]] for sid, name, pid, _ in SITES]
    write_csv(outdir / "verified_hopewell_sites.csv",
              ["site_id", "site_name", "parent_tile_serial"], site_rows)


def slug(s):
    return re.sub(r"[^A-Za-z0-9_]", "_", s)


def lit_str(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def lit_int(v):
    return f'"{int(v)}"^^xsd:integer'


def lit_dbl(v):
    return f'"{float(v)!r}"^^xsd:double'


def build_ttl(outdir: Path):
    out = [
        f"@prefix : <{SCHEMA_NS}> .",
        f"@prefix d: <{DATA_NS}> .",
        f"@prefix xsd: <{XSD_NS}> .",
        "",
    ]

    def node(subject, types, props):
        out.append(f"d:{subject} a {', '.join(types)} ;")
        out.append(" ;\n".join(f"    :{p} {o}" for p, o in props) + " .")
        out.append("")

    tile_coords = {t[0]: (t[2], t[3]) for t in TILES}

    with open(outdir / "lidar_tiles.csv") as f:
        for r in csv.DictReader(f):
            node(r["tile_serial"], [":Tile"], [
                ("hasCounty", lit_str(r["county"])),
                ("hasResolutionInFeet", lit_dbl(r["resolution_ft"])),
                ("hasCRS", lit_str(r["crs"])),
                ("hasSerialization", lit_str(f"TILE_{r['tile_serial']}")),
            ])

    with open(outdir / "patches.csv") as f:
        for r in csv.DictReader(f):
            node(f"patch_{r['patch_id']}", [":Patch"], [
                ("partOf", f"d:{r['parent_tile_serial']}"),
                ("hasRow", lit_int(r["row"])),
                ("hasColumn", lit_int(r["col"])),
                ("hasSerialization", lit_str(f"PATCH_{r['patch_id']}")),
            ])

    with open(outdir / "model_runs.csv") as f:
        for r in csv.DictReader(f):
            props = [("hasSeed", lit_int(r["seed"])),
                     ("hasThreshold", lit_dbl(r["threshold"]))]
            props += [("processed", f"d:{t}") for t in r["processed_tiles"].split(";") if t]
            props += [("trainedOn", f"d:{t}") for t in r["trained_tiles"].split(";") if t]
            node(r["run_id"], [":ModelRun"], props)

    with open(outdir / "anomalies.csv") as f:
        for r in csv.DictReader(f):
            node(r["anomaly_id"], [":Anomaly"], [
                ("generatedBy", f"d:{r['run_id']}"),
                ("hasFeatureOfInterest", f"d:patch_{r['patch_id']}"),
                ("hasReconError", lit_dbl(r["reconstruction_error"])),
            ])

    dets, ftypes = set(), set()
    with open(outdir / "anomaly_assessments.csv") as f:
        for r in csv.DictReader(f):
            res_id = f"res_{r['assessment_id']}"
            node(r["assessment_id"], [":AnomalyAssessment"], [
                ("hasAssessedFeature", f"d:patch_{r['patch_id']}"),
                ("hasResult", f"d:{res_id}"),
            ])
            d_slug, f_slug = slug(r["determination"]), slug(r["feature_type"])
            dets.add(d_slug)
            ftypes.add(f_slug)
            node(res_id, [":Result"], [
                ("hasDetermination", f"d:{d_slug}"),
                ("hasFeatureType", f"d:{f_slug}"),
            ])

    for d in sorted(dets):
        cls = ":EarthworkDetermination" if d == "Confirmed" else ":Determination"
        out.append(f"d:{d} a {cls} .")
    for ft in sorted(ftypes):
        cls = ":FeatureType" if ft in EARTHWORK_FEATURE_TYPES else ":NonEarthworkFeatureType"
        out.append(f"d:{ft} a {cls} .")
    out.append("")

    with open(outdir / "verified_hopewell_sites.csv") as f:
        for i, r in enumerate(csv.DictReader(f)):
            lon, lat = tile_coords[r["parent_tile_serial"]]
            node(r["site_id"], [":VerifiedHopewellSite"], [
                ("hasSiteName", lit_str(r["site_name"])),
                ("hasLat", lit_dbl(lat + 0.001 * (i + 1))),
                ("hasLong", lit_dbl(lon + 0.001 * (i + 1))),
                ("spatialRelation", f"d:{r['parent_tile_serial']}"),
                ("hasSerialization", lit_str(f"SITE_{r['site_id']}")),
            ])

    (outdir / "master_data.ttl").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=".")
    args = ap.parse_args()
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    build_csvs(outdir)
    build_ttl(outdir)
    print("Compiled datasets to:", outdir.resolve())
