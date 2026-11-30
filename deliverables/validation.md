# Validation

## CQ1: Run Parameter Verification for Flagged Patches

**Competency Question:** "Which run flagged anomaly A, what were that run's seed and threshold, and how do they differ from any other run that flagged the same patch?"

**Bridged Datasets:** Run and Anomaly Results

**SPARQL Query:**

```sparql
PREFIX ont: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/>
PREFIX d: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/data/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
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
```

**Results:** 17 row(s)

| anomaly | run | seed | threshold | otherRun | otherSeed | otherThreshold |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| anom_run_1_P02 | run_1 | 101 | 0.06 |  |  |  |
| anom_run_1_P03 | run_1 | 101 | 0.06 |  |  |  |
| anom_run_1_P09 | run_1 | 101 | 0.06 | run_2 | 202 | 0.08 |
| anom_run_1_P09 | run_1 | 101 | 0.06 | run_3 | 303 | 0.1 |
| anom_run_1_P10 | run_1 | 101 | 0.06 | run_2 | 202 | 0.08 |
| anom_run_1_P11 | run_1 | 101 | 0.06 | run_2 | 202 | 0.08 |
| anom_run_2_P06 | run_2 | 202 | 0.08 | run_3 | 303 | 0.1 |
| anom_run_2_P07 | run_2 | 202 | 0.08 | run_3 | 303 | 0.1 |
| anom_run_2_P09 | run_2 | 202 | 0.08 | run_1 | 101 | 0.06 |
| anom_run_2_P09 | run_2 | 202 | 0.08 | run_3 | 303 | 0.1 |
| anom_run_2_P10 | run_2 | 202 | 0.08 | run_1 | 101 | 0.06 |
| anom_run_2_P11 | run_2 | 202 | 0.08 | run_1 | 101 | 0.06 |
| anom_run_2_P12 | run_2 | 202 | 0.08 |  |  |  |
| anom_run_3_P06 | run_3 | 303 | 0.1 | run_2 | 202 | 0.08 |
| anom_run_3_P07 | run_3 | 303 | 0.1 | run_2 | 202 | 0.08 |
| anom_run_3_P09 | run_3 | 303 | 0.1 | run_1 | 101 | 0.06 |
| anom_run_3_P09 | run_3 | 303 | 0.1 | run_2 | 202 | 0.08 |

## CQ2: Detection Parameter Variance Across Processed Tiles

**Competency Question:** "For tile T, how do the seeds and thresholds of the runs that flagged an anomaly in it differ from those of the runs that processed it and flagged nothing?"

**Bridged Datasets:** Run and Anomaly Results, LiDAR Tiles

**SPARQL Query:**

```sparql
PREFIX ont: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/>
PREFIX d: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/data/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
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
```

**Results:** 9 row(s)

| tile | run | seed | threshold | status |
| :---: | :---: | :---: | :---: | :---: |
| T01 | run_1 | 101 | 0.06 | Flagged Anomaly |
| T01 | run_3 | 303 | 0.1 | Flagged Nothing |
| T02 | run_2 | 202 | 0.08 | Flagged Anomaly |
| T02 | run_3 | 303 | 0.1 | Flagged Anomaly |
| T03 | run_1 | 101 | 0.06 | Flagged Anomaly |
| T03 | run_2 | 202 | 0.08 | Flagged Anomaly |
| T03 | run_3 | 303 | 0.1 | Flagged Anomaly |
| T04 | run_1 | 101 | 0.06 | Flagged Nothing |
| T04 | run_2 | 202 | 0.08 | Flagged Nothing |

## CQ3: Spatial Metadata Variance Between Anomaly Locations

**Competency Question:** "Which county, resolution, and CRS apply to the tile containing anomaly A, and how do they compare to those of the tile containing anomaly B?"

**Bridged Datasets:** Run and Anomaly Results, LiDAR Tiles

**SPARQL Query:**

```sparql
PREFIX ont: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/>
PREFIX d: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/data/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?anomaly ?tile ?county ?resolution ?crs
WHERE {
  ?anomaly ont:hasFeatureOfInterest ?patch .
  ?patch ont:partOf ?tile .
  ?tile ont:hasCounty ?county ;
        ont:hasResolutionInFeet ?resolution ;
        ont:hasCRS ?crs .
}
ORDER BY ?anomaly
```

**Results:** 14 row(s)

| anomaly | tile | county | resolution | crs |
| :---: | :---: | :---: | :---: | :---: |
| anom_run_1_P02 | T01 | Ross | 1.25 | EPSG:6551 |
| anom_run_1_P03 | T01 | Ross | 1.25 | EPSG:6551 |
| anom_run_1_P09 | T03 | Licking | 1.25 | EPSG:6551 |
| anom_run_1_P10 | T03 | Licking | 1.25 | EPSG:6551 |
| anom_run_1_P11 | T03 | Licking | 1.25 | EPSG:6551 |
| anom_run_2_P06 | T02 | Ross | 2.5 | EPSG:6549 |
| anom_run_2_P07 | T02 | Ross | 2.5 | EPSG:6549 |
| anom_run_2_P09 | T03 | Licking | 1.25 | EPSG:6551 |
| anom_run_2_P10 | T03 | Licking | 1.25 | EPSG:6551 |
| anom_run_2_P11 | T03 | Licking | 1.25 | EPSG:6551 |
| anom_run_2_P12 | T03 | Licking | 1.25 | EPSG:6551 |
| anom_run_3_P06 | T02 | Ross | 2.5 | EPSG:6549 |
| anom_run_3_P07 | T02 | Ross | 2.5 | EPSG:6549 |
| anom_run_3_P09 | T03 | Licking | 1.25 | EPSG:6551 |

## CQ4: Verified Sites and Overlapping Run Anomalies

**Competency Question:** "Which entries in Verified Hopewell Sites fall in the same tile as an anomaly, and which run flagged that anomaly?"

**Bridged Datasets:** Verified Hopewell Sites, LiDAR Tiles, Run and Anomaly Results

**SPARQL Query:**

```sparql
PREFIX ont: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/>
PREFIX d: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/data/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?site ?tile ?anomaly ?run
WHERE {
  ?siteUri a ont:VerifiedHopewellSite ;
           ont:hasSiteName ?site ;
           ont:spatialRelation ?tile .
  ?anomaly ont:generatedBy ?run ;
           ont:hasFeatureOfInterest ?patch .
  ?patch ont:partOf ?tile .
}
ORDER BY ?site ?anomaly
```

**Results:** 10 row(s)

| site | tile | anomaly | run |
| :---: | :---: | :---: | :---: |
| Mock Site A | T01 | anom_run_1_P02 | run_1 |
| Mock Site A | T01 | anom_run_1_P03 | run_1 |
| Mock Site B | T02 | anom_run_2_P06 | run_2 |
| Mock Site B | T02 | anom_run_2_P07 | run_2 |
| Mock Site B | T02 | anom_run_3_P06 | run_3 |
| Mock Site B | T02 | anom_run_3_P07 | run_3 |
| Mock Site C | T02 | anom_run_2_P06 | run_2 |
| Mock Site C | T02 | anom_run_2_P07 | run_2 |
| Mock Site C | T02 | anom_run_3_P06 | run_3 |
| Mock Site C | T02 | anom_run_3_P07 | run_3 |

## CQ5: Highly Flagged Tiles Lacking Archaeological Verification

**Competency Question:** "Which tiles were flagged in at least N runs but contain no entry in Verified Hopewell Sites?"

**Bridged Datasets:** Run and Anomaly Results, LiDAR Tiles, Verified Hopewell Sites

**SPARQL Query:**

```sparql
PREFIX ont: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/>
PREFIX d: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/data/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?tile (COUNT(DISTINCT ?run) AS ?runCount)
WHERE {
  ?anomaly ont:generatedBy ?run ;
           ont:hasFeatureOfInterest ?patch .
  ?patch ont:partOf ?tile .
  FILTER NOT EXISTS {
    ?site a ont:VerifiedHopewellSite ;
          ont:spatialRelation ?tile .
  }
}
GROUP BY ?tile
HAVING (COUNT(DISTINCT ?run) >= 2)
ORDER BY DESC(?runCount)
```

**Results:** 1 row(s)

| tile | runCount |
| :---: | :---: |
| T03 | 3 |

## CQ6: Candidate Assessments Cross-Referenced with Verified Sites

**Competency Question:** "Which anomalies were judged a possible candidate, and does their tile contain an entry in Verified Hopewell Sites?"

**Bridged Datasets:** Anomaly Assessments, Run and Anomaly Results, LiDAR Tiles, Verified Hopewell Sites

**SPARQL Query:**

```sparql
PREFIX ont: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/>
PREFIX d: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/data/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?anomaly ?tile ?hasVerifiedSite
WHERE {
  
  ?assess ont:hasAssessedFeature ?patch .
  ?anomaly ont:hasFeatureOfInterest ?patch .

  
  ?assess ont:hasResult ?res .
  ?res ont:hasDetermination ?det .
  BIND(LCASE(REPLACE(STR(?det), "^.*[#/]", "")) AS ?detText)

  FILTER(CONTAINS(?detText, "confirmed"))
  ?patch ont:partOf ?tile .
  BIND(IF(EXISTS {
    ?site a ont:VerifiedHopewellSite ;
          ont:spatialRelation ?tile .
  }, "Yes", "No") AS ?hasVerifiedSite)
}
ORDER BY ?hasVerifiedSite ?tile ?anomaly
```

**Results:** 7 row(s)

| anomaly | tile | hasVerifiedSite |
| :---: | :---: | :---: |
| anom_run_1_P11 | T03 | No |
| anom_run_2_P11 | T03 | No |
| anom_run_1_P02 | T01 | Yes |
| anom_run_2_P06 | T02 | Yes |
| anom_run_2_P07 | T02 | Yes |
| anom_run_3_P06 | T02 | Yes |
| anom_run_3_P07 | T02 | Yes |

## CQ7: Non-Candidate Detections with Secondary Classifications

**Competency Question:** "Which anomalies were judged not a candidate because they are another kind of feature, what kind of feature, and what are the county and resolution of their tiles?"

**Bridged Datasets:** Anomaly Assessments, Run and Anomaly Results, LiDAR Tiles

**SPARQL Query:**

```sparql
PREFIX ont: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/>
PREFIX d: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/data/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?anomaly ?featureType ?tile ?county ?resolution
WHERE {
  
  ?assess ont:hasAssessedFeature ?patch .
  ?anomaly ont:hasFeatureOfInterest ?patch .

  
  ?assess ont:hasResult ?res .
  ?res ont:hasDetermination ?det .
  BIND(LCASE(REPLACE(STR(?det), "^.*[#/]", "")) AS ?detText)

  FILTER(CONTAINS(?detText, "rejected"))
  
  ?assess ont:hasResult ?res .
  ?res ont:hasFeatureType ?ft .
  BIND(REPLACE(STR(?ft), "^.*[#/]", "") AS ?featureType)

  ?patch ont:partOf ?tile .
  ?tile ont:hasCounty ?county ;
        ont:hasResolutionInFeet ?resolution .
}
ORDER BY ?featureType ?anomaly
```

**Results:** 6 row(s)

| anomaly | featureType | tile | county | resolution |
| :---: | :---: | :---: | :---: | :---: |
| anom_run_1_P09 | NaturalFeature | T03 | Licking | 1.25 |
| anom_run_2_P09 | NaturalFeature | T03 | Licking | 1.25 |
| anom_run_3_P09 | NaturalFeature | T03 | Licking | 1.25 |
| anom_run_1_P10 | Quarry | T03 | Licking | 1.25 |
| anom_run_2_P10 | Quarry | T03 | Licking | 1.25 |
| anom_run_1_P03 | Road | T01 | Ross | 1.25 |

## CQ8: Unflagged Verified Site Tiles

**Competency Question:** "Which entries in Verified Hopewell Sites sit in a tile that no run flagged, and what are that tile's county and resolution?"

**Bridged Datasets:** Verified Hopewell Sites, LiDAR Tiles, Run and Anomaly Results

**SPARQL Query:**

```sparql
PREFIX ont: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/>
PREFIX d: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/data/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?site ?tile ?county ?resolution
WHERE {
  ?siteUri a ont:VerifiedHopewellSite ;
           ont:hasSiteName ?site ;
           ont:spatialRelation ?tile .
  ?tile ont:hasCounty ?county ;
        ont:hasResolutionInFeet ?resolution .
  FILTER NOT EXISTS {
    ?anomaly ont:hasFeatureOfInterest ?patch .
    ?patch ont:partOf ?tile .
  }
}
ORDER BY ?site
```

**Results:** 1 row(s)

| site | tile | county | resolution |
| :---: | :---: | :---: | :---: |
| Mock Site D | T04 | Pickaway | 2.5 |

## CQ9: Reconstruction Error Variance vs Human Determination

**Competency Question:** "How do anomalies judged a possible candidate differ in reconstruction error from those judged not a candidate, and which threshold flagged each?"

**Bridged Datasets:** Anomaly Assessments, Run and Anomaly Results

**SPARQL Query:**

```sparql
PREFIX ont: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/>
PREFIX d: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/data/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?determination ?anomaly ?reconError ?run ?threshold
WHERE {
  
  ?assess ont:hasAssessedFeature ?patch .
  ?anomaly ont:hasFeatureOfInterest ?patch .

  
  ?assess ont:hasResult ?res .
  ?res ont:hasDetermination ?det .
  BIND(LCASE(REPLACE(STR(?det), "^.*[#/]", "")) AS ?detText)

  BIND(IF(CONTAINS(?detText, "confirmed"), "possible candidate", "not a candidate") AS ?determination)
  ?anomaly ont:hasReconError ?reconError ;
           ont:generatedBy ?run .
  ?run ont:hasThreshold ?threshold .
}
ORDER BY ?determination DESC(?reconError)
```

**Results:** 13 row(s)

| determination | anomaly | reconError | run | threshold |
| :---: | :---: | :---: | :---: | :---: |
| not a candidate | anom_run_3_P09 | 0.17 | run_3 | 0.1 |
| not a candidate | anom_run_2_P09 | 0.16 | run_2 | 0.08 |
| not a candidate | anom_run_1_P09 | 0.15 | run_1 | 0.06 |
| not a candidate | anom_run_2_P10 | 0.1 | run_2 | 0.08 |
| not a candidate | anom_run_1_P10 | 0.09 | run_1 | 0.06 |
| not a candidate | anom_run_1_P03 | 0.07 | run_1 | 0.06 |
| possible candidate | anom_run_2_P06 | 0.14 | run_2 | 0.08 |
| possible candidate | anom_run_1_P02 | 0.13 | run_1 | 0.06 |
| possible candidate | anom_run_3_P06 | 0.13 | run_3 | 0.1 |
| possible candidate | anom_run_2_P07 | 0.12 | run_2 | 0.08 |
| possible candidate | anom_run_2_P11 | 0.12 | run_2 | 0.08 |
| possible candidate | anom_run_1_P11 | 0.11 | run_1 | 0.06 |
| possible candidate | anom_run_3_P07 | 0.11 | run_3 | 0.1 |

## CQ10: High-Density Anomaly Distribution by Local County

**Competency Question:** "Which county has the most anomalies in run R? (shown here for every run; the top row per run is the answer)"

**Bridged Datasets:** Run and Anomaly Results, LiDAR Tiles

**SPARQL Query:**

```sparql
PREFIX ont: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/>
PREFIX d: <http://www.semanticweb.org/denny/ontologies/2026/10/untitled-ontology-3/data/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?run ?county (COUNT(DISTINCT ?anomaly) AS ?anomalyCount)
WHERE {
  ?anomaly ont:generatedBy ?run ;
           ont:hasFeatureOfInterest ?patch .
  ?patch ont:partOf ?tile .
  ?tile ont:hasCounty ?county .
}
GROUP BY ?run ?county
ORDER BY ?run DESC(?anomalyCount)
```

**Results:** 6 row(s)

| run | county | anomalyCount |
| :---: | :---: | :---: |
| run_1 | Licking | 3 |
| run_1 | Ross | 2 |
| run_2 | Licking | 4 |
| run_2 | Ross | 2 |
| run_3 | Ross | 2 |
| run_3 | Licking | 1 |

