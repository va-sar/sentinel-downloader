import os
import subprocess
import sys
import yaml
from pathlib import Path

def main():
    # Load config
    config_path = "config.yaml"
    if not Path(config_path).exists():
        print(f"Error: {config_path} not found.")
        sys.exit(1)

    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    collection = config.get("collection")
    if collection not in ["SENTINEL-1", "SENTINEL-2"]:
        print("Error: 'collection' must be 'SENTINEL-1' or 'SENTINEL-2'")
        sys.exit(1)

    # Select script and parameters
    if collection == "SENTINEL-1":
        script = "Sentinel-1.py"
        geojson = config["paths"]["geojson_s1"]
        start = config["sentinel1"]["start_date"]
        end = config["sentinel1"]["end_date"]
        product_type = config["sentinel1"]["product_type"]
        cloud_cover = None
    else:  # SENTINEL-2
        script = "Sentinel-2.py"
        geojson = config["paths"]["geojson_s2"]
        start = config["sentinel2"]["start_date"]
        end = config["sentinel2"]["end_date"]
        cloud_cover = config["sentinel2"]["max_cloud_cover"]
        product_type = None

    # Prepare environment variables
    env = os.environ.copy()
    env.update({
        "CDSE_USERNAME": config["credentials"]["username"],
        "CDSE_PASSWORD": config["credentials"]["password"],
        "GEOJSON_FILE": geojson,
        "OUTPUT_BASE": config["paths"]["output_base"],
        "START_DATE": start,
        "END_DATE": end,
    })
    if cloud_cover is not None:
        env["MAX_CLOUD_COVER"] = str(cloud_cover)
    if product_type is not None:
        env["PRODUCT_TYPE"] = str(product_type)

    # Run selected script
    print(f"Running {script} (collection: {collection})...")
    result = subprocess.run([sys.executable, script], env=env)

    if result.returncode != 0:
        print(f"\n {script} failed with exit code {result.returncode}")
        sys.exit(result.returncode)
    else:
        print(f"\n {script} completed successfully.")

if __name__ == "__main__":
    main()
