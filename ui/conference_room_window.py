# ui/conference_room_window.py
import math
import re
import json
import logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGraphicsView, QGraphicsScene, QGraphicsObject, 
    QGraphicsTextItem, QGraphicsLineItem, QSplitter, QTextEdit,
    QPushButton, QLabel, QListWidget, QListWidgetItem, QInputDialog, QMessageBox,
    QScrollArea
)
from PyQt6.QtGui import QColor, QPen, QBrush, QPainterPath, QFont, QPainter
from PyQt6.QtCore import Qt, QPointF, QRectF, pyqtProperty, QPropertyAnimation, QEasingCurve, QTimer
from typing import List # Added List import


from core.enums import AnalysisPhase, InsightTag, ConfidenceLevel
from core.insight_module import InsightModule
from ai.conference.conference_manager import ConferenceManager # Import the new ConferenceManager backend


class InsightDisplayWidget(QWidget):
    """A widget to display a single InsightModule with rich formatting."""
    def __init__(self, insight: InsightModule, parent=None):
        super().__init__(parent)
        self.insight = insight
        self.setContentsMargins(5, 5, 5, 5)
        self.setStyleSheet("""
            QWidget {
                background-color: rgba(20, 30, 40, 180);
                border: 1px solid rgba(0, 128, 255, 100);
                border-radius: 8px;
                padding: 5px;
                margin-bottom: 5px;
            }
            QLabel {
                color: #f0f0f0;
                font-family: Consolas;
                font-size: 9pt;
            }
            .insight-header {
                color: #ffaa00;
                font-size: 10pt;
                font-weight: bold;
            }
            .insight-tags {
                color: #00ff7f;
                font-size: 8pt;
            }
            .insight-content {
                color: #ffffff;
                font-size: 9pt;
            }
            .insight-confidence {
                color: #00ffff;
                font-size: 8pt;
            }
            .insight-raw-output {
                color: #aaaaaa;
                font-size: 7pt;
                font-style: italic;
            }
        """)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(2)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)

        # Agent Name & Timestamp
        agent_label = QLabel(f"<span class='insight-header'>{self.insight.agent_name}</span>")
        header_layout.addWidget(agent_label)
        
        timestamp_label = QLabel(f"<span style='color: #888888; font-size: 8pt;'>{self.insight.timestamp.split('T')[1].split('.')[0]}</span>")
        header_layout.addWidget(timestamp_label)
        
        header_layout.addStretch(1)

        # Phase & Confidence
        phase_label = QLabel(f"<span style='color: #00aaff; font-size: 8pt;'>Phase: {self.insight.phase}</span>")
        header_layout.addWidget(phase_label)
        
        confidence_color = ""
        if self.insight.confidence == ConfidenceLevel.HIGH.value: confidence_color = "#00ff00"
        elif self.insight.confidence == ConfidenceLevel.MEDIUM.value: confidence_color = "#ffff00"
        elif self.insight.confidence == ConfidenceLevel.LOW.value: confidence_color = "#ff0000"
        confidence_label = QLabel(f"<span class='insight-confidence' style='color: {confidence_color};'>Conf: {self.insight.confidence}</span>")
        header_layout.addWidget(confidence_label)

        layout.addLayout(header_layout)

        # Tags
        if self.insight.tags:
            tags_label = QLabel(f"<span class='insight-tags'>Tags: {', '.join(self.insight.tags)}</span>")
            layout.addWidget(tags_label)

        # Parsed Content (formatted JSON)
        content_text = json.dumps(self.insight.parsed_content, indent=2)
        content_label = QLabel(f"<pre style='color: #ffffff; font-family: Consolas; font-size: 9pt; background-color: rgba(0,0,0,0.3); border-radius: 4px; padding: 5px;'>{content_text}</pre>")
        content_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(content_label)

        # Raw LLM Output (optional, collapsed)
        # raw_output_label = QLabel(f"<span class='insight-raw-output'>Raw Output: {self.insight.raw_llm_output[:100]}...</span>")
        # layout.addWidget(raw_output_label)


class AgentNode(QGraphicsObject):
    """A graphical node representing an AI agent in the conference."""
    def __init__(self, name: str, position: QPointF):
        super().__init__()
        self.setPos(position)
        self.node_name = name
        self.radius = 40
        self.is_thinking = False
        self._pulse_radius = self.radius
        
        self._text_item = QGraphicsTextItem(self.node_name, self)
        self._text_item.setDefaultTextColor(QColor("#f0f0f0"))
        self._text_item.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        self._text_item.setPos(-self._text_item.boundingRect().width() / 2, self.radius * 0.9)

        self.pulse_animation = QPropertyAnimation(self, b"_pulse_radius")
        self.pulse_animation.setDuration(1500)
        self.pulse_animation.setLoopCount(-1)
        self.pulse_animation.setStartValue(self.radius * 1.0)
        self.pulse_animation.setKeyValueAt(0.5, self.radius * 1.5)
        self.pulse_animation.setEndValue(self.radius * 1.0)
        self.pulse_animation.setEasingCurve(QEasingCurve.Type.InOutSine)

    def boundingRect(self):
        return QRectF(-self._pulse_radius, -self._pulse_radius, self._pulse_radius*2, self._pulse_radius*2)

    def paint(self, painter, option, widget):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.is_thinking:
            pen = QPen(QColor(255, 255, 0, 150), 2)
            painter.setPen(pen)
            painter.drawEllipse(QPointF(0,0), self._pulse_radius, self._pulse_radius)
        
        path = QPainterPath()
        path.addEllipse(QPointF(0,0), self.radius, self.radius)
        painter.setPen(QPen(QColor("#0080ff"), 2))
        painter.setBrush(QColor(0, 0, 0, 180))
        painter.drawPath(path)

    def set_thinking(self, is_thinking: bool):
        self.is_thinking = is_thinking
        if is_thinking: self.pulse_animation.start()
        else: self.pulse_animation.stop(); self._pulse_radius = self.radius
        self.update()

    @pyqtProperty(float)
    def _pulse_radius(self): return self.__pulse_radius
    @_pulse_radius.setter
    def _pulse_radius(self, value):
        self.prepareGeometryChange()
        self.__pulse_radius = value
        self.update()


class ConferenceRoomWindow(QWidget):
    """
    A standalone window for the 'Forensic AI Operations Center' visualization and insights.
    """
    def __init__(self, conference_room_backend: ConferenceManager, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Forensic AI Operations Center")
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.Tool)
        self.setObjectName("ConferenceRoomWindow")
        self.resize(1600, 900)

        self.conference_room = conference_room_backend
        self.agent_nodes = {} # For Neural Hub visualization
        self.connection_lines = [] # For Neural Hub visualization

        self._build_ui()
        self._connect_signals()

        self.clear_discussion_ui() # Initialize UI elements

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(5)

        # --- Top Control Bar ---
        control_bar_layout = QHBoxLayout()
        control_bar_layout.setSpacing(10)

        self.btn_start_conference = QPushButton("Start Conference")
        self.btn_start_conference.clicked.connect(self._start_conference_ui)
        control_bar_layout.addWidget(self.btn_start_conference)

        self.btn_advance_phase = QPushButton("Advance Phase")
        self.btn_advance_phase.clicked.connect(self._advance_phase_ui)
        control_bar_layout.addWidget(self.btn_advance_phase)
        self.btn_advance_phase.setEnabled(False) # Disable until conference starts

        self.btn_toggle_pause = QPushButton("Pause")
        self.btn_toggle_pause.clicked.connect(self._toggle_pause_resume_ui)
        control_bar_layout.addWidget(self.btn_toggle_pause)
        self.btn_toggle_pause.setEnabled(False) # Disable until conference starts

        self.btn_query_agent = QPushButton("Query Agent")
        self.btn_query_agent.clicked.connect(self._query_agent_ui)
        control_bar_layout.addWidget(self.btn_query_agent)
        self.btn_query_agent.setEnabled(False)

        self.btn_generate_report = QPushButton("Generate Report")
        self.btn_generate_report.clicked.connect(self._generate_report_ui)
        control_bar_layout.addWidget(self.btn_generate_report)
        self.btn_generate_report.setEnabled(False)

        control_bar_layout.addStretch(1) # Pushes phase label to the right

        self.phase_label = QLabel("Phase: N/A")
        self.phase_label.setObjectName("phaseLabel")
        self.phase_label.setStyleSheet("color: #00ffff; font-size: 11pt; font-weight: bold;")
        control_bar_layout.addWidget(self.phase_label)

        main_layout.addLayout(control_bar_layout)

        # --- Main Content Area (Splitter) ---
        content_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(content_splitter)

        # Left: Agents Panel
        self.agents_panel = QListWidget()
        self.agents_panel.setObjectName("agentsPanel")
        self.agents_panel.setStyleSheet("""
            QListWidget {
                background-color: rgba(10, 20, 30, 180);
                border: 1px solid rgba(0, 100, 200, 150);
                color: #f0f0f0;
                font-family: Consolas;
                font-size: 10pt;
            }
            QListWidgetItem {
                padding: 5px;
                margin: 2px;
            }
        """)
        content_splitter.addWidget(self.agents_panel)

        # Center: Chronological Insight Stream
        self.insight_stream = QTextEdit()
        self.insight_stream.setReadOnly(True)
        self.insight_stream.setObjectName("insightStream")
        self.insight_stream.setStyleSheet("""
            QTextEdit {
                background-color: rgba(5, 10, 15, 200);
                border: 1px solid rgba(0, 100, 200, 150);
                color: #e0e0e0;
                font-family: Consolas;
                font-size: 9pt;
            }
        """)
        content_splitter.addWidget(self.insight_stream)
        
        # Right: Neural Hub Visualization
        self.scene = QGraphicsScene()
        self.scene.setBackgroundBrush(QColor(10, 12, 15))
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        content_splitter.addWidget(self.view)
        
        content_splitter.setSizes([200, 800, 600]) # Initial distribution

    def _connect_signals(self):
        self.conference_room.phase_changed.connect(self.handle_phase_changed)
        self.conference_room.insight_added.connect(self.handle_insight_added)
        self.conference_room.agent_status_changed.connect(self.handle_agent_status_changed)
        self.conference_room.discussion_finished.connect(self.handle_discussion_finished)
        self.conference_room.discussion_paused.connect(self.handle_discussion_paused)
        self.conference_room.conflict_detected.connect(self.handle_conflict_detected)
        self.conference_room.audit_log_message.connect(self.handle_audit_log_message)

    def _calculate_node_positions(self, agent_names):
        """Calculates positions for agent nodes in the Neural Hub."""
        self.view.setSceneRect(QRectF(self.view.viewport().rect()))
        center = QPointF(self.view.viewport().rect().center())
        radius = min(center.x(), center.y()) * 0.7
        count = len(agent_names)
        positions = {}
        for i, name in enumerate(agent_names):
            angle = (i / count) * 2 * math.pi - (math.pi / 2) # Start at top
            x = center.x() + radius * math.cos(angle)
            y = center.y() + radius * math.sin(angle)
            positions[name] = QPointF(x, y)
        return positions

    def set_topic_and_participants(self, topic: str, participant_names: List[str]):
        """
        Sets the discussion topic and initializes the UI for participants.
        This method is called from MainWindow's start_test_conference.
        """
        self.clear_discussion_ui()
        self.discussion_topic = topic
        
        # Neural Hub Visualization setup
        self.scene.clear()
        self.agent_nodes = {}
        self.connection_lines = []

        center_pos = QPointF(self.view.viewport().rect().center())
        self.topic_node = QGraphicsTextItem(f"TOPIC:\n{topic}")
        self.topic_node.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        self.topic_node.setDefaultTextColor(QColor("#ffaa00"))
        self.topic_node.setTextWidth(250)
        self.topic_node.setPos(center_pos - QPointF(125, self.topic_node.boundingRect().height()/2))
        self.scene.addItem(self.topic_node)
        
        node_positions = self._calculate_node_positions(participant_names)
        for name in participant_names:
            node = AgentNode(name, node_positions[name])
            self.scene.addItem(node)
            self.agent_nodes[name] = node
            # Add agent to Agents Panel
            self.agents_panel.addItem(f"{name} (Idle)")

        self.insight_stream.append(f"<h2 style='color:#ffaa00;'>Discussion Topic</h2><p style='color:#e0e0e0;'><i>{topic}</i></p><hr>")
        self.phase_label.setText(f"Phase: {self.conference_room.current_phase.value}")
        
        # Enable relevant buttons
        self.btn_start_conference.setEnabled(True)
        self.btn_advance_phase.setEnabled(False)
        self.btn_toggle_pause.setEnabled(False)
        self.btn_query_agent.setEnabled(False)
        self.btn_generate_report.setEnabled(False)


    def clear_discussion_ui(self):
        """Clears all UI elements related to the discussion."""
        self.scene.clear()
        self.agent_nodes = {}
        self.connection_lines = []
        self.insight_stream.clear()
        self.agents_panel.clear()
        self.topic_node = None
        self.phase_label.setText("Phase: N/A")
        
        # Reset buttons to initial state
        self.btn_start_conference.setText("Start Conference")
        self.btn_start_conference.setEnabled(True)
        self.btn_advance_phase.setEnabled(False)
        self.btn_toggle_pause.setText("Pause")
        self.btn_toggle_pause.setEnabled(False)
        self.btn_query_agent.setEnabled(False)
        self.btn_generate_report.setEnabled(False)

    # --- UI Callback Methods (Connected to Buttons) ---
    def _start_conference_ui(self):
        if not self.discussion_topic:
            QMessageBox.warning(self, "No Topic", "Please set a discussion topic first.")
            return
        if not self.agent_nodes:
            QMessageBox.warning(self, "No Participants", "Please add participants to the conference.")
            return

        self.btn_start_conference.setEnabled(False)
        self.btn_advance_phase.setEnabled(True)
        self.btn_toggle_pause.setEnabled(True)
        self.btn_query_agent.setEnabled(True)
        
        participant_names = list(self.agent_nodes.keys())
        # The actual agents are managed by the ConferenceRoom backend
        self.conference_room.start_discussion(self.discussion_topic, participant_names)
        self.insight_stream.append(f"<p style='color:#00ff00;'><i>Conference initiated. Awaiting Lead AI's plan for Phase: {self.conference_room.current_phase.value}...</i></p>")


    def _advance_phase_ui(self):
        self.conference_room.advance_phase()

    def _toggle_pause_resume_ui(self):
        if self.conference_room.is_paused:
            self.conference_room.resume_discussion()
            self.btn_toggle_pause.setText("Pause")
            self.insight_stream.append("<p style='color:#00ff00;'><i>Conference Resumed.</i></p>")
        else:
            self.conference_room.pause_discussion()
            self.btn_toggle_pause.setText("Resume")
            self.insight_stream.append("<p style='color:#ffaa00;'><i>Conference Paused.</i></p>")

    def _query_agent_ui(self):
        agent_names = list(self.conference_room.active_agents.keys())
        if not agent_names:
            QMessageBox.warning(self, "No Active Agents", "No agents are active in the conference.")
            return

        agent_name, ok_selected = QInputDialog.getItem(self, "Query Agent", "Select agent to query:", agent_names, 0, False)
        if ok_selected and agent_name:
            prompt, ok_prompt = QInputDialog.getMultiLineText(self, "Query Agent", f"Enter your query for {agent_name}:")
            if ok_prompt and prompt:
                self.insight_stream.append(f"<p style='color:#aaaaff;'><i>User querying <b>{agent_name}</b>: {prompt}</i></p>")
                self.conference_room.query_agent(agent_name, prompt)

    def _generate_report_ui(self):
        # Placeholder for report generation logic
        QMessageBox.information(self, "Generate Report", "Report generation is not yet implemented.")
        self.conference_room.finish_discussion("Report generated (placeholder).") # Mark discussion as finished


    # --- ConferenceRoom Backend Signal Handlers ---
    def handle_phase_changed(self, phase: AnalysisPhase):
        self.phase_label.setText(f"Phase: {phase.value}")
        self.insight_stream.append(f"<h3 style='color:#00ffff;'>--- Entering Phase: {phase.value} ---</h3>")
        # Logic to enable/disable UI elements based on phase can go here

    def handle_insight_added(self, insight: InsightModule):
        # Add the insight to the chronological stream
        insight_widget = InsightDisplayWidget(insight)
        # To add to QTextEdit, we need to convert widget to HTML or append HTML representation
        # For simplicity, we'll append a structured HTML version of the insight for now
        # A more advanced solution would embed QWidgets using QTextEdit's object capabilities
        html_content = self._format_insight_for_html(insight)
        self.insight_stream.append(html_content)
        self.insight_stream.verticalScrollBar().setValue(self.insight_stream.verticalScrollBar().maximum()) # Auto-scroll

        # Update Neural Hub (AgentNode) visualization
        if insight.agent_name in self.agent_nodes:
            self.agent_nodes[insight.agent_name].set_thinking(False) # Agent finished thinking
            # Potentially draw connections or update node status visually based on insight

    def handle_agent_status_changed(self, agent_name: str, status: str):
        # Update Agents Panel
        for i in range(self.agents_panel.count()):
            item = self.agents_panel.item(i)
            if item.text().startswith(agent_name):
                item.setText(f"{agent_name} ({status.capitalize()})")
                break
        
        # Update Neural Hub node
        if agent_name in self.agent_nodes:
            self.agent_nodes[agent_name].set_thinking(status == "thinking")

    def handle_discussion_finished(self, final_summary: str):
        self.insight_stream.append(f"<h3 style='color:#00ff00;'>--- Discussion Finished ---</h3>")
        self.insight_stream.append(f"<p style='color:#e0e0e0;'><b>Final Summary:</b> {final_summary}</p>")
        self.btn_start_conference.setText("Restart Conference")
        self.btn_start_conference.setEnabled(True)
        self.btn_advance_phase.setEnabled(False)
        self.btn_toggle_pause.setEnabled(False)
        self.btn_query_agent.setEnabled(False)
        self.btn_generate_report.setEnabled(True) # Can generate report now

    def handle_discussion_paused(self):
        self.insight_stream.append(f"<p style='color:#ffaa00;'><i>Conference Paused.</i></p>")

    def handle_conflict_detected(self, conflict_summary: str):
        self.insight_stream.append(f"<h3 style='color:#ff0000;'>--- CONFLICT DETECTED ---</h3>")
        self.insight_stream.append(f"<p style='color:#ff5555;'>{conflict_summary}</p>")

    def handle_audit_log_message(self, message: str):
        # Display audit log messages if needed, or just log them internally
        logging.debug(f"Audit Log: {message}")
        # self.insight_stream.append(f"<p style='color:#888888; font-size:7pt;'><i>Audit: {message}</i></p>")


    def _format_insight_for_html(self, insight: InsightModule) -> str:
        """
        Formats an InsightModule's content into HTML for display in a QTextEdit.
        This is a simplified representation.
        """
        confidence_color = ""
        if insight.confidence == ConfidenceLevel.HIGH.value: confidence_color = "#00ff00"
        elif insight.confidence == ConfidenceLevel.MEDIUM.value: confidence_color = "#ffff00"
        elif insight.confidence == ConfidenceLevel.LOW.value: confidence_color = "#ff0000"

        html = f"""
        <div style="background-color: rgba(20, 30, 40, 0.9); border: 1px solid rgba(0, 128, 255, 0.5); border-radius: 8px; padding: 10px; margin-bottom: 8px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="color: #ffaa00; font-size: 10pt; font-weight: bold;">{insight.agent_name}</span>
                <span style="color: #888888; font-size: 8pt;">{insight.timestamp.split('T')[1].split('.')[0]}</span>
                <span style="color: #00aaff; font-size: 8pt;">Phase: {insight.phase}</span>
                <span style="color: {confidence_color}; font-size: 8pt;">Conf: {insight.confidence}</span>
            </div>
            <div style="color: #00ff7f; font-size: 8pt; margin-top: 5px;">Tags: {', '.join(insight.tags)}</div>
            <pre style="color: #ffffff; font-family: Consolas; font-size: 9pt; background-color: rgba(0,0,0,0.3); border-radius: 4px; padding: 5px; margin-top: 5px;">{json.dumps(insight.parsed_content, indent=2)}</pre>
        </div>
        """
        return html
