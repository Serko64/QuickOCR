"""Konvertierung zwischen numpy-Bildern (BGR) und Qt-Bildern."""

from __future__ import annotations

import cv2
import numpy as np
from PySide6.QtGui import QImage, QPixmap


def bgr_to_qimage(image: np.ndarray) -> QImage:
    """BGR-Array in ein QImage kopieren.

    Die Kopie ist Absicht: das QImage ueberlebt sonst das numpy-Array nicht,
    dessen Speicher es nur referenzieren wuerde.
    """
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    rgb = np.ascontiguousarray(rgb)
    height, width, _ = rgb.shape
    qimage = QImage(rgb.data, width, height, width * 3, QImage.Format.Format_RGB888)
    return qimage.copy()


def bgr_to_qpixmap(image: np.ndarray, device_pixel_ratio: float = 1.0) -> QPixmap:
    """BGR-Array als QPixmap, korrekt fuer HiDPI ausgezeichnet.

    Mit gesetztem devicePixelRatio zeichnet Qt das Bild in logischen
    Koordinaten an genau der Stelle, an der es aufgenommen wurde - ohne das
    manuelle Umrechnen, das sonst pro Monitor noetig waere.
    """
    pixmap = QPixmap.fromImage(bgr_to_qimage(image))
    if device_pixel_ratio > 0:
        pixmap.setDevicePixelRatio(device_pixel_ratio)
    return pixmap
