#!/usr/bin/env python3
"""
Hopewell CQ Validation Engine
Validates loaded triple graphs against project competency questions.
"""
import re
from pathlib import Path
from SPARQLWrapper import SPARQLWrapper, JSON, POST

# ═════════════ 1. CONFIG ═════════════════════════════════════════════════════
FUSEKI_ENDPOINT = "http://localhost:3030/hopewell/query"
OUTPUT_PATH     = Path(r"C:\Class\7810\mockdata2\validation.md")

# Matches the ontology base namespace in schema.ttl (trailing slash required)
ONT = "http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/"

SITE_TILE = "ont:spatialRelation"     # Links site back to parent Tile 
MIN_RUNS  = 2                         
MAX_ROWS_IN_REPORT = 30               

# ═════════════ 2. QUERY BUILDING BLOCKS ══════════════════════════════════════
HEADER = f"""PREFIX ont: <{ONT}>
PREFIX d: <{ONT}data/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""

# An assessment is attached to a Patch; every anomaly on that patch is covered by it.
ASSESSED = """
  ?assess ont:hasAssessedFeature ?patch .
  ?anomaly ont:hasFeatureOfInterest ?patch .
"""

# Fixed to look up the node identity path rather than breaking on literal text matching
DETERMINATION = """
  ?assess ont:hasResult ?res .
  ?res ont:hasDetermination ?det .
  BIND(LCASE(REPLACE(STR(?det), "^.*[#/]", "")) AS ?detText)
"""

FEATURE_TYPE = """
  ?assess ont:hasResult ?res .
  ?res ont:hasFeatureType ?ft .
  BIND(REPLACE(STR(?ft), "^.*[#/]", "") AS ?featureType)
"""

def render(body: str) -> str:
    """Fill in the shared snippets and config values."""
    return (HEADER + body.strip("\n")
            .replace("__ASSESSED__", ASSESSED)
            .replace("__DETERMINATION__", DETERMINATION)
            .replace("__FEATURE_TYPE__", FEATURE_TYPE)
            .replace("__SITE_TILE__", SITE_TILE)
            .replace("__N__", str(MIN_RUNS)))

# ═════════════ 3. COMPETENCY QUESTIONS ═══════════════════════════════════════
queries = {
    "CQ1: Run Parameter Verification for Flagged Patches": {
        "cq": "Which run flagged anomaly A, what were that run's seed and threshold, and how do they differ from any other run that flagged the same patch?",
        "datasets": "Run and Anomaly Results",
        "sparql": """
SELECT ?anomaly ?run ?seed ?threshold ?otherRun ?otherSeed ?otherThreshold
WHERE {
  ?anomaly ont:generatedBy ?run ;
           ont:hasFeatureOfInterest ?patch .
  ?run ont:hasSeed ?seed ;
       ont:hasThreshold ?threshold .
  OPTIONAL {
    ?otherAnomaly ont:hasFeatureOfInterest ?patch ;
                  ont:generatedBy ?otherRun .
    ?otherRun ont:hasSeed ?otherSeed ;
              ont:hasThreshold ?otherThreshold .
    FILTER(?run != ?otherRun)
  }
}
ORDER BY ?anomaly ?otherRun
"""},
    "CQ2: Detection Parameter Variance Across Processed Tiles": {
        "cq": "For tile T, how do the seeds and thresholds of the runs that flagged an anomaly in it differ from those of the runs that processed it and flagged nothing?",
        "datasets": "Run and Anomaly Results, LiDAR Tiles",
        "sparql": """
SELECT ?tile ?run ?seed ?threshold ?status
WHERE {
  ?run ont:processed ?tile ;
       ont:hasSeed ?seed ;
       ont:hasThreshold ?threshold .
  BIND(IF(EXISTS {
    ?patch ont:partOf ?tile .
    ?anomaly ont:hasFeatureOfInterest ?patch ;
             ont:generatedBy ?run .
  }, "Flagged Anomaly", "Flagged Nothing") AS ?status)
}
ORDER BY ?tile ?status ?run
"""},
    "CQ3: Spatial Metadata Variance Between Anomaly Locations": {
        "cq": "Which county, resolution, and CRS apply to the tile containing anomaly A, and how do they compare to those of the tile containing anomaly B?",
        "datasets": "Run and Anomaly Results, LiDAR Tiles",
        "sparql": """
SELECT DISTINCT ?anomaly ?tile ?county ?resolution ?crs
WHERE {
  ?anomaly ont:hasFeatureOfInterest ?patch .
  ?patch ont:partOf ?tile .
  ?tile ont:hasCounty ?county ;
        ont:hasResolutionInFeet ?resolution ;
        ont:hasCRS ?crs .
}
ORDER BY ?anomaly
"""},
    "CQ4: Verified Sites and Overlapping Run Anomalies": {
        "cq": "Which entries in Verified Hopewell Sites fall in the same tile as an anomaly, and which run flagged that anomaly?",
        "datasets": "Verified Hopewell Sites, LiDAR Tiles, Run and Anomaly Results",
        "sparql": """
SELECT ?site ?tile ?anomaly ?run
WHERE {
  ?siteUri a ont:VerifiedHopewellSite ;
           ont:hasSiteName ?site ;
           __SITE_TILE__ ?tile .
  ?anomaly ont:generatedBy ?run ;
           ont:hasFeatureOfInterest ?patch .
  ?patch ont:partOf ?tile .
}
ORDER BY ?site ?anomaly
"""},
    "CQ5: Highly Flagged Tiles Lacking Archaeological Verification": {
        "cq": "Which tiles were flagged in at least N runs but contain no entry in Verified Hopewell Sites?",
        "datasets": "Run and Anomaly Results, LiDAR Tiles, Verified Hopewell Sites",
        "sparql": """
SELECT ?tile (COUNT(DISTINCT ?run) AS ?runCount)
WHERE {
  ?anomaly ont:generatedBy ?run ;
           ont:hasFeatureOfInterest ?patch .
  ?patch ont:partOf ?tile .
  FILTER NOT EXISTS {
    ?site a ont:VerifiedHopewellSite ;
          __SITE_TILE__ ?tile .
  }
}
GROUP BY ?tile
HAVING (COUNT(DISTINCT ?run) >= __N__)
ORDER BY DESC(?runCount)
"""},
    "CQ6: Candidate Assessments Cross-Referenced with Verified Sites": {
        "cq": "Which anomalies were judged a possible candidate, and does their tile contain an entry in Verified Hopewell Sites?",
        "datasets": "Anomaly Assessments, Run and Anomaly Results, LiDAR Tiles, Verified Hopewell Sites",
        "sparql": """
SELECT DISTINCT ?anomaly ?tile ?hasVerifiedSite
WHERE {
  __ASSESSED__
  __DETERMINATION__
  FILTER(CONTAINS(?detText, "confirmed"))
  ?patch ont:partOf ?tile .
  BIND(IF(EXISTS {
    ?site a ont:VerifiedHopewellSite ;
          __SITE_TILE__ ?tile .
  }, "Yes", "No") AS ?hasVerifiedSite)
}
ORDER BY ?hasVerifiedSite ?tile ?anomaly
"""},
    "CQ7: Non-Candidate Detections with Secondary Classifications": {
        "cq": "Which anomalies were judged not a candidate because they are another kind of feature, what kind of feature, and what are the county and resolution of their tiles?",
        "datasets": "Anomaly Assessments, Run and Anomaly Results, LiDAR Tiles",
        "sparql": """
SELECT DISTINCT ?anomaly ?featureType ?tile ?county ?resolution
WHERE {
  __ASSESSED__
  __DETERMINATION__
  FILTER(CONTAINS(?detText, "rejected"))
  __FEATURE_TYPE__
  ?patch ont:partOf ?tile .
  ?tile ont:hasCounty ?county ;
        ont:hasResolutionInFeet ?resolution .
}
ORDER BY ?featureType ?anomaly
"""},
    "CQ8: Unflagged Verified Site Tiles": {
        "cq": "Which entries in Verified Hopewell Sites sit in a tile that no run flagged, and what are that tile's county and resolution?",
        "datasets": "Verified Hopewell Sites, LiDAR Tiles, Run and Anomaly Results",
        "sparql": """
SELECT ?site ?tile ?county ?resolution
WHERE {
  ?siteUri a ont:VerifiedHopewellSite ;
           ont:hasSiteName ?site ;
           __SITE_TILE__ ?tile .
  ?tile ont:hasCounty ?county ;
        ont:hasResolutionInFeet ?resolution .
  FILTER NOT EXISTS {
    ?anomaly ont:hasFeatureOfInterest ?patch .
    ?patch ont:partOf ?tile .
  }
}
ORDER BY ?site
"""},
    "CQ9: Reconstruction Error Variance vs Human Determination": {
        "cq": "How do anomalies judged a possible candidate differ in reconstruction error from those judged not a candidate, and which threshold flagged each?",
        "datasets": "Anomaly Assessments, Run and Anomaly Results",
        "sparql": """
SELECT DISTINCT ?determination ?anomaly ?reconError ?run ?threshold
WHERE {
  __ASSESSED__
  __DETERMINATION__
  BIND(IF(CONTAINS(?detText, "confirmed"), "possible candidate", "not a candidate") AS ?determination)
  ?anomaly ont:hasReconError ?reconError ;
           ont:generatedBy ?run .
  ?run ont:hasThreshold ?threshold .
}
ORDER BY ?determination DESC(?reconError)
"""},
    "CQ10: High-Density Anomaly Distribution by Local County": {
        "cq": "Which county has the most anomalies in run R? (shown here for every run; the top row per run is the answer)",
        "datasets": "Run and Anomaly Results, LiDAR Tiles",
        "sparql": """
SELECT ?run ?county (COUNT(DISTINCT ?anomaly) AS ?anomalyCount)
WHERE {
  ?anomaly ont:generatedBy ?run ;
           ont:hasFeatureOfInterest ?patch .
  ?patch ont:partOf ?tile .
  ?tile ont:hasCounty ?county .
}
GROUP BY ?run ?county
ORDER BY ?run DESC(?anomalyCount)
"""},
}

# ═════════════ 4. EXECUTION + REPORT ═════════════════════════════════════════
FENCE = "`" * 3
LOCAL = re.compile(r"^.*[#/]")

def cell_text(binding):
    if not binding:
        return ""
    v = binding["value"]
    if binding["type"] == "uri":
        v = LOCAL.sub("", v[len(ONT):]) if v.startswith(ONT) else LOCAL.sub("", v)
    elif binding.get("datatype", "").endswith(("#double", "#float", "#decimal")):
        v = repr(float(v))
    return v.replace("|", "\\|")

def markdown_table(headers, rows):
    out = "| " + " | ".join(headers) + " |\n"
    out += "|" + " :---: |" * len(headers) + "\n"
    for row in rows:
        out += "| " + " | ".join(row) + " |\n"
    return out

def run_query(text):
    sparql = SPARQLWrapper(FUSEKI_ENDPOINT)
    sparql.setMethod(POST)
    sparql.setReturnFormat(JSON)
    sparql.setQuery(text)
    return sparql.query().convert()

def generate_report():
    md = "# Validation\n\n"
    summary = {}
    for title, info in queries.items():
        text = render(info["sparql"])
        md += f"## {title}\n\n"
        md += f"**Competency Question:** \"{info['cq']}\"\n\n"
        md += f"**Bridged Datasets:** {info['datasets']}\n\n"
        md += f"**SPARQL Query:**\n\n{FENCE}sparql\n{text}\n{FENCE}\n\n"
        try:
            res = run_query(text)
            headers = res["head"]["vars"]
            rows = [[cell_text(b.get(h)) for h in headers] for b in res["results"]["bindings"]]
            summary[title] = len(rows)
            shown = rows[:MAX_ROWS_IN_REPORT]
            md += f"**Results:** {len(rows)} row(s)"
            md += f" (showing first {MAX_ROWS_IN_REPORT})\n\n" if len(rows) > MAX_ROWS_IN_REPORT else "\n\n"
            md += (markdown_table(headers, shown) if rows else "_No rows returned._\n") + "\n"
        except Exception as e:
            summary[title] = None
            md += f"**Results:**\n\nExecution Error: `{e}`\n\n"
            
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(md, encoding="utf-8")

    print(f"{'CQ':<62}{'rows':>6}")
    for title, n in summary.items():
        flag = "ERROR" if n is None else ("EMPTY" if n == 0 else "ok")
        print(f"{title[:60]:<62}{'-' if n is None else n:>6}  {flag}")
    print(f"\nReport written to: {OUTPUT_PATH}")
    return summary


if __name__ == "__main__":
    summary = generate_report()
