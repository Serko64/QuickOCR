"""Image preprocessing for screenshot OCR.

Guiding idea: screenshots are *not* photos. They're noise-free, perfectly
axis-aligned, and have hard edges. The classic scan recipes (binarization,
deskewing, denoising) tend to hurt more than they help here - thresholding
in particular destroys the antialiasing that PP-OCR draws much of its
information from at small font sizes.

The one thing that measurably helps: **upscaling small text**. The recognizer
works internally with a 48 px line height; if the text is noticeably smaller,
it gets upscaled instead of guessed at low resolution.

The remaining steps only run when a measurement justifies them. Time budget
for the whole pipeline: < 30 ms for typical crops.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

import cv2
import numpy as np

log = logging.getLogger(__name__)

#: Below this measured ink band (roughly the x-height in pixels), upscaling
#: pays off. Measurement series with PP-OCRv6 small on German text:
#:
#:     ink band  | no upscale | 2x    | 3x
#:     ----------|------------|-------|-------
#:            4.0 |      0.915 | 0.941 | 0.859
#:            4.5 |      0.957 | 0.984 | 0.862
#:            5.5 |      0.989 | 1.000 | 0.943
#:            6.0 |      1.000 | 0.995 | 0.984
#:            7.0 |      0.989 | 1.000 | 1.000
#:           10.0 |      1.000 | 1.000 | 1.000
#:
#: Two things stand out: past roughly 6 px the model already reads flawlessly,
#: and more than 2x makes it *worse* - interpolation starts inventing edges
#: that aren't in the original. The pipeline therefore scales at most 2x, and
#: only for genuinely tiny text.
UPSCALE_INK_THRESHOLD = 6.0
MAX_UPSCALE = 2.0
#: Beyond this edge length upscaling no longer pays off; it only costs time.
MAX_OUTPUT_PIXELS = 4_000_000

_LOW_CONTRAST_STD = 45.0
_BLUR_VARIANCE = 120.0


@dataclass
class PreprocessReport:
    """What the pipeline did - for logging and diagnostics in the settings dialog."""

    steps: list[str] = field(default_factory=list)
    scale: float = 1.0
    duration_ms: int = 0
    estimated_text_height: float = 0.0

    @property
    def summary(self) -> str:
        return ", ".join(self.steps) if self.steps else "unchanged"


def estimate_text_height(gray: np.ndarray) -> float:
    """Rough line-height estimate from row-wise ink density.

    Measures the deviation from the background: `|gray - median|` is large
    where there's text, and near zero in empty areas. Using the median as the
    background value works for dark-on-light text *and* light-on-dark - dark
    mode screenshots are a very common case.

    The length of a contiguous "ink" band is roughly the line height. This is
    not a layout parser, just a 1D heuristic - good enough to tell "tiny" from
    "normal" apart, and fast enough to run on every crop.
    """
    if gray.size == 0 or gray.shape[0] < 2:
        return 0.0

    background = float(np.median(gray))
    profile = np.abs(gray.astype(np.float32) - background).mean(axis=1)

    peak = float(profile.max())
    if peak <= 1.0:
        return 0.0  # solid color, no text

    # Relative to the peak rather than absolute: keeps the estimate
    # independent of how contrasty the source is overall.
    active = profile > peak * 0.2

    runs: list[int] = []
    current = 0
    for flag in active:
        if flag:
            current += 1
        elif current:
            runs.append(current)
            current = 0
    if current:
        runs.append(current)

    # Isolated single-row bands (divider lines, borders) aren't text lines.
    runs = [run for run in runs if run >= 2]
    if not runs:
        return 0.0

    # Median instead of mean: a single heading shouldn't skew the estimate
    # for the body text.
    return float(np.median(runs))


def _needs_contrast_boost(gray: np.ndarray) -> bool:
    return float(gray.std()) < _LOW_CONTRAST_STD


def _is_blurry(gray: np.ndarray) -> bool:
    return float(cv2.Laplacian(gray, cv2.CV_64F).var()) < _BLUR_VARIANCE


def _upscale_factor(gray: np.ndarray, text_height: float) -> float:
    if text_height <= 0:
        # No estimate available - upscale anyway for very small crops, since
        # that's the common "short label" case.
        return MAX_UPSCALE if max(gray.shape) < 300 else 1.0

    return MAX_UPSCALE if text_height < UPSCALE_INK_THRESHOLD else 1.0


def _clamp_factor(factor: float, shape: tuple[int, ...]) -> float:
    h, w = shape[0], shape[1]
    while factor > 1.0 and (h * factor) * (w * factor) > MAX_OUTPUT_PIXELS:
        factor -= 0.5
    return max(1.0, factor)


def preprocess(image: np.ndarray, mode: str = "auto") -> tuple[np.ndarray, PreprocessReport]:
    """Prepare a crop for OCR.

    ``mode``:
      * ``off``   - pass the image through unchanged
      * ``auto``  - each step only runs when a measurement justifies it
      * ``force`` - force all steps (for diagnosing difficult sources)

    Always returns a BGR image; RapidOCR expects three channels.
    """
    report = PreprocessReport()
    if image is None or image.size == 0 or mode == "off":
        return image, report

    started = time.perf_counter()
    work = image

    if work.ndim == 3 and work.shape[2] == 4:
        work = cv2.cvtColor(work, cv2.COLOR_BGRA2BGR)
        report.steps.append("alpha removed")

    gray = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY) if work.ndim == 3 else work
    text_height = estimate_text_height(gray)
    report.estimated_text_height = text_height

    # --- 1. Upscaling: only helps tiny text, but helps a lot there ---------
    factor = MAX_UPSCALE if mode == "force" else _upscale_factor(gray, text_height)
    factor = _clamp_factor(factor, work.shape)
    if factor > 1.0:
        work = cv2.resize(
            work,
            (int(round(work.shape[1] * factor)), int(round(work.shape[0] * factor))),
            # LANCZOS4 keeps letter edges noticeably cleaner than bilinear
            # and barely costs any time at these image sizes.
            interpolation=cv2.INTER_LANCZOS4,
        )
        gray = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY) if work.ndim == 3 else work
        report.scale = factor
        report.steps.append(f"upscale x{factor:g}")

    # --- 2. Contrast: only for washed-out sources (dark mode, transparency) -
    if mode == "force" or _needs_contrast_boost(gray):
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        if work.ndim == 3:
            lab = cv2.cvtColor(work, cv2.COLOR_BGR2LAB)
            lab[:, :, 0] = clahe.apply(lab[:, :, 0])
            work = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        else:
            work = clahe.apply(work)
        gray = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY) if work.ndim == 3 else work
        report.steps.append("contrast (CLAHE)")

    # --- 3. Sharpening: only for genuinely soft images ----------------------
    if mode == "force" or _is_blurry(gray):
        blurred = cv2.GaussianBlur(work, (0, 0), sigmaX=1.0)
        work = cv2.addWeighted(work, 1.5, blurred, -0.5, 0)
        report.steps.append("unsharp mask")

    if work.ndim == 2:
        work = cv2.cvtColor(work, cv2.COLOR_GRAY2BGR)

    report.duration_ms = int((time.perf_counter() - started) * 1000)
    log.debug(
        "Preprocessing: %s (%d ms, estimated line height ~%.1f px)",
        report.summary,
        report.duration_ms,
        text_height,
    )
    return work, report
