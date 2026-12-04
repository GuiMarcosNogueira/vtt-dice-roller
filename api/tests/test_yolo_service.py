import base64
import io
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from PIL import Image

from app.errors import InvalidReadingError, NoDieDetectedError
from app.schemas.dice import DieType
from app.services.yolo_service import DICE_CLASSES, YoloService


def create_dummy_base64_image(color=(255, 0, 0), size=(64, 64)) -> str:
    img = Image.new("RGB", size, color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def test_yolo_service_not_available_when_file_missing():
    service = YoloService(model_path="non_existent_model.onnx")
    assert service.is_available is False


def test_yolo_service_init_handles_load_error(tmp_path, monkeypatch):
    fake_model = tmp_path / "corrupted.onnx"
    fake_model.write_bytes(b"invalid onnx content")

    service = YoloService(model_path=fake_model)
    assert service.is_available is False


def test_yolo_service_init_successful_session(tmp_path):
    model_file = tmp_path / "valid.onnx"
    model_file.write_bytes(b"mock onnx bytes")

    with patch("onnxruntime.InferenceSession") as mock_session_cls:
        mock_session_cls.return_value = MagicMock()
        service = YoloService(model_path=model_file)
        assert service.is_available is True


def test_preprocess_image_valid_base64():
    service = YoloService(model_path="non_existent.onnx")
    b64 = create_dummy_base64_image()
    tensor = service.preprocess_image(f"data:image/jpeg;base64,{b64}")

    assert tensor.shape == (1, 3, 224, 224)
    assert tensor.dtype == np.float32


def test_preprocess_image_invalid_base64():
    service = YoloService(model_path="non_existent.onnx")
    with pytest.raises(InvalidReadingError):
        service.preprocess_image("not_a_valid_base64_string")


@pytest.mark.anyio
async def test_recognize_dice_raises_when_not_available():
    service = YoloService(model_path="non_existent.onnx")
    b64 = create_dummy_base64_image()
    with pytest.raises(NoDieDetectedError):
        await service.recognize_dice(b64)


@pytest.mark.anyio
async def test_recognize_dice_successful_inference():
    service = YoloService(model_path="non_existent.onnx")
    b64 = create_dummy_base64_image()

    # Cria mock de sessão ONNX
    mock_session = MagicMock()
    mock_input = MagicMock()
    mock_input.name = "images"
    mock_session.get_inputs.return_value = [mock_input]

    # Classe 59 corresponde a d20 com valor 20 em DICE_CLASSES
    # Simulamos logits onde o índice 59 tem valor alto
    logits = np.zeros((1, len(DICE_CLASSES)), dtype=np.float32)
    logits[0, 59] = 10.0  # alta probabilidade para d20 = 20
    mock_session.run.return_value = [logits]

    service.session = mock_session

    result = await service.recognize_dice(b64)
    assert result.die_type == DieType.D20
    assert result.value == 20
    assert result.confidence > 0.9
    assert "YOLO/ONNX" in (result.raw_explanation or "")


@pytest.mark.anyio
async def test_recognize_dice_normalizes_d10_zero_to_ten():
    service = YoloService(model_path="non_existent.onnx")
    b64 = create_dummy_base64_image()

    mock_session = MagicMock()
    mock_input = MagicMock()
    mock_input.name = "images"
    mock_session.get_inputs.return_value = [mock_input]

    # Simula d10 com valor 10 (ou face 0 mapeada)
    # Em DICE_CLASSES: 27 é (DieType.D10, 10)
    logits = np.zeros(len(DICE_CLASSES), dtype=np.float32)
    logits[27] = 8.0
    mock_session.run.return_value = [logits]

    service.session = mock_session

    result = await service.recognize_dice(b64)
    assert result.die_type == DieType.D10
    assert result.value == 10


@pytest.mark.anyio
async def test_recognize_dice_with_die_type_hint():
    service = YoloService(model_path="non_existent.onnx")
    b64 = create_dummy_base64_image()

    mock_session = MagicMock()
    mock_input = MagicMock()
    mock_input.name = "images"
    mock_session.get_inputs.return_value = [mock_input]

    # Logits com d6 (índice 4) alto e d20 (índice 40) médio
    logits = np.zeros((1, len(DICE_CLASSES)), dtype=np.float32)
    logits[0, 4] = 5.0   # d6=1
    logits[0, 45] = 4.0  # d20=6
    mock_session.run.return_value = [logits]

    service.session = mock_session

    # Com hint para d20, deve selecionar a melhor classe de d20
    result = await service.recognize_dice(b64, die_type_hint=DieType.D20)
    assert result.die_type == DieType.D20
    assert result.value == 6


@pytest.mark.anyio
async def test_recognize_dice_low_confidence_raises_no_die_detected():
    service = YoloService(model_path="non_existent.onnx")
    b64 = create_dummy_base64_image()

    mock_session = MagicMock()
    mock_input = MagicMock()
    mock_input.name = "images"
    mock_session.get_inputs.return_value = [mock_input]

    # Todas as probabilidades praticamente iguais (~1/70 = 0.014 < 0.2)
    logits = np.zeros((1, len(DICE_CLASSES)), dtype=np.float32)
    mock_session.run.return_value = [logits]

    service.session = mock_session

    with pytest.raises(NoDieDetectedError):
        await service.recognize_dice(b64)
