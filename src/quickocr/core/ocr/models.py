"""Registry of model tiers and language packs.

Translates the two `model_tier` and `language` settings into a ready-to-use
RapidOCR parameter set. All models are PaddleOCR models in ONNX format under
Apache 2.0 - commercial use is not a concern.

The timings in the comments were measured on a 6-core notebook (CPU only, no
GPU) on German screenshot text; treat them as an order of magnitude, not a
guarantee.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from PySide6.QtCore import QCoreApplication, QT_TRANSLATE_NOOP

log = logging.getLogger(__name__)

# Context names ("ModelTier", "LanguagePack", "ModelRegistry") are deliberately
# repeated as literals below instead of living in a single constant:
# `pyside6-lupdate` extracts translations by scanning the source code for text
# patterns, not by executing it - both `QT_TRANSLATE_NOOP(...)` and
# `QCoreApplication.translate(...)` need the context to be a literal directly
# in the call; a variable is not recognized.


def tr_tier_label(tier: "ModelTier") -> str:
    return QCoreApplication.translate("ModelTier", tier.label)


def tr_tier_description(tier: "ModelTier") -> str:
    return QCoreApplication.translate("ModelTier", tier.description)


def tr_language_label(pack: "LanguagePack") -> str:
    return QCoreApplication.translate("LanguagePack", pack.label)

# rapidocr constants deliberately kept as string literals, so this module
# stays importable (and thus testable) without rapidocr installed.
V5 = "PP-OCRv5"
V6 = "PP-OCRv6"


@dataclass(frozen=True)
class ModelTier:
    """`label`/`description` are German source text, NOT a finished translation.

    This registry is evaluated once at module import time - long before a
    `QTranslator` can be loaded. Wrapping `label`/`description` directly in
    `tr()` here would freeze the translation for the app's entire runtime at
    whatever language state existed *before* the translator was loaded.
    `QT_TRANSLATE_NOOP` instead only marks the strings for extraction by
    `lupdate` (returning them unchanged); the actual translation happens at
    display time via `tr_tier_label()`/`tr_tier_description()`.
    """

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
    """`label` is German source text - see the note on `ModelTier`."""

    key: str
    label: str
    #: Language code for PP-OCRv6 (a single multilingual model); None = not supported
    v6_lang: str | None
    #: Language codes for PP-OCRv5 (separate recognizer per script)
    v5_det_lang: str
    v5_rec_lang: str
    #: PP-OCRv6 tiny can't do Japanese - bump the tier instead of failing
    v6_needs_small: bool = False


MODEL_TIERS: dict[str, ModelTier] = {
    "fast": ModelTier(
        key="fast",
        label=QT_TRANSLATE_NOOP("ModelTier", "Schnell"),
        description=QT_TRANSLATE_NOOP(
            "ModelTier", "PP-OCRv6 tiny - fuer klare, grosse Schrift. ~0,5 s"
        ),
        ocr_version=V6,
        det_model_type="tiny",
        rec_model_type="tiny",
        limit_side_len=736,
        approx_ms=500,
    ),
    "balanced": ModelTier(
        key="balanced",
        label=QT_TRANSLATE_NOOP("ModelTier", "Ausgewogen (empfohlen)"),
        description=QT_TRANSLATE_NOOP(
            "ModelTier",
            "PP-OCRv6 small - bestes Verhaeltnis aus Tempo und Genauigkeit. ~1,5 s",
        ),
        ocr_version=V6,
        det_model_type="small",
        rec_model_type="small",
        limit_side_len=960,
        approx_ms=1500,
    ),
    "accurate": ModelTier(
        key="accurate",
        label=QT_TRANSLATE_NOOP("ModelTier", "Genau (langsam)"),
        description=QT_TRANSLATE_NOOP(
            "ModelTier",
            "PP-OCRv5 server-Detektion - hoechster Recall bei dichtem oder "
            "unsauberem Text, dafuer deutlich langsamer. ~8-10 s",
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
        label=QT_TRANSLATE_NOOP("LanguagePack", "Deutsch / Englisch / Latein"),
        v6_lang="de",
        v5_det_lang="ch",
        v5_rec_lang="latin",
    ),
    "english": LanguagePack(
        key="english",
        label=QT_TRANSLATE_NOOP("LanguagePack", "Englisch"),
        v6_lang="en",
        v5_det_lang="ch",
        v5_rec_lang="en",
    ),
    "chinese": LanguagePack(
        key="chinese",
        label=QT_TRANSLATE_NOOP("LanguagePack", "Chinesisch + Englisch"),
        v6_lang="ch",
        v5_det_lang="ch",
        v5_rec_lang="ch",
    ),
    "japanese": LanguagePack(
        key="japanese",
        label=QT_TRANSLATE_NOOP("LanguagePack", "Japanisch"),
        v6_lang="japan",
        v5_det_lang="ch",
        v5_rec_lang="japan",
        v6_needs_small=True,
    ),
    "korean": LanguagePack(
        key="korean",
        label=QT_TRANSLATE_NOOP("LanguagePack", "Koreanisch"),
        v6_lang=None,  # PP-OCRv6 doesn't know Korean -> automatically falls back to PP-OCRv5
        v5_det_lang="ch",
        v5_rec_lang="korean",
    ),
    "cyrillic": LanguagePack(
        key="cyrillic",
        label=QT_TRANSLATE_NOOP("LanguagePack", "Kyrillisch"),
        v6_lang=None,
        v5_det_lang="ch",
        v5_rec_lang="cyrillic",
    ),
}

DEFAULT_LANGUAGE = "latin"


def _enums():
    """Import rapidocr's enums lazily.

    Keeps this module (and anything that only needs the registry) importable
    and testable without rapidocr installed.
    """
    from rapidocr import EngineType, ModelType, OCRVersion

    return EngineType, OCRVersion, ModelType


@dataclass(frozen=True)
class ResolvedModel:
    """Concrete model choice after resolving all compatibility constraints."""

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
        """Parameter set for `RapidOCR(params=...)`.

        Engine, version, and model size must be passed as enum instances -
        rapidocr explicitly rejects equivalent strings. Language is the
        exception: free-form strings like ``"de"`` are allowed and needed,
        because PP-OCRv6 supports more languages than it has enum members.

        ``Det.limit_type`` MUST be set explicitly to ``"max"``. RapidOCR's
        default is ``"min"`` - there, `limit_side_len` is a *minimum* edge
        length that smaller images get actively upscaled to. QuickOCR's most
        common case, though, is a small screenshot crop (e.g. 300x66 px);
        without "max" it gets pulled up to a 960 px minimum edge before
        detection even runs - in one measurement this split a single line
        into four fragments and slowed recognition from ~200 ms to over
        3000 ms. With "max", `limit_side_len` acts as intended - an upper
        bound: small crops are left alone, only unusually large ones get
        capped before detection.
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
        """Substrings that identify already-downloaded model files."""
        return [
            f"{self.ocr_version}_det_{self.det_model_type}",
            f"{self.ocr_version}_rec_{self.rec_model_type}",
        ]


def resolve(tier_key: str, language_key: str) -> ResolvedModel:
    """Combines tier and language and fixes impossible combinations.

    PP-OCRv6 is a single multilingual model but doesn't cover, say, Korean or
    Cyrillic; PP-OCRv5 has a separate recognizer per script instead. Rather
    than failing here, we fall back to the matching variant and record that
    in `notes` so the UI can explain it.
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
            QCoreApplication.translate(
                "ModelRegistry",
                "{0} wird von PP-OCRv6 nicht unterstuetzt - es wird PP-OCRv5 verwendet.",
            ).format(tr_language_label(language))
        )
    elif ocr_version == V6 and language.v6_needs_small and det_type == "tiny":
        det_type = rec_type = "small"
        notes.append(
            QCoreApplication.translate(
                "ModelRegistry",
                "{0} braucht mindestens die Stufe 'small' - die Modellgroesse wurde angehoben.",
            ).format(tr_language_label(language))
        )

    if ocr_version == V6:
        det_lang = rec_lang = language.v6_lang or "de"
    else:
        det_lang = language.v5_det_lang
        rec_lang = language.v5_rec_lang

    for note in notes:
        log.info("Model resolution: %s", note)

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
