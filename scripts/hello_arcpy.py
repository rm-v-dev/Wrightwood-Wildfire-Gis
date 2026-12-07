import arcpy

print("arcpy version", arcpy.GetInstallInfo()["Version"])
print("liscense level", arcpy.ProductInfo())