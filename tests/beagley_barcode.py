"""Run the complete barcode reader on BeagleY-AI and check its decoded payload."""

from pathlib import Path
import subprocess
import sys
import tempfile

import yaml


def main():
    repo = Path(__file__).resolve().parents[1]
    config = yaml.safe_load((repo / "configs/barcode-reader-beagley-ai.yaml").read_text())
    # Keep the annotated JPEG and debug log for inspection after the run.
    output = Path(tempfile.mkdtemp(prefix="beagley-barcode-"))
    print(f"Test output: {output}", flush=True)
    config["flows"]["flow0"] = ["image", "barcode", "jpeg"]
    config["outputs"]["jpeg"]["sink"] = str(output / "frame-%02d.jpg")
    config["debug"] = {"enable_mask": 4, "out_dir": str(output)}

    test_config = output / "test.yaml"
    test_config.write_text(yaml.safe_dump(config))
    subprocess.run([sys.executable, "apps_python/app_edgeai.py", "-n", str(test_config)],
                   cwd=repo, check=True, timeout=60)
    logs = list(output.glob("python/image/*/post_1.txt"))
    if len(logs) != 1 or "decoded 'BeagleY-AI'" not in logs[0].read_text().splitlines():
        raise SystemExit("The detector and decoder did not recover the expected QR payload")
    image = output / "frame-00.jpg"
    if not image.is_file() or image.stat().st_size == 0:
        raise SystemExit("The pipeline did not write an annotated JPEG")
    print(f"Decoded BeagleY-AI. Annotated image: {image}")


if __name__ == "__main__":
    main()
