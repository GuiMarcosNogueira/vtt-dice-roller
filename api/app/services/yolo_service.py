import base64
import io
import logging
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from app.config import settings
from app.errors import InvalidReadingError, NoDieDetectedError
from app.schemas.dice import DieType, RecognitionResult

logger = logging.getLogger(__name__)

# Classes padrão suportadas pelo modelo de dados de RPG
# Mapeamento do índice de classe para (DieType, value)
DICE_CLASSES: dict[int, tuple[DieType, int]] = {
    # d4 (1..4)
    0: (DieType.D4, 1),
    1: (DieType.D4, 2),
    2: (DieType.D4, 3),
    3: (DieType.D4, 4),
    # d6 (1..6)
    4: (DieType.D6, 1),
    5: (DieType.D6, 2),
    6: (DieType.D6, 3),
    7: (DieType.D6, 4),
    8: (DieType.D6, 5),
    9: (DieType.D6, 6),
    # d8 (1..8)
    10: (DieType.D8, 1),
    11: (DieType.D8, 2),
    12: (DieType.D8, 3),
    13: (DieType.D8, 4),
    14: (DieType.D8, 5),
    15: (DieType.D8, 6),
    16: (DieType.D8, 7),
    17: (DieType.D8, 8),
    # d10 (1..10)
    18: (DieType.D10, 1),
    19: (DieType.D10, 2),
    20: (DieType.D10, 3),
    21: (DieType.D10, 4),
    22: (DieType.D10, 5),
    23: (DieType.D10, 6),
    24: (DieType.D10, 7),
    25: (DieType.D10, 8),
    26: (DieType.D10, 9),
    27: (DieType.D10, 10),
    # d12 (1..12)
    28: (DieType.D12, 1),
    29: (DieType.D12, 2),
    30: (DieType.D12, 3),
    31: (DieType.D12, 4),
    32: (DieType.D12, 5),
    33: (DieType.D12, 6),
    34: (DieType.D12, 7),
    35: (DieType.D12, 8),
    36: (DieType.D12, 9),
    37: (DieType.D12, 10),
    38: (DieType.D12, 11),
    39: (DieType.D12, 12),
    # d20 (1..20)
    40: (DieType.D20, 1),
    41: (DieType.D20, 2),
    42: (DieType.D20, 3),
    43: (DieType.D20, 4),
    44: (DieType.D20, 5),
    45: (DieType.D20, 6),
    46: (DieType.D20, 7),
    47: (DieType.D20, 8),
    48: (DieType.D20, 9),
    49: (DieType.D20, 10),
    50: (DieType.D20, 11),
    51: (DieType.D20, 12),
    52: (DieType.D20, 13),
    53: (DieType.D20, 14),
    54: (DieType.D20, 15),
    55: (DieType.D20, 16),
    56: (DieType.D20, 17),
    57: (DieType.D20, 18),
    58: (DieType.D20, 19),
    59: (DieType.D20, 20),
    # d100 dezenas (0, 10..90, ou 100)
    60: (DieType.D100, 0),
    61: (DieType.D100, 10),
    62: (DieType.D100, 20),
    63: (DieType.D100, 30),
    64: (DieType.D100, 40),
    65: (DieType.D100, 50),
    66: (DieType.D100, 60),
    67: (DieType.D100, 70),
    68: (DieType.D100, 80),
    69: (DieType.D100, 90),
}


class YoloService:
    def __init__(self, model_path: str | Path | None = None):
        self.model_path = Path(model_path or settings.yolo_model_path)
        self.session: Any = None
        self._init_session()

    def _init_session(self) -> None:
        if self.model_path.exists():
            try:
                import onnxruntime as ort

                # Configuração otimizada para CPU
                opts = ort.SessionOptions()
                opts.intra_op_num_threads = 2
                self.session = ort.InferenceSession(str(self.model_path), sess_options=opts)
                logger.info("Modelo ONNX carregado com sucesso: %s", self.model_path)
            except Exception as e:
                logger.warning("Falha ao inicializar sessão ONNX (%s): %s", self.model_path, e)
                self.session = None
        else:
            logger.info("Arquivo de modelo ONNX não encontrado em %s", self.model_path)
            self.session = None

    @property
    def is_available(self) -> bool:
        return self.session is not None

    def preprocess_image(
        self, image_base64: str, target_size: tuple[int, int] = (224, 224)
    ) -> np.ndarray:
        clean = image_base64.strip()
        if clean.startswith("data:image/"):
            clean = clean.split(",", 1)[-1]
        try:
            image_bytes = base64.b64decode(clean)
            img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        except Exception as e:
            raise InvalidReadingError(f"Formato de imagem inválido: {e}") from e

        # Redimensionamento
        img = img.resize(target_size, Image.Resampling.BILINEAR)
        arr = np.array(img, dtype=np.float32) / 255.0  # [H, W, C] em [0, 1]

        # Normalização padrão ImageNet
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        arr = (arr - mean) / std

        # Transposição para formato NCHW [1, 3, H, W]
        tensor = np.transpose(arr, (2, 0, 1))[np.newaxis, ...]
        return tensor

    async def recognize_dice(
        self, image_base64: str, die_type_hint: DieType | None = None
    ) -> RecognitionResult:
        if not self.is_available:
            raise NoDieDetectedError("Modelo local não disponível ou não carregado")

        tensor = self.preprocess_image(image_base64)
        input_name = self.session.get_inputs()[0].name
        outputs = self.session.run(None, {input_name: tensor})

        # Processamento das probabilidades de saída
        raw_output = outputs[0]
        if raw_output.ndim == 2:
            logits = raw_output[0]
        else:
            logits = raw_output.flatten()

        # Softmax numérico estável
        exp_logits = np.exp(logits - np.max(logits))
        probs = exp_logits / np.sum(exp_logits)

        # Se houver hint, prioriza a melhor classe compatível com o hint
        if die_type_hint:
            valid_indices = [idx for idx, (dt, _) in DICE_CLASSES.items() if dt == die_type_hint]
            if valid_indices:
                best_idx = max(
                    valid_indices, key=lambda idx: probs[idx] if idx < len(probs) else -1
                )
                best_prob = float(probs[best_idx]) if best_idx < len(probs) else 0.0
            else:
                best_idx = int(np.argmax(probs))
                best_prob = float(probs[best_idx])
        else:
            best_idx = int(np.argmax(probs))
            best_prob = float(probs[best_idx])

        if best_idx not in DICE_CLASSES or best_prob < 0.2:
            raise NoDieDetectedError(
                f"Nenhum dado detectado pelo modelo local (confiança {best_prob:.2f})"
            )

        die_type, value = DICE_CLASSES[best_idx]
        if die_type == DieType.D10 and value == 0:
            value = 10

        return RecognitionResult(
            die_type=die_type,
            value=value,
            confidence=round(best_prob, 3),
            raw_explanation=f"Reconhecido localmente via YOLO/ONNX (classe {best_idx}) com confiança {best_prob:.1%}",
        )
