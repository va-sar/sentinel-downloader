import tifffile
import numpy as np
from pathlib import Path
from PIL import Image
from datetime import datetime

def split_huge_tiff(input_path, n, base_output_dir):
    input_path = Path(input_path)
    if not input_path.is_file():
        raise FileNotFoundError(f"Input file '{input_path}' does not exist.")

    # Extract product name from filename
    product_name = input_path.stem

    # Create timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Build output path with timestamped run dir
    run_dir = Path(base_output_dir) / "SplitterRUN" / product_name / timestamp
    chunks_dir = run_dir / "chunks"
    previews_dir = run_dir / "previews"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    previews_dir.mkdir(parents=True, exist_ok=True)

    print(f"Processing: {product_name}")
    print(f"Output: {run_dir}")

    # Open TIFF
    with tifffile.TiffFile(input_path) as tif:
        page = tif.pages[0]
        height, width = page.shape[:2]
        print(f"Image size: {width} x {height}")

        chunk_w = width // n
        chunk_h = height // n

        for i in range(n):
            for j in range(n):
                y_start = i * chunk_h
                y_end = y_start + chunk_h if i < n - 1 else height
                x_start = j * chunk_w
                x_end = x_start + chunk_w if j < n - 1 else width

                # Read chunk
                full_image = page.asarray()
                chunk = full_image[y_start:y_end, x_start:x_end]

                # --- Save native linear-scale chunk ---
                chunk_path = chunks_dir / f"chunk_{i:02d}_{j:02d}.tif"
                tifffile.imwrite(chunk_path, chunk, photometric=page.photometric)
                print(f"Saved chunk: {chunk_path.name}")

                # --- Generate 8-bit preview ---
                valid_mask = chunk > 0
                if np.any(valid_mask):
                    p2, p98 = np.percentile(chunk[valid_mask], (2, 98))
                    if p98 > p2:
                        preview_norm = np.clip((chunk - p2) / (p98 - p2), 0, 1)
                    else:
                        preview_norm = np.clip(chunk / p98, 0, 1) if p98 > 0 else np.zeros_like(chunk)
                else:
                    preview_norm = np.zeros_like(chunk)

                preview_8bit = (preview_norm * 255).astype(np.uint8)
                preview_path = previews_dir / f"preview_{i:02d}_{j:02d}.tif"
                Image.fromarray(preview_8bit).save(preview_path)
                print(f"Saved preview: {preview_path.name}")

    print(f"\n Results saved in:\n{run_dir}")


if __name__ == "__main__":
    # Replace these with your local paths when testing
    input_image_path = "path/to/your/sentinel1_image.tif"
    base_output_dir = "path/to/output_directory"
    n = 3  # grid size

    try:
        split_huge_tiff(input_image_path, n, base_output_dir)
    except Exception as e:
        print(f"Error: {e}")
