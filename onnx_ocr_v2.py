from __future__ import annotations

from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
REC_MODEL_PATH = ROOT / ".ocr" / "models" / "languages" / "greek" / "rec.onnx"
REC_KEYS_PATH = ROOT / ".ocr" / "models" / "languages" / "greek" / "dict.txt"

_ENGINE_CACHE: dict[bool, Any] = {}


class OnnxOcrError(RuntimeError):
    pass


def onnx_provider_status() -> dict[str, Any]:
    model_found = REC_MODEL_PATH.is_file() and REC_KEYS_PATH.is_file()
    try:
        import onnxruntime as ort
    except ImportError:
        return {
            "available": False,
            "model_found": model_found,
            "directml": False,
            "providers": [],
        }

    providers = ort.get_available_providers()
    return {
        "available": model_found,
        "model_found": model_found,
        "directml": "DmlExecutionProvider" in providers,
        "providers": providers,
    }


def _providers(ort: Any, prefer_gpu: bool) -> list[tuple[str, dict[str, Any]]]:
    if prefer_gpu and "DmlExecutionProvider" in ort.get_available_providers():
        return [("DmlExecutionProvider", {}), ("CPUExecutionProvider", {})]
    return [
        (
            "CPUExecutionProvider",
            {"arena_extend_strategy": "kSameAsRequested"},
        )
    ]


def _get_engine(prefer_gpu: bool) -> Any:
    if prefer_gpu in _ENGINE_CACHE:
        return _ENGINE_CACHE[prefer_gpu]
    if not REC_MODEL_PATH.is_file() or not REC_KEYS_PATH.is_file():
        raise OnnxOcrError(
            "Greek ONNX models are missing. Run download_ocr_models.py first."
        )

    try:
        import onnxruntime as ort
        import rapidocr_onnxruntime.rapid_ocr_api as rapid_ocr_api
        import rapidocr_onnxruntime.utils as rapid_utils
    except ImportError as exc:
        raise OnnxOcrError(
            "ONNX OCR requires rapidocr-onnxruntime and onnxruntime-directml."
        ) from exc

    providers = _providers(ort, prefer_gpu)
    original_session = rapid_utils.OrtInferSession

    class ProviderOrtInferSession(original_session):  # type: ignore[misc, valid-type]
        def __init__(self, config: dict[str, Any]) -> None:
            configured_providers = config.get("providers")
            if not configured_providers:
                super().__init__(config)
                return

            session_options = ort.SessionOptions()
            session_options.log_severity_level = 4
            session_options.enable_cpu_mem_arena = False
            session_options.graph_optimization_level = (
                ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            )
            self._verify_model(config["model_path"])
            self.session = ort.InferenceSession(
                config["model_path"],
                sess_options=session_options,
                providers=configured_providers,
            )

    original_read_yaml = rapid_ocr_api.read_yaml

    def greek_read_yaml(path: str) -> dict[str, Any]:
        config = original_read_yaml(path)
        config["Rec"]["model_path"] = str(REC_MODEL_PATH)
        config["Rec"]["keys_path"] = str(REC_KEYS_PATH)
        config["Global"]["use_angle_cls"] = False
        config["Det"]["providers"] = providers
        config["Rec"]["providers"] = providers
        return config

    # RapidOCR 1.2.3 does not expose keys_path or execution providers as
    # constructor arguments, so configure its internal session factory here.
    rapid_utils.OrtInferSession = ProviderOrtInferSession  # type: ignore[assignment]
    rapid_ocr_api.read_yaml = greek_read_yaml  # type: ignore[assignment]
    try:
        engine = rapid_ocr_api.RapidOCR()
    except Exception as exc:
        raise OnnxOcrError(f"Could not initialize RapidOCR: {exc}") from exc
    finally:
        rapid_ocr_api.read_yaml = original_read_yaml  # type: ignore[assignment]
        rapid_utils.OrtInferSession = original_session  # type: ignore[assignment]

    _ENGINE_CACHE[prefer_gpu] = engine
    return engine


def _ocr_with_engine(data: bytes, engine: Any, dpi: int = 150) -> list[str]:
    try:
        import pymupdf  # type: ignore[import-not-found]
    except ImportError as exc:
        raise OnnxOcrError("ONNX OCR requires pymupdf for page rendering.") from exc

    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise OnnxOcrError(f"Could not open PDF for OCR: {exc}") from exc

    texts: list[str] = []
    try:
        for page in document:
            # Configurable DPI for speed on older laptops
            pixmap = page.get_pixmap(
                dpi=dpi, colorspace=pymupdf.csRGB, alpha=False
            )
            result, _ = engine(pixmap.tobytes("png"))
            if result:
                texts.append("\n".join(str(item[1]) for item in result))
            else:
                texts.append("")
    except Exception as exc:
        raise OnnxOcrError(f"ONNX OCR failed: {exc}") from exc
    finally:
        document.close()

    return texts


def onnx_ocr_pdf_bytes(data: bytes, prefer_gpu: bool = True, dpi: int = 150) -> list[str]:
    try:
        engine = _get_engine(prefer_gpu)
        return _ocr_with_engine(data, engine, dpi=dpi)
    except OnnxOcrError:
        if not prefer_gpu:
            raise

    # A DirectML failure should not prevent CPU ONNX or the Tesseract fallback.
    engine = _get_engine(False)
    return _ocr_with_engine(data, engine, dpi=dpi)
