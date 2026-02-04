# =============================================================================
# Sentinel-1 Radar Data Download from Copernicus Data Space Ecosystem (CDSE)
# =============================================================================
import requests
import json
import pandas as pd
from pathlib import Path
from datetime import datetime
import geopandas as gpd
from shapely.geometry import shape

# ----------------------------
# USER CONFIGURATION
# ----------------------------
username = "va.tokarev@protonmail.com"
password = "Giant_Penis2cm"  # ⚠️ Consider using environment variables in production

geojson_file = Path(r"D:\Sentinel-1\WORK\ROI\balaton_4326.geojson")  # Your AOI
output_base = Path(r"D:\Sentinel-1\WORK\DOWNLOAD")

# Query parameters
collection_name = "SENTINEL-1"
product_type = "sentinel-1-grd"  # Use "S1SLC" for complex data (with phase)
start_date = "2020-01-01T00:00:00.000Z"
end_date = "2025-12-12T00:00:00.000Z"

# ----------------------------
# SETUP
# ----------------------------
output_base.mkdir(parents=True, exist_ok=True)
runs_dir = output_base / "RUNS"
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
run_dir = runs_dir / timestamp
run_dir.mkdir(parents=True, exist_ok=True)

# Load and validate AOI
gdf = gpd.read_file(geojson_file)
# Extract the geometry from the GeoDataFrame
aoi = gdf.geometry[0]  # Assuming the first feature contains the AOI

# Ensure the polygon is closed (first and last coordinates must match)
if not aoi.is_closed:
    print("Warning: The polygon is not closed. Automatically closing it.")
    aoi = aoi.buffer(0)  # This ensures the polygon is valid and closed

# Format the coordinates into a valid POLYGON WKT string
wkt_coordinates = ",".join([f"{x} {y}" for x, y in aoi.exterior.coords])
footprint = f"POLYGON(({wkt_coordinates}))"

print(f"AOI Footprint: {footprint}")

# ----------------------------
# QUERY CATALOGUE
# ----------------------------
catalogue_odata_url = "https://catalogue.dataspace.copernicus.eu/odata/v1"

search_query = (
    f"{catalogue_odata_url}/Products?$filter="
    f"Collection/Name eq 'SENTINEL-1' and "
    f"Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'productType' and att/OData.CSC.StringAttribute/Value eq 'GRD') and "
    f"OData.CSC.Intersects(area=geography'SRID=4326;{footprint}') and "
    f"ContentDate/Start gt {start_date} and ContentDate/Start lt {end_date}"
)

print("🔍 Querying catalogue...")
# Run the query and display the results
response = requests.get(search_query)
if response.status_code != 200:
    print(f"❌ Query failed: {response.status_code} – {response.text}")
    exit(1)

result = response.json()["value"]
if not result:
    print("⚠️ No products found.")
    exit(0)

print(f"✅ Found {len(result)} products.")

# ----------------------------
# AUTHENTICATION
# ----------------------------
print("🔑 Authenticating...")
auth_url = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
auth_data = {
    "client_id": "cdse-public",
    "grant_type": "password",
    "username": username,
    "password": password,
}
auth_resp = requests.post(auth_url, data=auth_data)
if auth_resp.status_code != 200:
    print(f"❌ Authentication failed: {auth_resp.status_code} – {auth_resp.text}")
    exit(1)

access_token = auth_resp.json()["access_token"]
session = requests.Session()
session.headers["Authorization"] = f"Bearer {access_token}"

# ----------------------------
# DOWNLOAD PRODUCTS
# ----------------------------
for prod in result:  # Limit to first 3 products (adjust as needed)
    product_id = prod["Id"]


    # Check if product is online
    status_url = f"https://catalogue.dataspace.copernicus.eu/odata/v1/Products({product_id})/Online"
    status_resp = session.get(status_url, headers={"Authorization": f"Bearer {access_token}"})
    is_online = status_resp.json().get("value", False)


    #Uncomment to send a query!
    # if not is_online:
    #     print(f"⚠️ Product is offline. Triggering retrieval...")
    #     trigger_url = f"https://catalogue.dataspace.copernicus.eu/odata/v1/Products({product_id})/EnsuresOnlineStatus"
    #     session.post(trigger_url, headers={"Authorization": f"Bearer {access_token}"})
    #     print("   Retrieval requested. Try again in 24h.")
    #     continue



    product_name = prod["Name"]
    product_dir = run_dir / product_name
    product_dir.mkdir(exist_ok=True)

    print(f"\n📥 Downloading: {product_name}")

    # Full product .zip URL
    zip_url = f"https://download.dataspace.copernicus.eu/odata/v1/Products({product_id})/$value"

    try:
        resp = session.get(
            zip_url,
            headers={"Authorization": f"Bearer {access_token}"},  # ← explicitly add
            stream=True
        )
        resp.raise_for_status()

        zip_path = product_dir / f"{product_name}.zip"
        with open(zip_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"✅ Saved to: {zip_path}")

    except Exception as e:
        print(f"❌ Failed to download {product_name}: {e}")
        continue

print(f"\n🎉 All done! Results saved in: {run_dir}")
