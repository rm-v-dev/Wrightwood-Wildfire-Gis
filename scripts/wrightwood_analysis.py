"""
Wrightwood Wildfire Exposure: standalone analysis script

Run with ArcGIS Pro's Python, passing the project folder:
    & "C:\\Program Files\\ArcGIS\\Pro\\bin\\Python\\envs\\arcgispro-py3\\python.exe" scripts\\wrightwood_analysis.py "path\\to\\MyProject"

Comment labels:
    INPUT   data the tool reads
    OUTPUT  data the tool writes
    PARAM   a value a user would reasonably change (future toolbox parameter)
"""

import sys
from pathlib import Path
import arcpy

# --------------------------------------------------------------------------
# PARAMETERS: the values a user of this tool would change
# --------------------------------------------------------------------------
PLACE_NAME = "Wrightwood"        # Census Designated Place to analyze
BUFFER_DISTANCE = "1 Miles"      # how far into the surrounding wildland to look
STATION_SEARCH = "15 Miles"      # how far out to look for fire stations
# Distance band breaks (miles) are set in BAND_CODE_BLOCK below: 1, 3, 5

# --------------------------------------------------------------------------
# PATHS: the project folder arrives as a command-line argument
# --------------------------------------------------------------------------
PROJECT = Path(sys.argv[1])
GDB = str(PROJECT / "ScriptOutputs.gdb")
if not arcpy.Exists(GDB):
    arcpy.management.CreateFileGDB(str(PROJECT), "ScriptOutputs.gdb")


def out(name):
    """Full path for an output in ScriptOutputs.gdb."""
    return str(Path(GDB) / name)


# --------------------------------------------------------------------------
# INPUTS: original sources, by path or URL
# --------------------------------------------------------------------------
FHSZ = str(PROJECT / r"data\raw\calfire_fhsz_sra_2024\FHSZSRA_23_3\FHSZSRA_23_3.gdb" / "FHSZSRA_23_3")
CDP_URL = "https://services.arcgis.com/P3ePLMYs2RVChkJx/arcgis/rest/services/USA_Census_2020_Redistricting_Census_Designated_Places_(CDPs)/FeatureServer/0"         # paste from Properties → Source
STRUCTURES_URL = "https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/USA_Structures_View/FeatureServer/0"  # paste from Properties → Source
STATIONS_URL = "https://carto.nationalmap.gov/arcgis/rest/services/structures/MapServer/51"

# --------------------------------------------------------------------------
# ENVIRONMENT: settings your Pro project used to handle for you
# --------------------------------------------------------------------------
arcpy.env.workspace = GDB
arcpy.env.overwriteOutput = True
arcpy.env.outputCoordinateSystem = arcpy.SpatialReference(3310)  # CA Teale Albers


# 1. Make a layer holding only the community's Census boundary ------------
# MakeFeatureLayer with a where clause filters as it creates the layer,
# replacing the separate select step used inside Pro.
arcpy.management.MakeFeatureLayer(
    in_features=CDP_URL,                                 # INPUT
    out_layer="cdp_layer",
    where_clause=f"BASENAME = '{PLACE_NAME}'",           # PARAM: place name
)

# 2. Buffer it into the study area ------------------------------------------
arcpy.analysis.PairwiseBuffer(
    in_features="cdp_layer",                             # INPUT
    out_feature_class=out("StudyArea"),                  # OUTPUT
    buffer_distance_or_field=BUFFER_DISTANCE,            # PARAM: buffer distance
    dissolve_option="ALL",
    method="PLANAR",
)

# 3. Clip the hazard zones to the study area --------------------------------
arcpy.analysis.PairwiseClip(
    in_features=FHSZ,                                    # INPUT
    clip_features=out("StudyArea"),                      # INPUT
    out_feature_class=out("FHSZ_Wrightwood"),            # OUTPUT
)

# 4. Clip the structures to the study area ----------------------------------
arcpy.analysis.PairwiseClip(
    in_features=STRUCTURES_URL,                          # INPUT
    clip_features=out("StudyArea"),                      # INPUT
    out_feature_class=out("USA_Structures__Wrightwood"), # OUTPUT
)

# 5. Attach a hazard class to every structure -------------------------------
# KEEP_ALL keeps structures outside any zone (their hazard value is null).
arcpy.analysis.SpatialJoin(
    target_features=out("USA_Structures__Wrightwood"),  # INPUT
    join_features=out("FHSZ_Wrightwood"),                # INPUT
    out_feature_class=out("Wrightwood_Structures_FHSZ"), # OUTPUT
    join_operation="JOIN_ONE_TO_ONE",
    join_type="KEEP_ALL",
    match_option="INTERSECT",
)

# 6. Count structures by hazard class ---------------------------------------
arcpy.analysis.Statistics(
    in_table=out("Wrightwood_Structures_FHSZ"),          # INPUT
    out_table=out("Wrightwood_Structures_Summary"),      # OUTPUT
    statistics_fields="OBJECTID COUNT",
    case_field="FHSZ_Description",
)

# 7. Select fire stations near the study area -------------------------------
# Not clipped: the nearest station to an edge home may lie outside the buffer.
# A layer is made first because selections only exist on layers.
arcpy.management.MakeFeatureLayer(
    in_features=STATIONS_URL,                            # INPUT
    out_layer="stations_layer",
)
arcpy.management.SelectLayerByLocation(
    in_layer="stations_layer",
    overlap_type="WITHIN_A_DISTANCE",
    select_features=out("StudyArea"),                    # INPUT
    search_distance=STATION_SEARCH,                      # PARAM: search distance
    selection_type="NEW_SELECTION",
)

# 8. Save the selected stations ---------------------------------------------
arcpy.management.CopyFeatures(
    in_features="stations_layer",                        # INPUT (selection)
    out_feature_class=out("FireStations_Active"),        # OUTPUT
)

# 9. Distance from each structure to the nearest station --------------------
# Edits its input in place: adds NEAR_FID and NEAR_DIST (miles).
arcpy.analysis.Near(
    in_features=out("Wrightwood_Structures_FHSZ"),       # INPUT and OUTPUT
    near_features=out("FireStations_Active"),            # INPUT
    method="PLANAR",
    distance_unit="Miles",
)

# 10. Group distances into bands --------------------------------------------
# Edits its input in place: adds the DistBand text field.
BAND_CODE_BLOCK = """def band(d):
    if d < 1:
        return "Under 1 mi"
    elif d < 3:
        return "1 to 3 mi"
    elif d < 5:
        return "3 to 5 mi"
    return "5+ mi"
"""  # PARAM: band breaks 1, 3, 5 miles

arcpy.management.CalculateField(
    in_table=out("Wrightwood_Structures_FHSZ"),          # INPUT and OUTPUT
    field="DistBand",
    expression="band(!NEAR_DIST!)",
    expression_type="PYTHON3",
    code_block=BAND_CODE_BLOCK,
    field_type="TEXT",
)

# 11. Summarize the distances -----------------------------------------------
arcpy.analysis.Statistics(
    in_table=out("Wrightwood_Structures_FHSZ"),          # INPUT
    out_table=out("Summary_DistBand"),                   # OUTPUT
    statistics_fields="OBJECTID COUNT",
    case_field="DistBand",
)

arcpy.analysis.Statistics(
    in_table=out("Wrightwood_Structures_FHSZ"),          # INPUT
    out_table=out("Summary_Dist"),                       # OUTPUT
    statistics_fields="NEAR_DIST MEAN;NEAR_DIST MIN;NEAR_DIST MAX",
)

print("Workflow complete. Outputs saved to:", GDB)
