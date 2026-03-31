from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QFrame, QLabel, QHBoxLayout, QSizePolicy, QGridLayout
from PyQt6.QtCore import Qt, QPropertyAnimation, QParallelAnimationGroup, QRect, QEasingCurve
from PyQt6.QtGui import QIcon, QFont

class CollapsibleSection(QWidget):
    def __init__(self, title="", parent=None):
        super().__init__(parent)
        self.toggle_button = QPushButton(title)
        self.toggle_button.setStyleSheet("""
            QPushButton {
                background-color: #0d1b2a;
                border: 1px solid #134074;
                color: #b8d7ff;
                text-align: left;
                padding: 8px 10px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #11294d;
            }
        """)
        self.toggle_button.setCheckable(True)
        self.toggle_button.setChecked(True) # Start expanded
        self.toggle_button.setIcon(QIcon("assets/icons/arrow_down.svg")) # Placeholder
        self.toggle_button.setIconSize(self.toggle_button.sizeHint() * 0.7) # Adjust icon size
        self.toggle_button.clicked.connect(self.toggle_collapsed)

        self.content_area = QFrame()
        self.content_area.setStyleSheet("background-color: #050E17; border: 1px solid #0f3d73; border-top: none;")
        self.content_layout = QGridLayout(self.content_area)
        self.content_layout.setContentsMargins(5, 5, 5, 5)
        self.content_layout.setSpacing(5)
        # self.content_area.setMaximumHeight(0) # Will be set by toggle_collapsed
        # self.content_area.setMinimumHeight(0) # Will be set by toggle_collapsed
        self.content_area.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.content_area.layout().setAlignment(Qt.AlignmentFlag.AlignTop)


        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addWidget(self.toggle_button)
        main_layout.addWidget(self.content_area)

        self.animation = QPropertyAnimation(self.content_area, b"maximumHeight")
        self.animation.setDuration(200)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        
        # Immediately expand the section
        self.toggle_collapsed()

    def add_widget(self, widget):
        if self.content_layout.count() == 0:
            self.content_layout.addWidget(widget, 0, 0)
        else:
            row = self.content_layout.count() // 2 # 2 columns per row
            col = self.content_layout.count() % 2
            self.content_layout.addWidget(widget, row, col)

    def toggle_collapsed(self):
        checked = self.toggle_button.isChecked()
        self.toggle_button.setIcon(QIcon("assets/icons/arrow_down.svg") if checked else QIcon("assets/icons/arrow_right.svg"))
        if checked:
            # Expand
            self.content_area.setMaximumHeight(self.content_area.sizeHint().height())
            self.animation.setStartValue(0)
            self.animation.setEndValue(self.content_area.sizeHint().height())
            self.animation.start()
        else:
            # Collapse
            self.animation.setStartValue(self.content_area.height())
            self.animation.setEndValue(0)
            self.animation.start()

    def set_content_layout(self, layout):
        # Remove existing layout if any
        if self.content_area.layout():
            QWidget().setLayout(self.content_area.layout()) # Destroys the old layout
        self.content_layout = layout
        self.content_area.setLayout(self.content_layout)

if __name__ == '__main__':
    from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QPushButton
    import sys

    app = QApplication(sys.argv)
    
    # Minimal styling for demonstration
    app.setStyleSheet("""
        QMainWindow { background-color: #191C20; }
        QLabel { color: white; }
        QPushButton { color: white; background-color: #333; border: 1px solid #555; padding: 5px; }
        QPushButton:checked { background-color: #555; }
        CollapsibleSection { border: none; }
    """)

    main_window = QMainWindow()
    central_widget = QWidget()
    main_window.setCentralWidget(central_widget)
    main_layout = QVBoxLayout(central_widget)

    # Example usage:
    section1 = CollapsibleSection("System Tools")
    section1.add_widget(QPushButton("Tool A"))
    section1.add_widget(QPushButton("Tool B"))
    section1.add_widget(QPushButton("Tool C"))
    section1.add_widget(QPushButton("Tool D"))
    section1.add_widget(QPushButton("Tool E"))

    section2 = CollapsibleSection("Network Tools")
    section2.add_widget(QPushButton("Tool F"))
    section2.add_widget(QPushButton("Tool G"))

    main_layout.addWidget(section1)
    main_layout.addWidget(section2)
    main_layout.addStretch(1)

    main_window.setGeometry(100, 100, 400, 600)
    main_window.show()
    sys.exit(app.exec())
