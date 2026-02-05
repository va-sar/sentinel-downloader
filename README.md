
# Sentinel Downloader & Chunker

Download **Sentinel-1 (GRD/SLC)** and **Sentinel-2** data from the [Copernicus Data Space Ecosystem (CDSE)](https://dataspace.copernicus.eu), and split large SAR images into manageable chunks with human-readable previews.

---

##  Features

-  **Unified downloader** for Sentinel-1 (SAR) and Sentinel-2 (optical)
-  Supports **GRD** (detected intensity) and **SLC** (complex, phase-preserving) products
-  Automatic **CDSE authentication** 
-  **GeoJSON-based AOI** selection (any region, any shape)
-  **SAR image chunking**: splits huge `.tiff` files into smaller tiles
-  **Preview generation**: 8-bit PNGs viewable in standard image viewers (Windows Photos, GIMP, etc.)
-  **Config-driven workflow** — no code changes needed to switch between missions or regions

---

##  Requirements

- Python 3.8+
- A free [Copernicus Data Space Ecosystem account](https://dataspace.copernicus.eu)
- Packages (see `requirements.txt`):
  - `requests`, `geopandas`, `rasterio`, `tifffile`, `Pillow`, `PyYAML`, `pandas`, `shapely`, `numpy`

---

##  Quick Start

1. **Clone the repository**
   ```bash
   git clone https://github.com/va-sar/sentinel-downloader.git
   cd sentinel-downloader


2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up configuration**
   ```bash
   cp config.example.yaml config.yaml
   ```

4. **Edit `config.yaml`** with:
   - Your CDSE username and password
   - Path to your GeoJSON AOI file
   - Desired date range, product type, and output directory

5. **Run the downloader**
   ```bash
   python download.py
   ```

6. **(Optional) Split SAR images**
   - After downloading Sentinel-1 GRD data, use `Sentinel1Splitter.py` to generate chunks and previews.

---

## Configuration Guide

Your `config.yaml` controls everything. Key parameters:

| Parameter | Description | Valid Values |
|---------|-------------|--------------|
| `collection` | Mission to download | `"SENTINEL-1"` or `"SENTINEL-2"` |
| `credentials.username` | CDSE account email | e.g., `"you@example.com"` |
| `credentials.password` | CDSE password | your password |
| `paths.geojson_s1` | Path to Sentinel-1 AOI | e.g., `"aoi/lake.geojson"` |
| `paths.geojson_s2` | Path to Sentinel-2 AOI | e.g., `"aoi/city.geojson"` |
| `sentinel1.product_type` | Product type | `"GRD"` (default) or `"SLC"` |
| `sentinel1.start_date` / `end_date` | Time range (UTC) | `"2023-01-01T00:00:00.000Z"` |
| `sentinel2.max_cloud_cover` | Max cloud % (0–100) | `5`, `10`, etc. |

> 💡 **Tips**:
> - Use **forward slashes (`/`)** in paths — they work on Windows too.
> - Dates **must end with `.000Z`** (UTC format).
> - Sentinel-1 **product type is `"GRD"` or `"SLC"`** — not `"S1GRD"`.

---

##  Acknowledgments

- Data provided by the [Copernicus Programme](https://copernicus.eu) (© European Union, 2026)
- Inspired by the need for simple, transparent, and reproducible Earth observation workflows

---

> 🔭 **Happy observing!**  
> This tool is designed to help you focus on science — not API quirks.
```