# ui/splash.py
import os
from PyQt6.QtWidgets import QSplashScreen, QGraphicsOpacityEffect
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QPixmap

class SplashWindow(QSplashScreen):
    """A full-screen, fading, animated splash screen."""
    def __init__(self, frames_dir: str, duration_ms: int = 2000, parent=None):
        pixmap = QPixmap(800, 450)
        pixmap.fill(Qt.GlobalColor.black)
        
        super().__init__(pixmap, Qt.WindowType.FramelessWindowHint)

        self.frames = self.load_frames(frames_dir)
        if not self.frames:
            # If no frames, use the first one if it exists or a black pixmap
            first_frame_path = os.path.join(frames_dir, "progress-0.png")
            if os.path.exists(first_frame_path):
                self.frames = [QPixmap(first_frame_path)]
            else:
                self.frames = [pixmap]
        
        self.duration_ms = duration_ms
        self.frame_interval = duration_ms / len(self.frames) if self.frames else 50
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.next_frame)
        self.current_frame = 0
        
        # Set up opacity effect for fading
        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity_effect)
        self.opacity_animation = QPropertyAnimation(self.opacity_effect, b"opacity")

    def load_frames(self, frames_dir: str):
        """Loads all .png frames from the directory, sorted numerically."""
        frames = []
        if os.path.isdir(frames_dir):
            for i in range(90):
                frame_path = os.path.join(frames_dir, f"progress-{i}.png")
                if os.path.exists(frame_path):
                    frames.append(QPixmap(frame_path))
        return frames

    def start_animation(self):
        """Starts the splash screen animation with fading."""
        self.showFullScreen()
        
        # Fade in
        self.opacity_animation.setDuration(500)
        self.opacity_animation.setStartValue(0.0)
        self.opacity_animation.setEndValue(1.0)
        self.opacity_animation.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self.opacity_animation.start()

        # Start frame animation after fade-in
        QTimer.singleShot(500, self.start_frame_animation)

    def start_frame_animation(self):
        if self.frames:
            self.setPixmap(self.frames[0])
            self.timer.start(int(self.frame_interval))

    def next_frame(self):
        """Displays the next frame in the animation."""
        if self.current_frame < len(self.frames) - 1:
            self.current_frame += 1
            self.setPixmap(self.frames[self.current_frame])
        else:
            self.timer.stop()
            self.fade_out()

    def fade_out(self):
        """Fades out the splash screen and then closes it."""
        self.opacity_animation.setDuration(500)
        self.opacity_animation.setStartValue(1.0)
        self.opacity_animation.setEndValue(0.0)
        self.opacity_animation.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self.opacity_animation.finished.connect(self.close)
        self.opacity_animation.start()
