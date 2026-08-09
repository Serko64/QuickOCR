"""Registry der Modellstufen und Sprachpakete.

Uebersetzt die beiden Settings `model_tier` und `language` in einen fertigen
RapidOCR-Parametersatz. Alle Modelle sind PaddleOCR-Modelle im ONNX-Format
unter Apache 2.0 - kommerzielle Nutzung ist damit unproblematisch.

Die Laufzeiten in den Kommentaren wurden auf einem 6-Kern-Notebook (CPU, keine
GPU) an deutschem Screenshot-Text gemessen; sie sind als Groessenordnung zu
lesen, nicht als Garantie.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

log = logging.getLogger(__name__)

# rapidocr-Konstanten bewusst als String-Literale, damit dieses Modul ohne
# installiertes rapidocr importierbar (und damit testbar) bleibt.
V5 = "PP-OCRv5"
V6 = "PP-OCRv6"


@dataclass(frozen=True)
class ModelTier:
    key: str
    label: str
    description: str
    ocr_version: str
    det_model_type: str
    rec_model_type: str
    limit_side_len: int
    approx_ms: int

    @property
    def is_v6(self) -> bool:
        return self.ocr_version == V6


@dataclass(frozen=True)
class LanguagePack:
    key: str
    label: str
    #: Sprachcode fuer PP-OCRv6 (ein multilinguales Modell); None = nicht unterstuetzt
    v6_lang: str | None
    #: Sprachcodes fuer PP-OCRv5 (separate Recognizer pro Schriftsystem)
    v5_det_lang: str
    v5_rec_lang: str
    #: PP-OCRv6 tiny kann kein Japanisch - dann Stufe hochstufen statt scheitern
    v6_needs_small: bool = False


MODEL_TIERS: dict[str, ModelTier] = {
    "fast": ModelTier(
        key="fast",
        label="Schnell",
        description="PP-OCRv6 tiny - fuer klare, grosse Schrift. ~0,5 s",
        ocr_version=V6,
        det_model_type="tiny",
        rec_model_type="tiny",
        limit_side_len=736,
        approx_ms=500,
    ),
    "balanced": ModelTier(
        key="balanced",
        label="Ausgewogen (empfohlen)",
        description="PP-OCRv6 small - bestes Verhaeltnis aus Tempo und Genauigkeit. ~1,5 s",
        ocr_version=V6,
        det_model_type="small",
        rec_model_type="small",
        limit_side_len=960,
        approx_ms=1500,
    ),
    "accurate": ModelTier(
        key="accurate",
        label="Genau (langsam)",
        description=(
            "PP-OCRv5 server-Detektion - hoechster Recall bei dichtem oder "
            "unsauberem Text, dafuer deutlich langsamer. ~8-10 s"
        ),
        ocr_version=V5,
        det_model_type="server",
        rec_model_type="mobile",
        limit_side_len=1280,
        approx_ms=9000,
    ),
}

DEFAULT_TIER = "balanced"

LANGUAGE_PACKS: dict[str, LanguagePack] = {
    "latin": LanguagePack(
        key="latin",
        label="Deutsch / Englisch / Latein",
        v6_lang="de",
        v5_det_lang="ch",
        v5_rec_lang="latin",
    ),
    "english": LanguagePack(
        key="english",
        label="Englisch",
        v6_lang="en",
        v5_det_lang="ch",
        v5_rec_lang="en",
    ),
    "chinese": LanguagePack(
        key="chinese",
        label="Chinesisch + Englisch",
        v6_lang="ch",
        v5_det_lang="ch",
        v5_rec_lang="ch",
    ),
    "japanese": LanguagePack(
        key="japanese",
        label="Japanisch",
        v6_lang="japan",
        v5_det_lang="ch",
        v5_rec_lang="japan",
        v6_needs_small=True,
    ),
    "korean": LanguagePack(
        key="korean",
        label="Koreanisch",
        v6_lang=None,  # PP-OCRv6 kennt kein Koreanisch -> automatisch PP-OCRv5
        v5_det_lang="ch",
        v5_rec_lang="korean",
    ),
    "cyrillic": LanguagePack(
        key="cyrillic",
        label="Kyrillisch",
        v6_lang=None,
        v5_det_lang="ch",
        v5_rec_lang="cyrillic",
    ),
}

DEFAULT_LANGUAGE = "latin"


def _enums():
    """rapidocr-Enums erst bei Bedarf importieren.

    Damit bleibt dieses Modul (und alles, was nur die Registry braucht) ohne
    installiertes rapidocr importierbar und testbar.
    """
    from rapidocr import EngineType, ModelType, OCRVersion

    return EngineType, OCRVersion, ModelType


@dataclass(frozen=True)
class ResolvedModel:
    """Konkrete Modellwahl nach Aufloesung aller Kompatibilitaets-Constraints."""

    tier: ModelTier
    language: LanguagePack
    det_lang: str
    rec_lang: str
    det_model_type: str
    rec_model_type: str
    ocr_version: str
    limit_side_len: int
    notes: list[str] = field(default_factory=list)

    def to_rapidocr_params(self, *, use_cls: bool, threads: int) -> dict[str, Any]:
        """Parametersatz fuer `RapidOCR(params=...)`.

        Engine, Version und Modellgroesse muessen als Enum-Instanzen kommen -
        rapidocr lehnt gleichlautende Strings ausdruecklich ab. Die Sprache ist
        die Ausnahme: dort sind freie Strings wie ``"de"`` erlaubt und noetig,
        weil PP-OCRv6 mehr Sprachen kennt, als es Enum-Mitglieder gibt.

        ``Det.limit_type`` MUSS explizit auf ``"max"`` gesetzt werden.
        RapidOCRs Standard ist ``"min"`` - dabei ist `limit_side_len` eine
        *Mindest*-Kantenlaenge, auf die kleinere Bilder aktiv HOCHskaliert
        werden. Fuer QuickOCR ist der haeufigste Fall aber ein kleiner
        Screenshot-Ausschnitt (z.B. 300x66 px); ohne "max" wird der auf 960 px
        Mindestkante hochgezogen, bevor die Detektion ueberhaupt laeuft - das
        hat in einer Messung eine einzelne Zeile in vier Fragmente zerlegt und
        die Erkennung von ~200 ms auf ueber 3000 ms verlangsamt. Mit "max"
        wirkt `limit_side_len` wie beabsichtigt als Obergrenze: kleine
        Ausschnitte bleiben unangetastet, nur ungewoehnlich grosse werden vor
        der Detektion begrenzt.
        """
        engine, version, model_type = _enums()
        return {
            "Global.log_level": "error",
            "Global.use_det": True,
            "Global.use_cls": use_cls,
            "Global.use_rec": True,
            "EngineConfig.onnxruntime.intra_op_num_threads": threads,
            "Det.engine_type": engine.ONNXRUNTIME,
            "Det.ocr_version": version(self.ocr_version),
            "Det.lang_type": self.det_lang,
            "Det.model_type": model_type(self.det_model_type),
            "Det.limit_type": "max",
            "Det.limit_side_len": self.limit_side_len,
            "Rec.engine_type": engine.ONNXRUNTIME,
            "Rec.ocr_version": version(self.ocr_version),
            "Rec.lang_type": self.rec_lang,
            "Rec.model_type": model_type(self.rec_model_type),
        }

    @property
    def cache_tokens(self) -> list[str]:
        """Teilstrings, an denen sich bereits geladene Modelldateien erkennen lassen."""
        return [
            f"{self.ocr_version}_det_{self.det_model_type}",
            f"{self.ocr_version}_rec_{self.rec_model_type}",
        ]


def resolve(tier_key: str, language_key: str) -> ResolvedModel:
    """Kombiniert Stufe und Sprache und repariert unmoegliche Kombinationen.

    PP-OCRv6 ist ein einziges multilinguales Modell, deckt aber z.B. kein
    Koreanisch oder Kyrillisch ab; PP-OCRv5 hat dafuer je Schriftsystem einen
    eigenen Recognizer. Statt hier zu scheitern wird auf die passende Variante
    ausgewichen und das in `notes` vermerkt, damit die UI es erklaeren kann.
    """
    tier = MODEL_TIERS.get(tier_key) or MODEL_TIERS[DEFAULT_TIER]
    language = LANGUAGE_PACKS.get(language_key) or LANGUAGE_PACKS[DEFAULT_LANGUAGE]
    notes: list[str] = []

    ocr_version = tier.ocr_version
    det_type = tier.det_model_type
    rec_type = tier.rec_model_type

    if ocr_version == V6 and language.v6_lang is None:
        ocr_version = V5
        det_type, rec_type = "mobile", "mobile"
        notes.append(
            f"{language.label} wird von PP-OCRv6 nicht unterstuetzt - "
            f"es wird PP-OCRv5 verwendet."
        )
    elif ocr_version == V6 and language.v6_needs_small and det_type == "tiny":
        det_type = rec_type = "small"
        notes.append(
            f"{language.label} braucht mindestens die Stufe 'small' - "
            f"die Modellgroesse wurde angehoben."
        )

    if ocr_version == V6:
        det_lang = rec_lang = language.v6_lang or "de"
    else:
        det_lang = language.v5_det_lang
        rec_lang = language.v5_rec_lang

    for note in notes:
        log.info("Modellaufloesung: %s", note)

    return ResolvedModel(
        tier=tier,
        language=language,
        det_lang=det_lang,
        rec_lang=rec_lang,
        det_model_type=det_type,
        rec_model_type=rec_type,
        ocr_version=ocr_version,
        limit_side_len=tier.limit_side_len,
        notes=notes,
    )
