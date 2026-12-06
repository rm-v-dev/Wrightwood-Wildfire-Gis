# Project notes

Working notes for the Wrightwood wildfire exposure project: data sources,
decisions, settings, and findings. The README summarizes; this file records
the details behind it.

## Environment

| Item | Value |
|---|---|
| Software | ArcGIS Pro 3.6 (CSUSB student license) |
| Project | `MyProject.aprx`, default geodatabase `MyProject.gdb` |
| Coordinate system | NAD 1983 California (Teale) Albers (Meters), also set as the Output Coordinate System environment |
| Why this system | Web Mercator distorts area and distance; Teale Albers is built for accurate measurement across California |

## Data sources

| Dataset | Publisher | Accessed via | Date accessed | Notes |
|---|---|---|---|---|
| 2020 Census Designated Places (CDPs) | U.S. Census Bureau | Living Atlas: *USA Census 2020 Redistricting Census Designated Places* | 2026-12-02 | Name field: `BASENAME` |
| Fire Hazard Severity Zones, SRA, effective April 1, 2024 | CAL FIRE / Office of the State Fire Marshal | Download from osfm.fire.ca.gov/fhsz (`FHSZSRA_23_3.gdb`) | 2026-12-02 | Hazard field: `FHSZ_Description`. Styled with the included `.lyrx` |
| USA Structures | FEMA (via Esri Living Atlas) | Living Atlas: *USA Structures* | 2026-12-02 | Building footprints with occupancy fields |
| Fire Stations/EMS Stations | USGS National Map (National Structures Dataset) | `carto.nationalmap.gov/arcgis/rest/services/structures/MapServer/51` | 2026-12-03 | Replaced CAL FIRE data (see below) |

**Substitution:** CAL FIRE's *Facilities for Wildland Fire Protection* was the
first choice for fire stations, but as of 2026-12-03 its server
(`egis.fire.ca.gov`) required a login and the open-data download failed. The
USGS layer was used instead. USGS defines a fire station as any building that
houses a fire engine and dispatches crews, regardless of agency; it excludes
ambulance-only stations.

**Not used:** the proposed 2026 SRA hazard maps (in public comment through
2027-01-08) and the 2025 LRA maps (which cover cities, not unincorporated
Wrightwood).

## Workflow

The cleaned commands are in [`scripts/workflow_history.py`](scripts/workflow_history.py).

| # | Step | Tool | Key settings | Output |
|---|---|---|---|---|
| 1 | Select Wrightwood's Census boundary | Select Layer By Attribute | `BASENAME = 'Wrightwood'` | Selection |
| 2 | Create study area | Pairwise Buffer | 1 mile, dissolve all, planar | `StudyArea` |
| 3 | Clip hazard zones | Pairwise Clip | | `FHSZ_Wrightwood` |
| 4 | Clip structures | Pairwise Clip | | `USA_Structures__Wrightwood` |
| 5 | Attach hazard class to structures | Spatial Join | One to one, keep all targets, intersect | `Wrightwood_Structures_FHSZ` |
| 6 | Count by hazard class | Summary Statistics | Count `OBJECTID`, case `FHSZ_Description` | `Wrightwood_Structures_Summary` |
| 7 | Select nearby stations | Select Layer By Location | Within 15 miles of `StudyArea` | Selection |
| 8 | Save stations | Copy Features | | `FireStations_Active` |
| 9 | Distance to nearest station | Near | Planar, miles | Adds `NEAR_FID`, `NEAR_DIST` |
| 10 | Group distances | Calculate Field (Python) | Breaks at 1, 3, 5 miles | Adds `DistBand` |
| 11 | Summarize distances | Summary Statistics | Count by `DistBand`; mean, min, max of `NEAR_DIST` | `Summary_DistBand`, `Summary_Dist` |

## Decisions and why

- **Study area = Census boundary + 1 mile.** The official CDP boundary is
  reproducible; the buffer adds the wildland-urban interface around town,
  where wildfire risk concentrates.
- **SRA hazard maps.** Wrightwood is unincorporated, so the state classifies
  its hazard. The surrounding national forest is federal land, which CAL FIRE
  does not classify.
- **Spatial Join kept all structures.** Without "keep all target features,"
  the 4 unclassified structures would have been silently dropped.
- **Stations not clipped.** The nearest station to a home on the edge of town
  may lie outside the study area, so stations were selected within 15 miles.
- **Planar distance.** Accurate here because the data is in a projected
  system built for California and the distances are short.
- **Distance bands (under 1, 1 to 3, 3 to 5, 5+ miles).** Readers grasp
  categories faster than raw distances; the raw `NEAR_DIST` field is kept.

## Findings

- **2,228** structures in the study area.
- **2,224 of 2,228 (99.8%)** are in a CAL FIRE **Very High** Fire Hazard
  Severity Zone. Every CAL FIRE zone inside the study area is Very High.
- **4** structures are unclassified (null hazard), outside CAL FIRE's
  classified area.
- The 1-mile buffer crosses into Los Angeles County; at least one structure
  is listed in that county.
- **28** USGS fire stations lie within 15 miles of the study area.
- Distance to nearest station: *add the mean, minimum, and maximum from
  `Summary_Dist`, and the count per band from `Summary_DistBand`.*

## Limitations

- **Straight-line distance.** Mountain roads make real driving distance and
  response time longer.
- **Unclassified is not low-risk.** Null hazard values mean CAL FIRE did not
  classify the land, usually because it is federal.
- **Station coverage.** USGS data is partly volunteer-compiled and may be
  incomplete; any missing station makes distances look longer than they are.
- **Data dates.** Hazard zones are the maps in effect as of 2024; proposed
  2026 updates may change classifications.

## Parameters for the Phase 2 toolbox

| Parameter | Current value |
|---|---|
| Place name | Wrightwood |
| Buffer distance | 1 mile |
| Station search distance | 15 miles |
| Distance band breaks | 1, 3, 5 miles |
| Output geodatabase | Project default |

## Next steps

1. Finish and export the map layout (PNG and PDF) to `docs/images`.
2. Rebuild `workflow_history.py` as a standalone script, then a Python
   toolbox (`.pyt`) with the parameters above.
3. Publish results to ArcGIS Online with a dashboard.
4. Automate updates with the ArcGIS API for Python on the k3s homelab.
