"""Conversion between numpy images (BGR) and Qt images."""

from __future__ import annotations

import cv2
import numpy as np
from PySide6.QtGui import QImage, QPixmap


def bgr_to_qimage(image: np.ndarray) -> QImage:
    """Copy a BGR array into a QImage.

    The copy is deliberate: otherwise the QImage wouldn't outlive the numpy
    array, whose memory it would only be referencing.
    """
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    rgb = np.ascontiguousarray(rgb)
    height, width, _ = rgb.shape
    qimage = QImage(rgb.data, width, height, width * 3, QImage.Format.Format_RGB888)
    return qimage.copy()


def bgr_to_qpixmap(image: np.ndarray, device_pixel_ratio: float = 1.0) -> QPixmap:
    """BGR array as a QPixmap, correctly tagged for HiDPI.

    With devicePixelRatio set, Qt draws the image in logical coordinates
    exactly where it was captured - without the manual conversion that would
    otherwise be needed per monitor.
    """
    pixmap = QPixmap.fromImage(bgr_to_qimage(image))
    if device_pixel_ratio > 0:
        pixmap.setDevicePixelRatio(device_pixel_ratio)
    return pixmap
