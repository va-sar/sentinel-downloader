# Import necessary libraries
import requests
import xml.etree.ElementTree as ET
from pathlib import Path
import pandas as pd
import json
import rasterio
import numpy as np
from PIL import Image
import geopandas as gpd

# Base URL of the product catalogue
catalogue_odata_url = "https://catalogue.dataspace.copernicus.eu/odata/v1"

# User-defined variables
output_folder = Path("D:\Sentinel-2\WORK\DOWNLOAD")  # Define your output folder here
geojson_file = Path(r"D:\Sentinel-2\WORK\ROI\see_4326.geojson")  # Path to your AOI GeoJSON file


gdf = gpd.read_file(geojson_file)
if gdf.crs != "EPSG:4326":
    print("Reprojecting GeoJSON to EPSG:4326...")
    gdf = gdf.to_crs("EPSG:4326")
    print(f"New CRS: {gdf.crs}")


max_cloud_cover = 5

# Ensure the output folder exists
output_folder.mkdir(parents=True, exist_ok=True)

# Read AOI from GeoJSON file
with open(geojson_file, "r") as f:
    geojson_data = json.load(f)

# Extract the geometry from the GeoJSON
aoi = geojson_data["features"][0]["geometry"]

# aoi = gdf["geometry"]

# Format the coordinates into a valid POLYGON WKT string
coordinates = aoi["coordinates"][0][0]  # First ring of the polygon
wkt_coordinates = ",".join([f"{coord[0]} {coord[1]}" for coord in coordinates])
footprint = f"POLYGON(({wkt_coordinates}))"
footprint = f"{footprint}"

# # Ensure the polygon is closed (first and last coordinates must match)
# if coordinates[0] != coordinates[-1]:
#     print("Warning: The polygon is not closed. Automatically closing it.")
#     coordinates.append(coordinates[0])  # Close the polygon
#     wkt_coordinates = ", ".join([f"{coord[0]} {coord[1]}" for coord in coordinates])
#     footprint = f"POLYGON(({wkt_coordinates}))"

print(f"AOI Footprint: {footprint}")

# Search parameters
collection_name = "SENTINEL-2"
product_type = "S2MSI1C"
search_period_start = "2023-06-01T00:00:00.000Z"
search_period_end = "2023-06-10T00:00:00.000Z"

# Build and check the search query
search_query = (
    f"{catalogue_odata_url}/Products?$filter="
    f"Collection/Name eq '{collection_name}' and "
    f"Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'productType' and att/OData.CSC.StringAttribute/Value eq '{product_type}') and "
    f"OData.CSC.Intersects(area=geography'SRID=4326;{footprint}') and "
    f"ContentDate/Start gt {search_period_start} and ContentDate/Start lt {search_period_end}"
)

# Add filtering by cloud coverage
search_query += f" and Attributes/OData.CSC.DoubleAttribute/any(att:att/Name eq 'cloudCover' and att/OData.CSC.DoubleAttribute/Value le {max_cloud_cover})"

print(f"Search Query: {search_query}")

# Run the query and display the results
response = requests.get(search_query).json()
result = pd.DataFrame.from_dict(response["value"])

# Print the first 3 results
print(result.head(3))

# Copernicus Data Space Ecosystem credentials
username = 'va.tokarev@protonmail.com'  # Replace with your actual username
password = 'Giant_Penis2cm'  # Replace with your actual password

# Get authentication token
auth_server_url = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
data = {
    "client_id": "cdse-public",
    "grant_type": "password",
    "username": username,
    "password": password,
}

response = requests.post(auth_server_url, data=data)
if response.status_code == 200:
    access_token = response.json()["access_token"]
    print("Access token obtained successfully.")
else:
    print(f"Authentication failed with status code {response.status_code}.")
    print(f"Response body: {response.text}")
    exit(1)

# Select the product and establish an authenticated session
product_identifier = result.iloc[0, 1]
product_name = result.iloc[0, 2]

# Establish session
session = requests.Session()
session.headers["Authorization"] = f"Bearer {access_token}"

# Download the manifest file
manifest_url = f"{catalogue_odata_url}/Products({product_identifier})/Nodes({product_name})/Nodes(MTD_MSIL1C.xml)/$value"

response = session.get(manifest_url, allow_redirects=False)
while response.status_code in (301, 302, 303, 307):
    manifest_url = response.headers["Location"]
    response = session.get(manifest_url, allow_redirects=False)

file = session.get(manifest_url, verify=False, allow_redirects=True)

# Save the manifest file
outfile = output_folder / "MTD_MSIL1C.xml"
outfile.write_bytes(file.content)
print(f"Manifest file saved to: {outfile}")


# Parse the manifest file and get band locations
tree = ET.parse(str(outfile))
root = tree.getroot()

band_location = []
band_location.append(f"{product_name}/{root[0][0][12][0][0][1].text}.jp2".split("/"))
band_location.append(f"{product_name}/{root[0][0][12][0][0][2].text}.jp2".split("/"))
band_location.append(f"{product_name}/{root[0][0][12][0][0][3].text}.jp2".split("/"))

print(f"Band locations: {band_location}")

# Download bands
bands = []
for band_file in band_location:
    url = (
        f"{catalogue_odata_url}/Products({product_identifier})"
        f"/Nodes({product_name})"
        f"/Nodes({band_file[1]})"
        f"/Nodes({band_file[2]})"
        f"/Nodes({band_file[3]})"
        f"/Nodes({band_file[4]})/$value"
    )

    response = session.get(url, allow_redirects=False)
    while response.status_code in (301, 302, 303, 307):
        url = response.headers["Location"]
        response = session.get(url, allow_redirects=False)

    file = session.get(url, verify=False, allow_redirects=True)

    # Save the band file
    outfile = output_folder / band_file[4]
    outfile.write_bytes(file.content)
    bands.append(str(outfile))
    print(f"Saved: {band_file[4]}")


# Map the bands to their respective channels
band_blue = rasterio.open(bands[0], driver="JP2OpenJPEG")   # Band 2 (Blue)
band_green = rasterio.open(bands[1], driver="JP2OpenJPEG")   # Band 3 (Green)
band_red = rasterio.open(bands[2], driver="JP2OpenJPEG")   # Band 4 (Red)

# Read the pixel data for each band
blue = band_blue.read(1)
green = band_green.read(1)
red = band_red.read(1)

# Normalize pixel values and apply gain
gain = 2
red_n = np.clip(red * gain / 10000, 0, 1)
green_n = np.clip(green * gain / 10000, 0, 1)
blue_n = np.clip(blue * gain / 10000, 0, 1)

# Create composite image
rgb_composite_n = np.dstack((red_n, green_n, blue_n))

# Scale pixel values to [0, 255] and convert to uint8
rgb_scaled = (rgb_composite_n * 255).astype(np.uint8)

# Save the RGB composite as a JPG file
output_jpg = output_folder / "Sentinel2_true_color.tiff"
Image.fromarray(rgb_scaled).save(output_jpg, format="TIFF")

print(f"True color image saved to: {output_jpg}")
