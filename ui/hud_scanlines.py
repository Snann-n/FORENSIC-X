# ui/hud_scanlines.py
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import QTimer, Qt, QPointF
from PyQt6.QtGui import QPainter, QColor, QPen

class ScanlineOverlay(QWidget):
    """
    Animated scanline overlay. Thick sci-fi lines, moving downwards.
    Add as a child of main content area and set attribute WA_TransparentForMouseEvents.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._offset = 0
        self._timer = QTimer(self)
        self._timer.setInterval(28)  # frames — faster gives smoother motion
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self):
        self._offset += 3  # speed (pixels/frame)
        if self._offset > self.height():
            self._offset = 0
        self.update()

    def paintEvent(self, ev):
        if self.width() <= 0 or self.height() <= 0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # base dark transparent fill (optional subtle)
        # p.fillRect(self.rect(), QColor(0,0,0,20))
        line_color = QColor(0, 150, 255, 60)  # neon blue - opacity
        shadow_color = QColor(0, 100, 180, 28)
        pen = QPen(line_color)
        pen.setWidth(6)  # THICK sci-fi lines
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)

        spacing = 36  # vertical spacing between lines
        # draw multiple lines offset by self._offset
        y = -spacing + (self._offset % spacing)
        while y < self.height() + spacing:
            p.setPen(QPen(shadow_color, 10))
            p.drawLine(0, int(y)+2, self.width(), int(y)+2)  # soft shadow
            p.setPen(QPen(line_color, 6))
            p.drawLine(0, int(y), self.width(), int(y))
            y += spacing
        p.end()
