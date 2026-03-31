# ui/hud_hexgrid.py
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QPainter

import os

class HoloGridWidget(QWidget):
    """
    Paints the holo grid SVG/PNG as background with a slow pulse animation.
    """
    def __init__(self, parent=None, asset_path="assets/hud/holo_grid.svg"):
        super().__init__(parent)
        self.asset_path = asset_path
        self._pix = None
        if os.path.exists(self.asset_path):
            self._pix = QPixmap(self.asset_path)
        self._alpha = 0.12
        self._dir = 1
        self._timer = QTimer(self)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._pulse)
        self._timer.start()
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def _pulse(self):
        # slow breathing
        if self._dir > 0:
            self._alpha += 0.005
            if self._alpha >= 0.18:
                self._dir = -1
        else:
            self._alpha -= 0.005
            if self._alpha <= 0.10:
                self._dir = 1
        self.update()

    def paintEvent(self, ev):
        if not self._pix or self._pix.isNull():
            return
        p = QPainter(self)
        p.setOpacity(self._alpha)
        scaled = self._pix.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
        # center draw
        dx = (self.width() - scaled.width()) // 2
        dy = (self.height() - scaled.height()) // 2
        p.drawPixmap(dx, dy, scaled)
        p.end()
