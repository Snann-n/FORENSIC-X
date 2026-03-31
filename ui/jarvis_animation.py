# ui/jarvis_animation.py
import math
from enum import Enum
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QColor, QPen, QConicalGradient
from PyQt6.QtCore import Qt, QTimer, QPointF, QRectF


class AnimationState(Enum):
    IDLE = 0
    LISTENING = 1
    THINKING = 2
    SPEAKING = 3
    TOOL_ACTIVE = 4  # When a forensic tool is running
    WAKE_WORD_LISTENING = 5 # When passively listening for a wake word


class JarvisCircle(QWidget):
    """Animated HUD-style circle that reacts to AI states."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(100, 100)

        self.angle = 0
        self.pulse = 0
        self.pulse_direction = 1
        self.current_state = AnimationState.IDLE

        # Animation parameters
        self.animation_speed_factor = 1
        self.pulse_intensity_factor = 1

        # Refresh timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(50)  # Every 50ms

    def set_state(self, state: AnimationState):
        """Changes animation intensity based on AI state."""
        if self.current_state != state:
            self.current_state = state

            if state == AnimationState.IDLE:
                self.animation_speed_factor = 1
                self.pulse_intensity_factor = 1

            elif state == AnimationState.LISTENING:
                self.animation_speed_factor = 3
                self.pulse_intensity_factor = 2

            elif state == AnimationState.THINKING:
                self.animation_speed_factor = 0.5
                self.pulse_intensity_factor = 0.5

            elif state == AnimationState.SPEAKING:
                self.animation_speed_factor = 2
                self.pulse_intensity_factor = 1.5

            elif state == AnimationState.TOOL_ACTIVE:
                self.animation_speed_factor = 2.5
                self.pulse_intensity_factor = 2.5

            elif state == AnimationState.WAKE_WORD_LISTENING:
                self.animation_speed_factor = 0.75 # Slower, subtle animation
                self.pulse_intensity_factor = 0.75 # Less intense pulse

            self.update()

    def update_animation(self):
        """Rotating animation logic."""
        self.angle = (self.angle + (2 * self.animation_speed_factor)) % 360

        self.pulse += self.pulse_direction * (0.02 * self.pulse_intensity_factor)
        if self.pulse >= 1.0 or self.pulse <= 0.0:
            self.pulse_direction *= -1

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect()
        center = rect.center()
        radius = min(rect.width(), rect.height()) // 2 - 10

        # State colors
        main_color = QColor("#ffb86b")  # Default amber

        if self.current_state == AnimationState.LISTENING:
            main_color = QColor("#4ea8de")  # Blue
        elif self.current_state == AnimationState.THINKING:
            main_color = QColor("#a0a0a0")  # Grey
        elif self.current_state == AnimationState.SPEAKING:
            main_color = QColor("#ffb86b")  # Amber (default)
        elif self.current_state == AnimationState.TOOL_ACTIVE:
            main_color = QColor("#e63946")  # Red / tool active
        elif self.current_state == AnimationState.WAKE_WORD_LISTENING:
            main_color = QColor("#1abc9c") # Teal for passive listening

        # Draw pulsing outer ring
        pulse_color = main_color
        pulse_color.setAlpha(max(0, int(100 * self.pulse)))
        painter.setPen(QPen(pulse_color, 2))
        painter.drawEllipse(center, int(radius * (1 + self.pulse * 0.1)),
                            int(radius * (1 + self.pulse * 0.1)))

        # MAIN rotating arc (fixed using QRectF + int angle)
        arc_rect = QRectF(rect.adjusted(15, 15, -15, -15))

        painter.setPen(QPen(main_color, 4))
        painter.drawArc(
            arc_rect,
            int(self.angle * 16),   # MUST be int for PyQt6
            90 * 16                 # Length of arc
        )

        # Inner glow circle
        gradient = QConicalGradient(QPointF(center), self.angle)
        gradient.setColorAt(0.0, main_color)
        gradient.setColorAt(1.0, QColor(main_color.red(), main_color.green(), main_color.blue(), 50))

        painter.setBrush(gradient)
        painter.setPen(Qt.PenStyle.NoPen)

        inner_radius = int(radius * 0.4 + (self.pulse * 4))
        painter.drawEllipse(center, inner_radius, inner_radius)
