"""Rebuild the SDK 11.0 AM67A barcode model with TI's x86 Linux tools."""

import argparse
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import onnxruntime as ort
import yaml


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "compiled-models" / (
    "SDK11.1_od-8209_onnxrt_edgeai-mmdet_barcode-demo_"
    "yolox-nano-barcode-detection_onnx"
)


def compile_model(output):
    tools = Path(os.environ["TIDL_TOOLS_PATH"]).resolve()
    # TI identifies its tool build by commit in version.txt.
    if (tools / "version.txt").read_text().splitlines() != [
        "SOC=am67a", "a20dedb0e7fb135488cefe346f51c1da7d793147",
    ]:
        raise ValueError("Set TIDL_TOOLS_PATH to the 11_00_06_00 AM67A tools")
    if "TIDLCompilationProvider" not in ort.get_available_providers():
        raise RuntimeError("Install TI's 11_00_06_00 ONNX Runtime on x86-64 Linux")
    if output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")

    params = yaml.safe_load((SOURCE / "param.yaml").read_text())
    session = params["session"]
    model = SOURCE / session["model_path"]
    # The upstream compiler captured the twelve preprocessed NCHW images
    # as float32 values. The packaged ONNX graph takes uint8 in [0, 255].
    shape = session["input_details"][0]["shape"]
    raw = SOURCE / "artifacts/tempDir/subgraph_0_calib_raw_data.bin"
    frames = np.fromfile(raw, dtype="<f4").reshape(-1, *shape).astype(np.uint8)
    recipe = Path(__file__).parent / "barcode-demo" / (model.stem + "_model_config.yaml")
    options = yaml.safe_load(recipe.read_text())["session"]["runtime_options"]
    quantization = "advanced_options:quantization_scale_type"
    options[quantization] = session["runtime_options"][quantization]
    options["object_detection:meta_layers_names_list"] = str(model.with_suffix(".prototxt"))
    if len(frames) != options["advanced_options:calibration_frames"]:
        raise ValueError("The calibration dataset does not match the configured frame count")

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as work:
        artifacts = Path(work) / "artifacts"
        artifacts.mkdir()
        options.update(tidl_tools_path=str(tools), artifacts_folder=str(artifacts))
        sess_options = ort.SessionOptions()
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_DISABLE_ALL
        sess_options.intra_op_num_threads = 1
        runtime = ort.InferenceSession(str(model), sess_options, providers=[
            ("TIDLCompilationProvider", options), "CPUExecutionProvider",
        ])
        input_name = runtime.get_inputs()[0].name
        for frame in frames:
            runtime.run(None, {input_name: frame})
        del runtime

        # The runtime uses only the top-level artifacts. Keep compiler traces
        # and absolute paths from the host out of the deployed package.
        package = Path(work) / "package"
        (package / "artifacts").mkdir(parents=True)
        for name in (
            "subgraph_0_tidl_net.bin", "subgraph_0_tidl_io_1.bin",
            "onnxrtMetaData.txt", "allowedNode.txt",
        ):
            shutil.copy2(artifacts / name, package / "artifacts" / name)
        shutil.copytree(model.parent, package / "model")
        shutil.copy2(SOURCE / "dataset.yaml", package)
        runtime_params = {key: params[key] for key in ("task_type", "preprocess", "postprocess", "metric")}
        runtime_params["session"] = {key: session[key] for key in (
            "session_name", "model_path", "artifacts_folder", "input_optimization",
            "input_mean", "input_scale", "input_details", "output_details",
        )}
        runtime_params["session"]["target_device"] = "AM67A"
        (package / "param.yaml").write_text(yaml.safe_dump(runtime_params, sort_keys=False))
        package.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for the deployable model package")
    compile_model(parser.parse_args().output.resolve())
