import tifffile
import numpy as np
import os
from pathlib import Path
from PIL import Image

print(f"Using tifffile version: {tifffile.__version__}")

def split_huge_tiff(input_path, n, base_output_dir):
    """
    Splits a huge TIFF into an n x n grid.
    Saves:
      - Native linear-scale chunks as float32 GeoTIFFs
      - 8-bit preview PNGs for visual inspection
    Directory structure:
      base_output_dir/<product_name>/chunks/
      base_output_dir/<product_name>/previews/
    """
    input_path = Path(input_path)
    if not input_path.is_file():
        raise FileNotFoundError(f"Input file '{input_path}' does not exist.")

    # Extract product name from filename (remove .tiff)
    product_name = input_path.stem  # e.g., 's1a-iw-grd-vv-20230929t164256-...-001'

    # Create output structure
    product_dir = Path(base_output_dir) / "SplitterRUN" / product_name
    chunks_dir = product_dir / "chunks"
    previews_dir = product_dir / "previews"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    previews_dir.mkdir(parents=True, exist_ok=True)

    print(f"Processing: {product_name}")
    print(f"Output: {product_dir}")

    # Open TIFF
    with tifffile.TiffFile(input_path) as tif:
        page = tif.pages[0]
        height, width = page.shape[:2]
        print(f"Image size: {width} x {height}")

        if n <= 0:
            raise ValueError("`n` must be a positive integer.")

        chunk_w = width // n
        chunk_h = height // n

        for i in range(n):
            for j in range(n):
                y_start = i * chunk_h
                y_end = y_start + chunk_h if i < n - 1 else height
                x_start = j * chunk_w
                x_end = x_start + chunk_w if j < n - 1 else width

                # Read chunk
                try:
                    full_image = page.asarray()  # For large files, consider using memmap or rasterio
                    chunk = full_image[y_start:y_end, x_start:x_end]
                except Exception as e:
                    print(f"⚠️ Skipping chunk ({i},{j}): {e}")
                    continue

                # --- Save native linear-scale chunk (scientific use) ---
                chunk_path = chunks_dir / f"chunk_{i:02d}_{j:02d}.tif"
                tifffile.imwrite(
                    chunk_path,
                    chunk,  # Ensure float32
                    photometric=page.photometric
                )
                print(f"💾 Saved chunk: {chunk_path.name}")

                # --- Generate 8-bit preview (for default viewers) ---
                # Apply contrast stretch: clip to 2nd–98th percentile
                valid_mask = chunk > 0
                if np.any(valid_mask):
                    p2, p98 = np.percentile(chunk[valid_mask], (2, 98))
                    # Avoid division by zero
                    if p98 > p2:
                        preview_norm = np.clip((chunk - p2) / (p98 - p2), 0, 1)
                    else:
                        preview_norm = np.clip(chunk / p98, 0, 1) if p98 > 0 else np.zeros_like(chunk)
                else:
                    preview_norm = np.zeros_like(chunk)

                preview_8bit = (preview_norm * 255).astype(np.uint8)
                preview_path = previews_dir / f"preview_{i:02d}_{j:02d}.tif"
                Image.fromarray(preview_8bit).save(preview_path)
                print(f"🖼️  Saved preview: {preview_path.name}")

    print(f"\n✅ Done! Results in:\n{product_dir}")


if __name__ == "__main__":
    # Configuration
    input_image_path = r'D:\Sentinel-1\s1a-iw-grd-vv-20230929t164256-20230929t164321-050545-06168e-001.tiff'
    n = 3  # Grid size (3x3)
    base_output_dir = r'D:\Sentinel-1'  # Base folder for SplitterRUN

    try:
        split_huge_tiff(input_image_path, n, base_output_dir)
    except Exception as e:
        print(f"❌ Error: {e}")