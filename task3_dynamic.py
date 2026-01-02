"""
Task 3: FULLY DYNAMIC Task Scheduling with Editable Requirements
- Drag nodes to reschedule
- Edit task properties in real-time
- Live constraint checking
- Interactive Gantt chart
"""

import sys
import time
from datetime import datetime, timedelta
from collections import deque
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QLabel, QTextEdit, QGroupBox, QSplitter, QSpinBox,
                            QApplication, QMainWindow, QTableWidget, QTableWidgetItem,
                            QHeaderView, QScrollArea, QFrame, QLineEdit, QComboBox,
                            QDialog, QFormLayout, QCheckBox, QDialogButtonBox,
                            QGraphicsView, QGraphicsScene, QGraphicsItem,
                            QGraphicsRectItem, QGraphicsTextItem, QMessageBox)
from PyQt5.QtCore import Qt, QTimer, QRectF, QPointF, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QColor, QFont, QBrush, QLinearGradient

try:
    from config import COLORS, PADDING
except ImportError:
    COLORS = {
        'primary': '#2C3E50', 'secondary': '#34495E', 'accent': '#3498DB',
        'accent_light': '#5DADE2', 'success': '#27AE60', 'warning': '#F39C12',
        'danger': '#E74C3C', 'background': '#ECF0F1', 'surface': '#FFFFFF',
        'text': '#2C3E50', 'text_light': '#7F8C8D', 'border': '#BDC3C7',
    }
    PADDING = 15


class ScheduleResultsPopup(QDialog):
    """Professional popup showing optimal schedule results"""
    
    def __init__(self, tasks, solve_time, parent=None):
        super().__init__(parent)
        self.tasks = tasks
        self.solve_time = solve_time
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("✅ Optimal Schedule Found")
        self.setModal(True)
        self.setMinimumSize(800, 600)
        
        layout = QVBoxLayout()
        layout.setSpacing(20)
        
        # Header
        header = QLabel("🎯 Optimal Schedule Results")
        header.setFont(QFont('Segoe UI', 18, QFont.Bold))
        header.setStyleSheet(f"color: {COLORS['primary']}; padding: 15px;")
        header.setAlignment(Qt.AlignCenter)
        layout.addWidget(header)
        
        # Summary stats
        stats_group = QGroupBox("📊 Summary")
        stats_group.setFont(QFont('Segoe UI', 12, QFont.Bold))
        stats_layout = QVBoxLayout()
        
        assigned_tasks = [t for t in self.tasks if t.assigned_time is not None]
        total_duration = sum(t.duration for t in assigned_tasks)
        
        if assigned_tasks:
            earliest = min(t.assigned_time for t in assigned_tasks)
            latest = max(t.assigned_time + t.duration for t in assigned_tasks)
            span = latest - earliest
        else:
            earliest = latest = span = 0
        
        stats_text = f"""
        <div style='font-family: Segoe UI; font-size: 11pt; line-height: 1.8;'>
        <b>✓ Tasks Scheduled:</b> {len(assigned_tasks)}/{len(self.tasks)}<br>
        <b>⏱️ Total Duration:</b> {total_duration} hours<br>
        <b>📅 Time Span:</b> {span} hours (from {earliest}:00 to {latest}:00)<br>
        <b>⚡ Solve Time:</b> {self.solve_time:.3f} seconds
        </div>
        """
        
        stats_label = QLabel(stats_text)
        stats_label.setWordWrap(True)
        stats_layout.addWidget(stats_label)
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        # Schedule details
        schedule_group = QGroupBox("📋 Task Schedule")
        schedule_group.setFont(QFont('Segoe UI', 12, QFont.Bold))
        schedule_layout = QVBoxLayout()
        
        table = QTableWidget()
        table.setColumnCount(6)
        table.setHorizontalHeaderLabels([
            "Task ID", "Name", "Start Time", "End Time", "Duration", "Priority"
        ])
        table.horizontalHeader().setStretchLastSection(True)
        
        # Sort by start time
        sorted_tasks = sorted(assigned_tasks, key=lambda t: t.assigned_time)
        
        table.setRowCount(len(sorted_tasks))
        for i, task in enumerate(sorted_tasks):
            table.setItem(i, 0, QTableWidgetItem(str(task.id)))
            table.setItem(i, 1, QTableWidgetItem(task.name))
            table.setItem(i, 2, QTableWidgetItem(f"{task.assigned_time}:00"))
            table.setItem(i, 3, QTableWidgetItem(f"{task.assigned_time + task.duration}:00"))
            table.setItem(i, 4, QTableWidgetItem(f"{task.duration}h"))
            table.setItem(i, 5, QTableWidgetItem(str(task.priority)))
        
        table.setStyleSheet(f"""
            QTableWidget {{
                background: {COLORS['surface']};
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                font-family: 'Segoe UI';
                font-size: 10pt;
            }}
            QHeaderView::section {{
                background: {COLORS['primary']};
                color: white;
                padding: 8px;
                border: none;
                font-weight: bold;
            }}
        """)
        
        schedule_layout.addWidget(table)
        schedule_group.setLayout(schedule_layout)
        layout.addWidget(schedule_group)
        
        # Close button
        btn_close = QPushButton("✓ Close")
        btn_close.setFont(QFont('Segoe UI', 12, QFont.Bold))
        btn_close.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['success']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 15px 40px;
            }}
            QPushButton:hover {{
                background: {COLORS['accent']};
            }}
            QPushButton:pressed {{
                background: {COLORS['primary']};
            }}
        """)
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, alignment=Qt.AlignCenter)
        
        self.setLayout(layout)


class EnhancedScheduleResultsPopup(QDialog):
    """Enhanced popup showing schedule results with algorithm statistics"""
    
    def __init__(self, tasks, solver, algorithm_name, parent=None):
        super().__init__(parent)
        self.tasks = tasks
        self.solver = solver
        self.algorithm_name = algorithm_name
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle(f"✅ {self.algorithm_name} - Optimal Schedule")
        self.setModal(True)
        self.setMinimumSize(900, 700)
        
        layout = QVBoxLayout()
        layout.setSpacing(20)
        
        # Header
        header = QLabel(f"🎯 {self.algorithm_name} Results")
        header.setFont(QFont('Segoe UI', 18, QFont.Bold))
        header.setStyleSheet(f"color: {COLORS['primary']}; padding: 15px;")
        header.setAlignment(Qt.AlignCenter)
        layout.addWidget(header)
        
        # Algorithm statistics
        stats_group = QGroupBox("📊 Algorithm Performance")
        stats_group.setFont(QFont('Segoe UI', 12, QFont.Bold))
        stats_layout = QVBoxLayout()
        
        assigned_tasks = [t for t in self.tasks if t.assigned_time is not None]
        total_duration = sum(t.duration for t in assigned_tasks)
        
        if assigned_tasks:
            earliest = min(t.assigned_time for t in assigned_tasks)
            latest = max(t.assigned_time + t.duration for t in assigned_tasks)
            span = latest - earliest
        else:
            earliest = latest = span = 0
        
        stats_text = f"""
        <div style='font-family: Segoe UI; font-size: 11pt; line-height: 1.8;'>
        <b>🔬 Algorithm:</b> {self.algorithm_name}<br>
        <b>✓ Tasks Scheduled:</b> {len(assigned_tasks)}/{len(self.tasks)}<br>
        <b>⏱️ Total Duration:</b> {total_duration} hours<br>
        <b>📅 Time Span:</b> {span} hours (from {earliest}:00 to {latest}:00)<br>
        <b>⚡ Execution Time:</b> {self.solver.execution_time:.4f} seconds<br>
        <b>📝 Variable Assignments:</b> {self.solver.assignments}<br>
        <b>🔙 Backtracks:</b> {self.solver.backtracks}<br>
        <b>🔍 Constraint Checks:</b> {self.solver.constraint_checks}
        </div>
        """
        
        stats_label = QLabel(stats_text)
        stats_label.setWordWrap(True)
        stats_layout.addWidget(stats_label)
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        # Schedule details
        schedule_group = QGroupBox("📋 Task Schedule")
        schedule_group.setFont(QFont('Segoe UI', 12, QFont.Bold))
        schedule_layout = QVBoxLayout()
        
        table = QTableWidget()
        table.setColumnCount(7)
        table.setHorizontalHeaderLabels([
            "Task ID", "Name", "Start", "End", "Duration", "Priority", "Dependencies"
        ])
        table.horizontalHeader().setStretchLastSection(True)
        
        # Sort by start time
        sorted_tasks = sorted(assigned_tasks, key=lambda t: t.assigned_time)
        
        table.setRowCount(len(sorted_tasks))
        for i, task in enumerate(sorted_tasks):
            table.setItem(i, 0, QTableWidgetItem(str(task.id)))
            table.setItem(i, 1, QTableWidgetItem(task.name))
            table.setItem(i, 2, QTableWidgetItem(f"{task.assigned_time}:00"))
            table.setItem(i, 3, QTableWidgetItem(f"{task.assigned_time + task.duration}:00"))
            table.setItem(i, 4, QTableWidgetItem(f"{task.duration}h"))
            table.setItem(i, 5, QTableWidgetItem(f"P{task.priority}"))
            deps = ", ".join(map(str, task.dependencies)) if task.dependencies else "-"
            table.setItem(i, 6, QTableWidgetItem(deps))
        
        table.setStyleSheet(f"""
            QTableWidget {{
                background: {COLORS['surface']};
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                font-family: 'Segoe UI';
                font-size: 10pt;
            }}
            QHeaderView::section {{
                background: {COLORS['primary']};
                color: white;
                padding: 8px;
                border: none;
                font-weight: bold;
            }}
        """)
        
        schedule_layout.addWidget(table)
        schedule_group.setLayout(schedule_layout)
        layout.addWidget(schedule_group)
        
        # Close button
        btn_close = QPushButton("✓ Close")
        btn_close.setFont(QFont('Segoe UI', 12, QFont.Bold))
        btn_close.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['success']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 15px 40px;
            }}
            QPushButton:hover {{
                background: {COLORS['accent']};
            }}
            QPushButton:pressed {{
                background: {COLORS['primary']};
            }}
        """)
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, alignment=Qt.AlignCenter)
        
        self.setLayout(layout)


class Task:
    """Dynamic task with editable properties"""
    
    def __init__(self, task_id, name, duration, priority=1, dependencies=None, 
                 earliest_start=None, latest_end=None):
        self.id = task_id
        self.name = name
        self.duration = duration
        self.priority = priority
        self.dependencies = dependencies or []
        self.earliest_start = earliest_start
        self.latest_end = latest_end
        self.assigned_time = None
        self.color = None
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'duration': self.duration,
            'priority': self.priority,
            'dependencies': self.dependencies,
            'earliest_start': self.earliest_start,
            'latest_end': self.latest_end,
            'assigned_time': self.assigned_time
        }


class DraggableTaskBar(QGraphicsRectItem):
    """Draggable task bar in Gantt chart"""
    
    def __init__(self, task, x, y, width, height, parent_view):
        super().__init__(0, 0, width, height)
        self.task = task
        self.parent_view = parent_view
        self.setPos(x, y)
        
        # Make draggable
        self.setFlag(QGraphicsItem.ItemIsMovable)
        self.setFlag(QGraphicsItem.ItemIsSelectable)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges)
        
        # Style
        color = QColor(COLORS['accent'])
        gradient = QLinearGradient(0, 0, 0, height)
        gradient.setColorAt(0, color.lighter(120))
        gradient.setColorAt(1, color.darker(110))
        
        self.setBrush(QBrush(gradient))
        self.setPen(QPen(QColor(COLORS['border']), 2))
        
        # Add label
        self.label = QGraphicsTextItem(f"{task.name}\n{task.duration}h", self)
        self.label.setDefaultTextColor(Qt.white)
        font = QFont('Segoe UI', 9, QFont.Bold)
        self.label.setFont(font)
        self.label.setPos(5, height/2 - 15)
        
        self.original_x = x
    
    def mouseMoveEvent(self, event):
        """Constrain movement to horizontal only"""
        super().mouseMoveEvent(event)
        pos = self.pos()
        self.setPos(pos.x(), self.original_y if hasattr(self, 'original_y') else pos.y())
    
    def mouseReleaseEvent(self, event):
        """Update task time when released"""
        super().mouseReleaseEvent(event)
        
        # Calculate new time slot based on position
        x_pos = self.pos().x()
        hour_width = self.parent_view.hour_width
        new_start_time = int((x_pos - self.parent_view.timeline_start) / hour_width) + self.parent_view.workday_start
        
        # Validate and update
        if self.parent_view.workday_start <= new_start_time <= self.parent_view.workday_end - self.task.duration:
            self.task.assigned_time = new_start_time
            self.parent_view.on_task_moved()
        else:
            # Snap back to original position
            self.setPos(self.original_x, self.pos().y())


class DynamicGanttChart(QGraphicsView):
    """Interactive draggable Gantt chart"""
    
    task_moved = pyqtSignal()
    
    def __init__(self, workday_start=8, workday_end=18):
        super().__init__()
        self.scene = QGraphicsScene()
        self.setScene(self.scene)
        
        self.workday_start = workday_start
        self.workday_end = workday_end
        self.tasks = []
        self.task_bars = []
        
        self.setRenderHint(QPainter.Antialiasing)
        self.setStyleSheet(f"""
            QGraphicsView {{
                background-color: {COLORS['surface']};
                border: 2px solid {COLORS['border']};
                border-radius: 15px;
            }}
        """)
        
        self.hour_width = 60
        self.row_height = 60
        self.timeline_start = 200  # Increased to prevent overlap with 180px wide task cards
    
    def on_task_moved(self):
        """Emit signal when task is moved"""
        self.task_moved.emit()
        self.check_conflicts()
    
    def check_conflicts(self):
        """Check for scheduling conflicts"""
        conflicts = []
        for i, task1 in enumerate(self.tasks):
            if task1.assigned_time is None:
                continue
            
            for task2 in self.tasks[i+1:]:
                if task2.assigned_time is None:
                    continue
                
                # Check overlap
                t1_end = task1.assigned_time + task1.duration
                t2_end = task2.assigned_time + task2.duration
                
                if not (t1_end <= task2.assigned_time or task1.assigned_time >= t2_end):
                    conflicts.append(f"⚠️ {task1.name} overlaps with {task2.name}")
        
        return conflicts
    
    def draw_chart(self, tasks):
        """Draw ultra-modern, professional Gantt chart with no overlaps"""
        self.scene.clear()
        self.tasks = tasks
        self.task_bars = []
        
        if not tasks:
            text = self.scene.addText("✨ Add tasks to see your schedule", QFont('Segoe UI', 16, QFont.Bold))
            text.setDefaultTextColor(QColor(COLORS['text_light']))
            text.setPos(200, 150)
            return
        
        # Calculate dimensions with better spacing
        self.row_height = 80  # Increased for better spacing
        hours = self.workday_end - self.workday_start
        chart_width = hours * self.hour_width
        chart_height = len(tasks) * self.row_height + 150
        
        # Modern background
        bg_rect = self.scene.addRect(
            0, 0, chart_width + 300, chart_height,
            QPen(Qt.NoPen),
            QBrush(QColor(248, 250, 252))
        )
        bg_rect.setZValue(-3)
        
        # Priority colors
        priority_colors = {
            1: QColor(149, 165, 166), 2: QColor(52, 152, 219),
            3: QColor(155, 89, 182), 4: QColor(241, 196, 15), 5: QColor(231, 76, 60)
        }
        
        # Timeline
        for i in range(hours + 1):
            hour = self.workday_start + i
            x = self.timeline_start + i * self.hour_width
            line = self.scene.addLine(x, 0, x, len(tasks) * self.row_height + 50,
                QPen(QColor(200, 200, 210, 100 if i % 2 == 0 else 50), 1, Qt.DashLine))
            line.setZValue(-2)
            hour_label = self.scene.addText(f"{hour:02d}:00", QFont('Segoe UI', 9, QFont.Bold))
            hour_label.setDefaultTextColor(QColor(COLORS['primary']))
            hour_label.setPos(x - 15, -25)
        
        # Draw tasks
        for i, task in enumerate(tasks):
            y = i * self.row_height + 60
            if i % 2 == 0:
                row_bg = self.scene.addRect(0, y - 5, chart_width + 300, self.row_height,
                    QPen(Qt.NoPen), QBrush(QColor(255, 255, 255, 120)))
                row_bg.setZValue(-2)
            
            # Task info card (180px wide, no overlap)
            card = self.scene.addRect(5, y + 2, 180, 60, QPen(QColor(COLORS['border']), 1), QBrush(QColor('white')))
            card.setZValue(0)
            priority_color = priority_colors.get(task.priority, QColor(COLORS['accent']))
            priority_bar = self.scene.addRect(5, y + 2, 4, 60, QPen(Qt.NoPen), QBrush(priority_color))
            priority_bar.setZValue(1)
            
            name_label = self.scene.addText(f"{task.name[:18]}..." if len(task.name) > 18 else task.name, QFont('Segoe UI', 10, QFont.Bold))
            name_label.setDefaultTextColor(QColor(COLORS['primary']))
            name_label.setPos(15, y + 8)
            name_label.setZValue(1)
            
            details = f"⏱ {task.duration}h • P{task.priority}"
            if task.dependencies:
                details += f" • ↓{','.join(map(str, task.dependencies))}"
            details_label = self.scene.addText(details, QFont('Segoe UI', 8))
            details_label.setDefaultTextColor(QColor(COLORS['text_light']))
            details_label.setPos(15, y + 32)
            details_label.setZValue(1)
            
            # Task bar
            if task.assigned_time is not None:
                bar_x = self.timeline_start + (task.assigned_time - self.workday_start) * self.hour_width
                bar_width = task.duration * self.hour_width - 8
                bar_height = 50
                bar_y = y + 6
                
                shadow = self.scene.addRect(bar_x + 4, bar_y + 4, bar_width, bar_height,
                    QPen(Qt.NoPen), QBrush(QColor(0, 0, 0, 60)))
                shadow.setZValue(1)
                
                task_bar = DraggableTaskBar(task, bar_x, bar_y, bar_width, bar_height, self)
                task_bar.original_y = bar_y
                
                base_color = priority_colors.get(task.priority, QColor(COLORS['accent']))
                gradient = QLinearGradient(0, 0, 0, bar_height)
                gradient.setColorAt(0, base_color.lighter(125))
                gradient.setColorAt(0.5, base_color)
                gradient.setColorAt(1, base_color.darker(110))
                task_bar.setBrush(QBrush(gradient))
                task_bar.setPen(QPen(base_color.darker(130), 2))
                
                task_bar.label.setHtml(f"<div style='color: white; text-shadow: 1px 1px 2px rgba(0,0,0,0.6);'><b>{task.name}</b></div>")
                task_bar.label.setPos(10, bar_height/2 - 10)
                
                self.scene.addItem(task_bar)
                self.task_bars.append(task_bar)
        
        self.scene.setSceneRect(-20, -50, chart_width + 350, chart_height + 50)


class TaskEditorDialog(QDialog):
    """Dialog to edit task properties"""
    
    def __init__(self, task=None, all_tasks=None, parent=None):
        super().__init__(parent)
        self.task = task
        self.all_tasks = all_tasks or []
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("Edit Task" if self.task else "Add New Task")
        self.setModal(True)
        self.setFixedSize(450, 400)
        
        layout = QFormLayout()
        
        # Task name
        self.name_edit = QLineEdit(self.task.name if self.task else "")
        self.name_edit.setFont(QFont('Segoe UI', 10))
        layout.addRow("Task Name:", self.name_edit)
        
        # Duration
        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(1, 10)
        self.duration_spin.setValue(self.task.duration if self.task else 1)
        self.duration_spin.setFont(QFont('Segoe UI', 10))
        layout.addRow("Duration (hours):", self.duration_spin)
        
        # Priority
        self.priority_spin = QSpinBox()
        self.priority_spin.setRange(1, 5)
        self.priority_spin.setValue(self.task.priority if self.task else 3)
        self.priority_spin.setFont(QFont('Segoe UI', 10))
        layout.addRow("Priority (1-5):", self.priority_spin)
        
        # Earliest start
        self.earliest_spin = QSpinBox()
        self.earliest_spin.setRange(0, 23)
        self.earliest_spin.setSpecialValueText("None")
        self.earliest_spin.setValue(self.task.earliest_start if self.task and self.task.earliest_start else 0)
        self.earliest_spin.setFont(QFont('Segoe UI', 10))
        layout.addRow("Earliest Start:", self.earliest_spin)
        
        # Latest end
        self.latest_spin = QSpinBox()
        self.latest_spin.setRange(0, 23)
        self.latest_spin.setSpecialValueText("None")
        self.latest_spin.setValue(self.task.latest_end if self.task and self.task.latest_end else 0)
        self.latest_spin.setFont(QFont('Segoe UI', 10))
        layout.addRow("Latest End:", self.latest_spin)
        
        # Dependencies
        self.dep_list = QTextEdit()
        self.dep_list.setMaximumHeight(80)
        self.dep_list.setFont(QFont('Segoe UI', 9))
        if self.task and self.task.dependencies:
            self.dep_list.setText(", ".join(map(str, self.task.dependencies)))
        layout.addRow("Dependencies (IDs):", self.dep_list)
        
        # Buttons
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        
        self.setLayout(layout)
    
    def get_task_data(self):
        """Get edited task data"""
        deps_text = self.dep_list.toPlainText().strip()
        dependencies = []
        if deps_text:
            try:
                dependencies = [int(d.strip()) for d in deps_text.split(',')]
            except:
                dependencies = []
        
        return {
            'name': self.name_edit.text(),
            'duration': self.duration_spin.value(),
            'priority': self.priority_spin.value(),
            'earliest_start': self.earliest_spin.value() if self.earliest_spin.value() > 0 else None,
            'latest_end': self.latest_spin.value() if self.latest_spin.value() > 0 else None,
            'dependencies': dependencies
        }


class DynamicCSPScheduler:
    """Comprehensive CSP solver with multiple algorithms"""
    
    def __init__(self, tasks, workday_start=8, workday_end=18):
        self.tasks = {task.id: task for task in tasks}
        self.workday_start = workday_start
        self.workday_end = workday_end
        
        # Statistics
        self.assignments = 0
        self.backtracks = 0
        self.constraint_checks = 0
        self.execution_time = 0
        self.solution_found = False
        self.assignment_history = []
    
    def reset_stats(self):
        """Reset statistics for a new solve attempt"""
        self.assignments = 0
        self.backtracks = 0
        self.constraint_checks = 0
        self.execution_time = 0
        self.solution_found = False
        self.assignment_history = []
        
        # Clear all assignments
        for task in self.tasks.values():
            task.assigned_time = None
    
    def get_domain(self, task):
        """Get all possible time slots for a task"""
        domain = []
        for start_time in range(self.workday_start, self.workday_end - task.duration + 1):
            # Check time window constraints
            if task.earliest_start and start_time < task.earliest_start:
                continue
            if task.latest_end and start_time + task.duration > task.latest_end:
                continue
            domain.append(start_time)
        return domain
    
    def is_consistent(self, task, time):
        """Check if assignment is consistent with all constraints"""
        self.constraint_checks += 1
        
        # Check workday bounds
        if time < self.workday_start or time + task.duration > self.workday_end:
            return False
        
        # Check time windows
        if task.earliest_start and time < task.earliest_start:
            return False
        if task.latest_end and time + task.duration > task.latest_end:
            return False
        
        # Check no overlap with other assigned tasks
        task_end = time + task.duration
        for other in self.tasks.values():
            if other.id == task.id or other.assigned_time is None:
                continue
            
            other_end = other.assigned_time + other.duration
            if not (task_end <= other.assigned_time or time >= other_end):
                return False
        
        # Check dependencies
        for dep_id in task.dependencies:
            dep = self.tasks.get(dep_id)
            if dep and dep.assigned_time is not None:
                if time < dep.assigned_time + dep.duration:
                    return False
        
        return True
    
    # ALGORITHM 1: Basic Backtracking
    def backtracking(self):
        """Solve CSP using basic backtracking"""
        self.reset_stats()
        start_time = time.time()
        
        # Sort tasks by priority (higher first) and dependencies
        unassigned = sorted(
            self.tasks.values(),
            key=lambda t: (-t.priority, len(t.dependencies))
        )
        
        result = self._backtrack_recursive(unassigned, 0)
        
        self.execution_time = time.time() - start_time
        self.solution_found = result
        return result
    
    def _backtrack_recursive(self, unassigned, index):
        """Recursive backtracking helper"""
        if index >= len(unassigned):
            return True  # All tasks assigned
        
        task = unassigned[index]
        domain = self.get_domain(task)
        
        for time_slot in domain:
            self.assignments += 1
            task.assigned_time = time_slot
            self.assignment_history.append((task.id, time_slot, True))
            
            if self.is_consistent(task, time_slot):
                if self._backtrack_recursive(unassigned, index + 1):
                    return True
            
            # Backtrack
            self.backtracks += 1
            task.assigned_time = None
            self.assignment_history.append((task.id, time_slot, False))
        
        return False
    
    # ALGORITHM 2: Forward Checking
    def forward_checking(self):
        """Solve CSP using forward checking (more efficient)"""
        self.reset_stats()
        start_time = time.time()
        
        # Initialize domains for all tasks
        domains = {task.id: self.get_domain(task) for task in self.tasks.values()}
        
        # Sort tasks by priority and dependencies
        unassigned = sorted(
            self.tasks.values(),
            key=lambda t: (-t.priority, len(t.dependencies))
        )
        
        result = self._forward_check_recursive(unassigned, 0, domains)
        
        self.execution_time = time.time() - start_time
        self.solution_found = result
        return result
    
    def _forward_check_recursive(self, unassigned, index, domains):
        """Recursive forward checking helper"""
        if index >= len(unassigned):
            return True
        
        task = unassigned[index]
        
        for time_slot in domains[task.id][:]:  # Copy domain
            self.assignments += 1
            task.assigned_time = time_slot
            self.assignment_history.append((task.id, time_slot, True))
            
            if not self.is_consistent(task, time_slot):
                task.assigned_time = None
                self.assignment_history.append((task.id, time_slot, False))
                continue
            
            # Forward check: update domains of future tasks
            new_domains = self._update_domains(domains, task, time_slot, unassigned[index+1:])
            
            if all(len(new_domains[t.id]) > 0 for t in unassigned[index+1:]):
                if self._forward_check_recursive(unassigned, index + 1, new_domains):
                    return True
            
            # Backtrack
            self.backtracks += 1
            task.assigned_time = None
            self.assignment_history.append((task.id, time_slot, False))
        
        return False
    
    def _update_domains(self, domains, assigned_task, assigned_time, remaining_tasks):
        """Update domains after assignment (for forward checking)"""
        new_domains = {tid: list(domain) for tid, domain in domains.items()}
        
        assigned_end = assigned_time + assigned_task.duration
        
        for task in remaining_tasks:
            # Remove times that would overlap
            new_domains[task.id] = [
                t for t in new_domains[task.id]
                if t + task.duration <= assigned_time or t >= assigned_end
            ]
            
            # If task depends on assigned task, remove times before it completes
            if assigned_task.id in task.dependencies:
                new_domains[task.id] = [
                    t for t in new_domains[task.id]
                    if t >= assigned_end
                ]
        
        return new_domains
    
    # ALGORITHM 3: AC-3 (Arc Consistency)
    def ac3(self):
        """Solve CSP using AC-3 (Arc Consistency Algorithm #3)"""
        self.reset_stats()
        start_time = time.time()
        
        # Initialize domains
        domains = {task.id: self.get_domain(task) for task in self.tasks.values()}
        
        # Make arc consistent
        if not self._make_arc_consistent(domains):
            self.execution_time = time.time() - start_time
            self.solution_found = False
            return False
        
        # Use backtracking with arc-consistent domains
        unassigned = sorted(
            self.tasks.values(),
            key=lambda t: (-t.priority, len(domains[t.id]))  # MRV heuristic
        )
        
        result = self._ac3_backtrack(unassigned, 0, domains)
        
        self.execution_time = time.time() - start_time
        self.solution_found = result
        return result
    
    def _make_arc_consistent(self, domains):
        """Enforce arc consistency on all constraints"""
        # Create queue of all arcs (task pairs that constrain each other)
        queue = deque()
        
        for t1 in self.tasks.values():
            for t2 in self.tasks.values():
                if t1.id != t2.id:
                    queue.append((t1.id, t2.id))
        
        while queue:
            t1_id, t2_id = queue.popleft()
            
            if self._revise(domains, t1_id, t2_id):
                if len(domains[t1_id]) == 0:
                    return False  # No solution possible
                
                # Add back all arcs involving t1
                for t3 in self.tasks.values():
                    if t3.id != t1_id and t3.id != t2_id:
                        queue.append((t3.id, t1_id))
        
        return True
    
    def _revise(self, domains, t1_id, t2_id):
        """Revise domain of t1 to be consistent with t2"""
        revised = False
        t1 = self.tasks[t1_id]
        t2 = self.tasks[t2_id]
        
        for time1 in domains[t1_id][:]:
            # Check if there exists a value in t2's domain that doesn't conflict
            consistent = False
            
            for time2 in domains[t2_id]:
                self.constraint_checks += 1
                
                # Check overlap constraint
                t1_end = time1 + t1.duration
                t2_end = time2 + t2.duration
                
                no_overlap = (t1_end <= time2 or time1 >= t2_end)
                
                # Check dependency constraint
                dependency_satisfied = True
                if t2_id in t1.dependencies:
                    # t1 must start after t2 ends
                    dependency_satisfied = (time1 >= time2 + t2.duration)
                elif t1_id in t2.dependencies:
                    # t2 must start after t1 ends
                    dependency_satisfied = (time2 >= time1 + t1.duration)
                
                if no_overlap and dependency_satisfied:
                    consistent = True
                    break
            
            if not consistent:
                domains[t1_id].remove(time1)
                revised = True
        
        return revised
    
    def _ac3_backtrack(self, unassigned, index, domains):
        """Backtracking with arc-consistent domains"""
        if index >= len(unassigned):
            return True
        
        task = unassigned[index]
        
        # Use domain ordering (smallest first - MRV)
        for time_slot in sorted(domains[task.id]):
            self.assignments += 1
            task.assigned_time = time_slot
            self.assignment_history.append((task.id, time_slot, True))
            
            if self.is_consistent(task, time_slot):
                # Maintain arc consistency after assignment
                new_domains = self._update_domains(domains, task, time_slot, unassigned[index+1:])
                
                if all(len(new_domains[t.id]) > 0 for t in unassigned[index+1:]):
                    if self._ac3_backtrack(unassigned, index + 1, new_domains):
                        return True
            
            self.backtracks += 1
            task.assigned_time = None
            self.assignment_history.append((task.id, time_slot, False))
        
        return False
    
    # Convenience method that uses backtracking by default
    def solve(self, algorithm='backtracking'):
        """Solve using specified algorithm"""
        if algorithm == 'backtracking':
            return self.backtracking()
        elif algorithm == 'forward_checking':
            return self.forward_checking()
        elif algorithm == 'ac3':
            return self.ac3()
        else:
            return self.backtracking()


class DynamicTaskSchedulingTab(QWidget):
    """Fully dynamic task scheduling interface"""
    
    def __init__(self):
        super().__init__()
        self.tasks = []
        self.next_task_id = 1
        self.init_ui()
        self.create_default_tasks()
    
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)  # Add proper margins
        
        # Title
        title = QLabel("📅 Dynamic Task Scheduling - Interactive CSP Solver")
        title.setFont(QFont('Segoe UI', 16, QFont.Bold))
        title.setStyleSheet(f"color: {COLORS['primary']}; padding: 8px;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # Instructions
        instructions = QLabel(
            "🖱️ Drag task bars to reschedule • ✏️ Edit tasks in table • ➕ Add/Remove tasks • 🔄 Auto-solve constraints"
        )
        instructions.setFont(QFont('Segoe UI', 9))
        instructions.setStyleSheet(f"color: {COLORS['text_light']}; padding: 3px;")
        instructions.setAlignment(Qt.AlignCenter)
        layout.addWidget(instructions)
        
        # Splitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left: Controls and task list
        left_panel = QWidget()
        left_layout = QVBoxLayout()
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        btn_add = QPushButton("➕ Add Task")
        btn_add.setFont(QFont('Segoe UI', 11, QFont.Bold))
        btn_add.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['success']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 15px 30px;
                min-height: 50px;
                max-height: 50px;
            }}
            QPushButton:hover {{ 
                background: {COLORS['accent']}; 
            }}
            QPushButton:pressed {{
                background: {COLORS['primary']};
            }}
        """)
        btn_add.clicked.connect(self.add_task)
        btn_layout.addWidget(btn_add)
        
        btn_clear = QPushButton("�️ Clear All")
        btn_clear.setFont(QFont('Segoe UI', 11, QFont.Bold))
        btn_clear.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['danger']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 15px 30px;
                min-height: 50px;
                max-height: 50px;
            }}
            QPushButton:hover {{ 
                background: {COLORS['warning']}; 
            }}
            QPushButton:pressed {{
                background: {COLORS['primary']};
            }}
        """)
        btn_clear.clicked.connect(self.clear_schedule)
        btn_layout.addWidget(btn_clear)
        
        left_layout.addLayout(btn_layout)
        
        # Algorithm selection buttons
        algo_group = QGroupBox("🔬 CSP Algorithms")
        algo_group.setFont(QFont('Segoe UI', 11, QFont.Bold))
        algo_layout = QHBoxLayout()
        
        btn_backtrack = QPushButton("� Backtracking")
        btn_backtrack.setFont(QFont('Segoe UI', 10, QFont.Bold))
        btn_backtrack.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['accent']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 12px 25px;
                min-height: 48px;
                max-height: 48px;
            }}
            QPushButton:hover {{ 
                background: {COLORS['secondary']}; 
            }}
            QPushButton:pressed {{
                background: {COLORS['primary']};
            }}
        """)
        btn_backtrack.clicked.connect(lambda: self.solve_schedule('backtracking'))
        algo_layout.addWidget(btn_backtrack)
        
        btn_forward = QPushButton("⚡ Forward Checking")
        btn_forward.setFont(QFont('Segoe UI', 10, QFont.Bold))
        btn_forward.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['primary']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 12px 25px;
                min-height: 48px;
                max-height: 48px;
            }}
            QPushButton:hover {{ 
                background: {COLORS['success']}; 
            }}
            QPushButton:pressed {{
                background: {COLORS['accent']};
            }}
        """)
        btn_forward.clicked.connect(lambda: self.solve_schedule('forward_checking'))
        algo_layout.addWidget(btn_forward)
        
        btn_ac3 = QPushButton("🎯 AC-3")
        btn_ac3.setFont(QFont('Segoe UI', 10, QFont.Bold))
        btn_ac3.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['warning']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 12px 25px;
                min-height: 48px;
                max-height: 48px;
            }}
            QPushButton:hover {{ 
                background: {COLORS['danger']}; 
            }}
            QPushButton:pressed {{
                background: {COLORS['primary']};
            }}
        """)
        btn_ac3.clicked.connect(lambda: self.solve_schedule('ac3'))
        algo_layout.addWidget(btn_ac3)
        
        algo_group.setLayout(algo_layout)
        left_layout.addWidget(algo_group)
        
        # Task table
        table_group = QGroupBox("📋 Tasks (Double-click to edit)")
        table_group.setFont(QFont('Segoe UI', 11, QFont.Bold))
        table_layout = QVBoxLayout()
        
        self.task_table = QTableWidget()
        self.task_table.setColumnCount(7)
        self.task_table.setHorizontalHeaderLabels([
            "ID", "Name", "Duration", "Priority", "Earliest", "Latest", "Dependencies"
        ])
        self.task_table.horizontalHeader().setStretchLastSection(True)
        self.task_table.setStyleSheet(f"""
            QTableWidget {{
                background: {COLORS['surface']};
                border: 1px solid {COLORS['border']};
                border-radius: 10px;
                font-family: 'Segoe UI';
            }}
            QHeaderView::section {{
                background: {COLORS['primary']};
                color: white;
                padding: 10px;
                border: none;
                font-weight: bold;
            }}
        """)
        self.task_table.cellDoubleClicked.connect(self.edit_task_at_row)
        table_layout.addWidget(self.task_table)
        
        table_group.setLayout(table_layout)
        left_layout.addWidget(table_group)
        
        left_panel.setLayout(left_layout)
        splitter.addWidget(left_panel)
        
        # Right: Gantt chart
        right_panel = QWidget()
        right_layout = QVBoxLayout()
        
        chart_label = QLabel("📊 Interactive Gantt Chart")
        chart_label.setFont(QFont('Segoe UI', 12, QFont.Bold))
        chart_label.setStyleSheet(f"color: {COLORS['primary']};")
        right_layout.addWidget(chart_label)
        
        self.gantt_chart = DynamicGanttChart()
        self.gantt_chart.setMinimumHeight(400)  # Ensure chart is visible
        self.gantt_chart.task_moved.connect(self.on_gantt_changed)
        right_layout.addWidget(self.gantt_chart, 1)  # Stretch to fill space
        
        # Status label
        self.status_label = QLabel("Ready")
        self.status_label.setFont(QFont('Segoe UI', 10))
        self.status_label.setStyleSheet(f"color: {COLORS['text_light']}; padding: 5px;")
        right_layout.addWidget(self.status_label)
        
        right_panel.setLayout(right_layout)
        splitter.addWidget(right_panel)
        
        # Set splitter proportions - give more space to the chart
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        splitter.setSizes([400, 600])  # Initial sizes
        
        layout.addWidget(splitter, 1)  # Stretch factor 1 to fill available space
        self.setLayout(layout)
    
    def create_default_tasks(self):
        """Create some default tasks"""
        default_tasks = [
            Task(1, "Team Meeting", 1, 4, [], 9, None),
            Task(2, "Code Review", 1, 3, [], None, None),
            Task(3, "Design Doc", 2, 5, [], None, None),
            Task(4, "Implementation", 2, 4, [3], None, None),
            Task(5, "Testing", 1, 4, [4], None, None),
        ]
        
        self.tasks = default_tasks
        self.next_task_id = 6
        self.update_table()
        # Don't auto-solve on startup - let user choose algorithm
    
    def update_table(self):
        """Update task table"""
        self.task_table.setRowCount(len(self.tasks))
        
        for i, task in enumerate(self.tasks):
            self.task_table.setItem(i, 0, QTableWidgetItem(str(task.id)))
            self.task_table.setItem(i, 1, QTableWidgetItem(task.name))
            self.task_table.setItem(i, 2, QTableWidgetItem(f"{task.duration}h"))
            self.task_table.setItem(i, 3, QTableWidgetItem(f"P{task.priority}"))
            self.task_table.setItem(i, 4, QTableWidgetItem(
                f"{task.earliest_start}:00" if task.earliest_start else "-"))
            self.task_table.setItem(i, 5, QTableWidgetItem(
                f"{task.latest_end}:00" if task.latest_end else "-"))
            self.task_table.setItem(i, 6, QTableWidgetItem(
                ", ".join(map(str, task.dependencies)) if task.dependencies else "-"))
    
    def add_task(self):
        """Add new task"""
        new_task = Task(self.next_task_id, f"New Task {self.next_task_id}", 1, 3, [], None, None)
        dialog = TaskEditorDialog(new_task, self.tasks, self)
        
        if dialog.exec_():
            data = dialog.get_task_data()
            new_task.name = data['name']
            new_task.duration = data['duration']
            new_task.priority = data['priority']
            new_task.earliest_start = data['earliest_start']
            new_task.latest_end = data['latest_end']
            new_task.dependencies = data['dependencies']
            
            self.tasks.append(new_task)
            self.next_task_id += 1
            self.update_table()
            self.gantt_chart.draw_chart(self.tasks)
            self.status_label.setText(f"✅ Added task: {new_task.name}")
    
    def edit_task_at_row(self, row, col):
        """Edit task from table"""
        if row >= len(self.tasks):
            return
        
        task = self.tasks[row]
        dialog = TaskEditorDialog(task, self.tasks, self)
        
        if dialog.exec_():
            data = dialog.get_task_data()
            task.name = data['name']
            task.duration = data['duration']
            task.priority = data['priority']
            task.earliest_start = data['earliest_start']
            task.latest_end = data['latest_end']
            task.dependencies = data['dependencies']
            
            self.update_table()
            self.solve_schedule()
            self.status_label.setText(f"✅ Updated task: {task.name}")
    
    def solve_schedule(self, algorithm='backtracking'):
        """Solve scheduling problem with specified algorithm and show optimal results"""
        if not self.tasks:
            self.status_label.setText("⚠️ No tasks to schedule")
            return
        
        # Algorithm names for display
        algo_names = {
            'backtracking': 'Backtracking',
            'forward_checking': 'Forward Checking',
            'ac3': 'AC-3'
        }
        algo_name = algo_names.get(algorithm, 'Backtracking')
        
        self.status_label.setText(f"🔄 Running {algo_name}...")
        QApplication.processEvents()  # Update UI
        
        solver = DynamicCSPScheduler(self.tasks)
        success = solver.solve(algorithm)
        
        if success:
            self.gantt_chart.draw_chart(self.tasks)
            self.status_label.setText(f"✅ {algo_name} found solution! {len(self.tasks)} tasks assigned")
            
            # Show detailed results popup with statistics
            popup = EnhancedScheduleResultsPopup(
                self.tasks, 
                solver, 
                algo_name,
                self
            )
            popup.exec_()
        else:
            self.status_label.setText(f"❌ {algo_name} found no solution. Try relaxing constraints.")
            QMessageBox.warning(self, "No Solution", 
                              f"{algo_name} could not find a valid schedule.\n\n" +
                              "Try:\n" +
                              "• Reducing task durations\n" +
                              "• Removing time constraints\n" +
                              "• Simplifying dependencies")
    
    def clear_schedule(self):
        """Clear all tasks"""
        reply = QMessageBox.question(self, "Clear All", 
                                    "Remove all tasks?",
                                    QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            self.tasks = []
            self.next_task_id = 1
            self.update_table()
            self.gantt_chart.draw_chart(self.tasks)
            self.status_label.setText("🗑️ All tasks cleared")
    
    def on_gantt_changed(self):
        """Called when Gantt chart is modified"""
        conflicts = self.gantt_chart.check_conflicts()
        
        if conflicts:
            self.status_label.setText("⚠️ " + conflicts[0])
        else:
            self.status_label.setText("✅ No conflicts")
        
        self.update_table()


def main():
    """Main function"""
    app = QApplication(sys.argv)
    
    window = QMainWindow()
    window.setWindowTitle("Dynamic Task Scheduling")
    window.setGeometry(100, 100, 1600, 900)
    window.setStyleSheet(f"background-color: {COLORS['background']};")
    
    tab = DynamicTaskSchedulingTab()
    window.setCentralWidget(tab)
    
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
