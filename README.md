# Wrightwood-Fire-Hazard-Safety-Zones-Map
Wildfire exposure analysis for Wrightwood, CA, built in ArcGIS Pro and arcpy: structures in CAL FIRE hazard zones and distance to the nearest fire station, with planned automated updates from a self-hosted Kubernetes homelab.


# Wrightwood Wildfire Exposure

## What this project does

Wrightwood is a mountain community in the San Gabriel Mountains, surrounded by
national forest and classified almost entirely as a Very High Fire Hazard
Severity Zone. This project measures that exposure at the level of individual
buildings:

- How many structures in and around Wrightwood fall within each CAL FIRE
  hazard class
- How far each structure is from the nearest fire station
- (Planned) Which structures are near currently active fires, updated
  automatically

**First finding:** 2,224 of 2,228 structures (99.8%) within one mile of
Wrightwood's Census boundary sit in a CAL FIRE Very High Fire Hazard
Severity Zone.

## Why I built it

I live in the Wrightwood area, so this is a question I actually care about.
I built it to learn ArcGIS Pro and arcpy hands-on, and to connect geospatial
work with the infrastructure and automation skills I've developed in
cybersecurity and my homelab.

The project is designed to grow from manual analysis into a maintained data
product:

1. **Analysis in ArcGIS Pro** — the full workflow done by hand
2. **Automation in arcpy** — the workflow rebuilt as a reusable Python toolbox
3. **Publishing** — results shared to ArcGIS Online with a dashboard
4. **Scheduled updates** — a containerized job on my Kubernetes (k3s) homelab
   that refreshes the data on a schedule

## Data sources

- CAL FIRE / Office of the State Fire Marshal: Fire Hazard Severity Zones in
  the State Responsibility Area, effective April 1, 2024
- U.S. Census Bureau: 2020 Census Designated Places
- FEMA / Esri: USA Structures
- USGS National Map: Fire Stations/EMS Stations

## Limitations

- Distances are straight-line, not driving distance or response time.
- CAL FIRE does not classify federal land, so structures on or near national
  forest land may appear unclassified rather than low-hazard.
- USGS fire station coverage may be incomplete; any missing stations would
  make distances appear longer than they are.
