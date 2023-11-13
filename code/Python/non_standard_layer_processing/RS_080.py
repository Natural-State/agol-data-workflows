# Script to import Lang et al 2023 canopy height model to AGOL
# Dataset includes the canopy height model and a standard deviation of the estimate layer.
# The script requires both.

import agol_dirs as dirs
import arcpy
import os
import re
import pandas as pd

def renameBands(raster, new_names):
    bnames = raster.bandNames
    if len(bnames) != len(new_names):
        raise ValueError("The number of new names provided does not match the number of bands.")
    for i in range(len(new_names)):
        if bnames[i] != new_names[i]:
            raster.renameBand(bnames[i], new_names[i])


# Specify run variables
rs_layer = "RS_078"  # unique id in the metadata table
rawDir = r"C:\Users\mroga\OneDrive - Natural State\Documents - Data Science Division\GIS\Remote_sensing\Canopy_height"  # folder with raw directories
pattern = f"Lang et al 2023 Global Canopy Height 10m.*\.tif$"  # naming convention for canopy height model tiles
std_pattern = f".*Std 10m.*\.tif$"  # naming convention for standard deviation tiles

# Get files
files = [f for f in os.listdir(rawDir) if re.match(pattern, f)]
std_files = [f for f in os.listdir(rawDir) if re.match(std_pattern, f)]

if len(files) != len(std_files):
    raise ValueError("The number of tiles for the model and standard deviation do not match.")

# Import metadata sheet
metadata = pd.read_excel(dirs.metadata_dir, sheet_name="AGOL_properties")
metadata = metadata.set_index("Layer ID")

# Get local GDB info
gdb_name = metadata.at[rs_layer, "GDB"] + ".gdb"
gdb_dir = os.path.join(dirs.proj_dir, gdb_name)

# Layer name
outname = f"{rs_layer}_{dirs.clip_boundary_name}"

# Specify the number of tiles covering the AOI
n_tiles = len(files)

# Overwrite layer
arcpy.env.workspace = gdb_dir
if arcpy.Exists(outname):
    arcpy.Delete_management(outname)

if n_tiles == 1:

    raw = arcpy.Raster(
        os.path.join(rawDir, files[0])
    )

    renameBands(raw, ['CHM_m'])

    std_raw = arcpy.Raster(
        os.path.join(rawDir, std_files[0])
    )

    renameBands(std_raw, ['Std_m'])

    arcpy.management.CompositeBands([raw, std_raw], os.path.join(rawDir, "raw_composite_temp.tif"))

    # arcpy.env.workspace = gdb_dir

    arcpy.Clip_management(in_raster=os.path.join(rawDir, "raw_composite_temp.tif"),
                          out_raster=os.path.join(gdb_dir, outname),
                          in_template_dataset=os.path.join(os.path.join(dirs.proj_dir,
                                                                        "Boundaries.gdb", dirs.clip_boundary_name)),
                          clipping_geometry="ClippingGeometry",
                          nodata_value="nan", maintain_clipping_extent="NO_MAINTAIN_EXTENT")

    arcpy.Delete_management(os.path.join(rawDir, "raw_composite_temp.tif"))

elif n_tiles > 1:

    input_rasters = [f"temp{i + 1}" for i in range(len(files))]

    for i in range(len(files)):
        raw = arcpy.Raster(
            os.path.join(rawDir, files[i])
        )

        renameBands(raw, ['CHM_m'])

        std_raw = arcpy.Raster(
            os.path.join(rawDir, std_files[0])
        )

        renameBands(std_raw, ['Std_m'])

        arcpy.management.CompositeBands([raw, std_raw], os.path.join(rawDir, "raw_composite_temp.tif"))

        arcpy.Clip_management(in_raster=os.path.join(rawDir, "raw_composite_temp.tif"),
                              out_raster=os.path.join(gdb_dir, input_rasters[i]),
                              in_template_dataset=os.path.join(os.path.join(dirs.proj_dir,
                                                                            "Boundaries.gdb",
                                                                            dirs.clip_boundary_name)),
                              clipping_geometry="ClippingGeometry",
                              nodata_value="nan",
                              maintain_clipping_extent="NO_MAINTAIN_EXTENT")

        arcpy.Delete_management(os.path.join(rawDir, "raw_composite_temp.tif"))

    arcpy.env.workspace = gdb_dir
    arcpy.MosaicToNewRaster_management(input_rasters=input_rasters,
                                       output_location=gdb_dir,
                                       raster_dataset_name_with_extension=outname,
                                       number_of_bands=2)

    arcpy.Delete_management(in_data=input_rasters)
