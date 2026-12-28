import hashlib
import inspect
import io
import json
import os
from pathlib import Path
import platform
from tempfile import NamedTemporaryFile
from threading import Lock

import torch
from torch import nn

from pingu.runtime.paths import model_file_digest


_EXPORT_LOCK = Lock()


class _FeatureExport(nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, image):
        return self.model.features(image)


def _build(trt, logger, model, patch, output_dtype, check):
    import onnx

    example = torch.zeros(1, 37, 32, 64, 32)
    exported = io.BytesIO()
    options = {"dynamo": False} if "dynamo" in inspect.signature(torch.onnx.export).parameters else {}
    with _EXPORT_LOCK:
        check()
        torch.onnx.export(_FeatureExport(model).eval(), example, exported, input_names=["image"],
                          output_names=["features"], opset_version=17, **options)
    graph = onnx.load_model_from_string(exported.getvalue())
    for tensor in (graph.graph.input[0], graph.graph.output[0]):
        for dim, size in zip(tensor.type.tensor_type.shape.dim[2:], patch):
            dim.dim_value = int(size)
    check()
    builder = trt.Builder(logger)
    network = builder.create_network(1 << int(trt.NetworkDefinitionCreationFlag.EXPLICIT_BATCH))
    parser = trt.OnnxParser(network, logger)
    parser.set_flag(trt.OnnxParserFlag.NATIVE_INSTANCENORM)
    if not parser.parse(graph.SerializeToString()):
        errors = [str(parser.get_error(i)) for i in range(parser.num_errors)]
        raise RuntimeError("TensorRT could not parse the joint backbone: " + " ".join(errors))
    config = builder.create_builder_config()
    config.set_memory_pool_limit(trt.MemoryPoolType.WORKSPACE, 3 * 1024 ** 3)
    if output_dtype == trt.float16:
        config.set_flag(trt.BuilderFlag.FP16)
    else:
        config.clear_flag(trt.BuilderFlag.TF32)
    network.get_output(0).dtype = output_dtype
    plan = builder.build_serialized_network(network, config)
    check()
    if plan is None:
        raise RuntimeError("TensorRT could not build the requested backbone on the selected GPU.")
    return bytes(plan)


def _matches_bindings(engine, trt, patch, channels, output_dtype):
    return (engine is not None and engine.num_io_tensors == 2
            and {engine.get_tensor_name(i) for i in range(2)} == {"image", "features"}
            and tuple(engine.get_tensor_shape("image")) == (1, 37, *patch)
            and tuple(engine.get_tensor_shape("features")) == (1, channels, *patch)
            and engine.get_tensor_dtype("image") == trt.float32
            and engine.get_tensor_dtype("features") == output_dtype)


class _FeatureEngine:
    def __init__(self, logger, runtime, engine, device, output_dtype):
        self.logger = logger
        self.runtime = runtime
        self.engine = engine
        self.device = device
        self.output_dtype = output_dtype
        self.output_shape = tuple(engine.get_tensor_shape("features"))
        self.context = engine.create_execution_context()
        if self.context is None:
            raise RuntimeError("TensorRT could not allocate an execution context on the selected GPU.")

    def __call__(self, image):
        image = image.contiguous()
        features = torch.empty(self.output_shape, device=self.device, dtype=self.output_dtype)
        stream = torch.cuda.current_stream(self.device)
        if not (self.context.set_tensor_address("image", image.data_ptr())
                and self.context.set_tensor_address("features", features.data_ptr())
                and self.context.execute_async_v3(stream.cuda_stream)):
            raise RuntimeError("TensorRT joint backbone execution failed.")
        return features


def prepare_feature_engine(model, checkpoint, plans, patch, device, progress, check, *, precision,
                           check_only=False):
    try:
        import tensorrt as trt
        from filelock import FileLock, Timeout
        from platformdirs import user_cache_path
    except (ImportError, OSError) as exc:
        raise RuntimeError("Could not load the TensorRT 10.x runtime. Check the PINGU installation "
                           "and CUDA libraries in this environment, or select PyTorch.") from exc
    if trt.__version__.split(".")[0] != "10":
        raise RuntimeError(f"Joint TensorRT inference requires TensorRT 10.x, found {trt.__version__}.")
    output_dtype = {"fp16": trt.float16, "fp32": trt.float32}[precision]
    fingerprint = model_file_digest(checkpoint)
    props = torch.cuda.get_device_properties(device)
    identity = (1, fingerprint, plans, patch, props.name, props.major, props.minor,
                props.multi_processor_count, str(trt.__version__), str(torch.__version__), torch.version.cuda,
                platform.system(), platform.machine())
    key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    override = os.environ.get("PINGU_TRT_CACHE_DIR")
    directory = Path(override).expanduser() if override else user_cache_path("PINGU") / "tensorrt"
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = directory / f"joint-{precision}-{key}.engine"
    lock = FileLock(str(path) + ".lock")
    with torch.cuda.device(device):
        logger = trt.Logger(trt.Logger.WARNING)
        runtime = trt.Runtime(logger)
        while True:
            check()
            try:
                lock.acquire(timeout=.5)
                break
            except Timeout:
                continue
        try:
            present = path.is_file()
            engine = runtime.deserialize_cuda_engine(path.read_bytes()) if present else None
            channels = model.encoder.output_channels[0]
            status = "cached"
            if not _matches_bindings(engine, trt, patch, channels, output_dtype):
                if check_only:
                    status = "invalid" if present else "missing"
                    if progress:
                        progress({"stage": "joint_engine_check", "status": status,
                                  "device": str(device), "gpu": props.name, "path": str(path),
                                  "message": f"TensorRT {precision.upper()} cache {status} on {device}"})
                    return None
                status = "built"
                if progress:
                    progress({"stage": "joint_engine", "message": f"Building TensorRT {precision.upper()} engine for {props.name}"})
                try:
                    serialized = _build(trt, logger, model, patch, output_dtype, check)
                except ImportError as exc:
                    raise RuntimeError("Building a TensorRT engine requires ONNX. Check the PINGU installation in this environment.") from exc
                engine = runtime.deserialize_cuda_engine(serialized)
                if not _matches_bindings(engine, trt, patch, channels, output_dtype):
                    raise RuntimeError("The newly built TensorRT engine does not match the joint checkpoint bindings.")
                with NamedTemporaryFile(dir=directory, suffix=".tmp", delete=False) as tmp:
                    temporary = Path(tmp.name)
                try:
                    temporary.write_bytes(serialized)
                    temporary.replace(path)
                finally:
                    temporary.unlink(missing_ok=True)
            elif progress:
                progress({"stage": "joint_engine", "message": f"Using cached TensorRT {precision.upper()} engine for {props.name}"})
        finally:
            lock.release()
        check()
        if progress:
            progress({"stage": "joint_engine_check", "status": status, "device": str(device),
                      "gpu": props.name, "path": str(path),
                      "message": f"TensorRT {precision.upper()} ready on {device} · {props.name}"})
        return path, logger, runtime, engine, torch.float16 if output_dtype == trt.float16 else torch.float32


def load_feature_engine(model, checkpoint, plans, patch, device, progress, check, *, precision):
    _, logger, runtime, engine, dtype = prepare_feature_engine(
        model, checkpoint, plans, patch, device, progress, check, precision=precision,
    )
    return _FeatureEngine(logger, runtime, engine, device, dtype)
