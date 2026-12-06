"""
Wrightwood Wildfire Exposure: cleaned geoprocessing history (sessions 1-2)

The final ArcGIS Pro workflow, rebuilt from Analysis > History with the
exploratory steps, reruns and styling removed. Each tool runs once, in order.

How to run it:
    Open the ArcGIS Pro project, then paste this file into the Python window
    (View > Python Window). It uses the layer names in the open map and saves
    outputs to the project's default geodatabase.

Phase 2 turns this into a standalone Python toolbox (.pyt) whose PARAMETERS
below become user inputs.

Comment labels:
    INPUT   data the tool reads
    OUTPUT  data the tool writes
    PARAM   a value a user would reasonably change (future toolbox parameter)
    Settings left at their defaults are omitted; arcpy fills them in.
"""

import os
import arcpy

# --------------------------------------------------------------------------
# PARAMETERS: the values a user of this tool would change
# --------------------------------------------------------------------------
PLACE_NAME = "Wrightwood"        # Census Designated Place to analyze
BUFFER_DISTANCE = "1 Miles"      # how far into the surrounding wildland to look
STATION_SEARCH = "15 Miles"      # how far out to look for fire stations
# Distance band breaks (miles) are set in BAND_CODE_BLOCK below: 1, 3, 5

# Outputs go to the project's default geodatabase, never a hard-coded path,
# so the script works on any machine.
GDB = arcpy.env.workspace
arcpy.env.overwriteOutput = True


def out(name):
    """Full path for an output feature class or table in the project GDB."""
    return os.path.join(GDB, name)


# --------------------------------------------------------------------------
# Map layers this workflow reads (names as they appear in the Contents pane)
# --------------------------------------------------------------------------
CDP_LAYER = "Census_Designated_Place"            # Living Atlas: 2020 Census CDPs
FHSZ_LAYER = "FHSZSRA_23_3"                      # CAL FIRE SRA FHSZ, eff. 2024-04-01
STRUCTURES_LAYER = "USA_Structures_A"            # Living Atlas: USA Structures
STATIONS_LAYER = "Fire Stations/EMS Stations"    # USGS National Map, layer 51


# 1. Select the community's Census boundary --------------------------------
# No output: changes which feature is selected in CDP_LAYER.
arcpy.management.SelectLayerByAttribute(
    in_layer_or_view=CDP_LAYER,                          # INPUT
    selection_type="NEW_SELECTION",
    where_clause=f"BASENAME = '{PLACE_NAME}'",           # PARAM: place name
)

# 2. Buffer it into the study area ------------------------------------------
# Uses only the selected feature from step 1.
arcpy.analysis.PairwiseBuffer(
    in_features=CDP_LAYER,                               # INPUT (selection)
    out_feature_class=out("StudyArea"),                  # OUTPUT
    buffer_distance_or_field=BUFFER_DISTANCE,            # PARAM: buffer distance
    dissolve_option="ALL",
    method="PLANAR",
)

# 3. Clip the hazard zones to the study area --------------------------------
arcpy.analysis.PairwiseClip(
    in_features=FHSZ_LAYER,                              # INPUT
    clip_features=out("StudyArea"),                      # INPUT
    out_feature_class=out("FHSZ_Wrightwood"),            # OUTPUT
)

# 4. Clip the structures to the study area ----------------------------------
arcpy.analysis.PairwiseClip(
    in_features=STRUCTURES_LAYER,                        # INPUT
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
# No output: changes which features are selected in STATIONS_LAYER.
arcpy.management.SelectLayerByLocation(
    in_layer=STATIONS_LAYER,                             # INPUT
    overlap_type="WITHIN_A_DISTANCE",
    select_features=out("StudyArea"),                    # INPUT
    search_distance=STATION_SEARCH,                      # PARAM: search distance
    selection_type="NEW_SELECTION",
)

# 8. Save the selected stations ---------------------------------------------
arcpy.management.CopyFeatures(
    in_features=STATIONS_LAYER,                          # INPUT (selection)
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

# Clear leftover selections so later work starts clean.
for layer in (CDP_LAYER, STATIONS_LAYER):
    arcpy.management.SelectLayerByAttribute(layer, "CLEAR_SELECTION")

print("Workflow complete. Outputs saved to:", GDB)
