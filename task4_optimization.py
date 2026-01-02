"""
Task 4: FULLY DYNAMIC Schedule Optimization with Local Search
Implements Hill Climbing, Simulated Annealing, and Min-Conflicts
Features:
- ✅ Add/Edit/Delete tasks dynamically
- ✅ Double-click to edit tasks
- ✅ Customizable task parameters
- ✅ Real-time fitness visualization
- ✅ Algorithm comparison
Can run independently or as part of the main application
"""

import sys
import time
import random
import math
from copy import deepcopy
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QLabel, QTextEdit, QGroupBox, QSplitter,
                            QApplication, QMainWindow, QTableWidget, QTableWidgetItem,
                            QHeaderView, QProgressBar, QDialog, QFormLayout,
                            QSpinBox, QLineEdit, QListWidget, QDialogButtonBox,
                            QMessageBox, QCheckBox)
from PyQt5.QtCore import Qt, QTimer, QRectF, QPointF, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QPainter, QPen, QColor, QFont, QBrush, QLinearGradient, QPolygonF, QPainterPath, QRadialGradient

try:
    from config import COLORS, PADDING
    from task3_dynamic import Task
except ImportError:
    COLORS = {
        'primary': '#2C3E50', 'secondary': '#34495E', 'accent': '#3498DB',
        'accent_light': '#5DADE2', 'success': '#27AE60', 'warning': '#F39C12',
        'danger': '#E74C3C', 'background': '#ECF0F1', 'surface': '#FFFFFF',
        'text': '#2C3E50', 'text_light': '#7F8C8D', 'border': '#BDC3C7',
    }
    PADDING = 15
    
    class Task:
        def __init__(self, task_id, name, duration, priority=1, dependencies=None):
            self.id = task_id
            self.name = name
            self.duration = duration
            self.priority = priority
            self.dependencies = dependencies or []
            self.assigned_time = None


class OptimizationResultsPopup(QDialog):
    """Popup window for displaying optimization results"""
    
    def __init__(self, title, results_data, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(False)
        self.setMinimumSize(800, 600)
        
        self.setStyleSheet(f"""
            QDialog {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                           stop:0 {COLORS['surface']},
                                           stop:1 {COLORS['background']});
            }}
            QLabel {{
                color: {COLORS['text']};
                font-family: 'Segoe UI';
            }}
            QTextEdit {{
                background-color: {COLORS['surface']};
                border: 2px solid {COLORS['border']};
                border-radius: 15px;
                padding: 15px;
                font-family: 'Segoe UI';
                font-size: 11pt;
            }}
            QPushButton {{
                background-color: {COLORS['primary']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 15px 40px;
                font-family: 'Segoe UI';
                font-size: 12pt;
                font-weight: bold;
            
                min-height: 50px;
                max-height: 50px;}}
            QPushButton:hover {{
                background-color: {COLORS['accent']};
            }}
            QPushButton:pressed {{
                background-color: {COLORS['success']};
            }}
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Title
        title_label = QLabel(f"📊 {title}")
        title_label.setFont(QFont('Segoe UI', 18, QFont.Bold))
        title_label.setStyleSheet(f"color: {COLORS['primary']}; padding: 15px;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Results text
        text_widget = QTextEdit()
        text_widget.setReadOnly(True)
        text_widget.setText(results_data)
        text_widget.setFont(QFont('Segoe UI', 11))
        layout.addWidget(text_widget)
        
        # Close button
        btn_close = QPushButton("✓ Close")
        btn_close.setFont(QFont('Segoe UI', 12, QFont.Bold))
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, alignment=Qt.AlignCenter)
        
        self.setLayout(layout)
        
        # Fade-in animation
        self.setWindowOpacity(0)
        self.fade_animation = QPropertyAnimation(self, b"windowOpacity")
        self.fade_animation.setDuration(300)
        self.fade_animation.setStartValue(0)
        self.fade_animation.setEndValue(1)
        self.fade_animation.setEasingCurve(QEasingCurve.OutCubic)
    
    def showEvent(self, event):
        super().showEvent(event)
        self.fade_animation.start()


class TaskEditorDialog(QDialog):
    """Dialog to add/edit optimization tasks"""
    
    def __init__(self, task=None, all_tasks=None, parent=None):
        super().__init__(parent)
        self.task = task
        self.all_tasks = all_tasks or []
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("Edit Task" if self.task else "Add New Task")
        self.setModal(True)
        self.setFixedSize(500, 450)
        
        layout = QFormLayout()
        
        # Task name
        self.name_edit = QLineEdit(self.task.name if self.task else "")
        self.name_edit.setFont(QFont('Segoe UI', 10))
        self.name_edit.setPlaceholderText("Enter task name...")
        layout.addRow("Task Name:", self.name_edit)
        
        # Duration
        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(1, 24)
        self.duration_spin.setValue(self.task.duration if self.task else 3)
        self.duration_spin.setSuffix(" hours")
        self.duration_spin.setFont(QFont('Segoe UI', 10))
        layout.addRow("Duration:", self.duration_spin)
        
        # Priority
        self.priority_spin = QSpinBox()
        self.priority_spin.setRange(1, 5)
        self.priority_spin.setValue(self.task.priority if self.task else 3)
        self.priority_spin.setFont(QFont('Segoe UI', 10))
        layout.addRow("Priority (1-5):", self.priority_spin)
        
        # Dependencies
        dep_label = QLabel("Dependencies:")
        dep_label.setFont(QFont('Segoe UI', 10, QFont.Bold))
        layout.addRow(dep_label)
        
        self.dep_list = QListWidget()
        self.dep_list.setMaximumHeight(150)
        self.dep_list.setFont(QFont('Segoe UI', 9))
        
        # Add available tasks as dependencies
        for t in self.all_tasks:
            if self.task is None or t.id != self.task.id:
                item_text = f"{t.name} (ID: {t.id})"
                self.dep_list.addItem(item_text)
                item = self.dep_list.item(self.dep_list.count() - 1)
                item.setData(Qt.UserRole, t.id)
                
                # Check if already a dependency
                if self.task and t.id in self.task.dependencies:
                    item.setCheckState(Qt.Checked)
                else:
                    item.setCheckState(Qt.Unchecked)
        
        self.dep_list.setStyleSheet(f"""
            QListWidget {{
                background: {COLORS['surface']};
                border: 2px solid {COLORS['border']};
                border-radius: 8px;
                padding: 5px;
            }}
            QListWidget::item {{
                padding: 5px;
            }}
            QListWidget::item:checked {{
                background: {COLORS['accent_light']};
                color: white;
            }}
        """)
        layout.addRow(self.dep_list)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        button_box.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['accent']};
                color: white;
                border: none;
                border-radius: 20px;
                padding: 10px 25px;
                font-family: 'Segoe UI';
                font-weight: bold;
                min-width: 80px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['success']};
            }}
        """)
        layout.addRow(button_box)
        
        self.setLayout(layout)
        
        # Style the dialog
        self.setStyleSheet(f"""
            QDialog {{
                background: {COLORS['background']};
            }}
            QLabel {{
                color: {COLORS['text']};
                font-family: 'Segoe UI';
            }}
            QLineEdit, QSpinBox {{
                background: {COLORS['surface']};
                border: 2px solid {COLORS['border']};
                border-radius: 8px;
                padding: 8px;
                font-family: 'Segoe UI';
                color: {COLORS['text']};
            }}
            QLineEdit:focus, QSpinBox:focus {{
                border-color: {COLORS['accent']};
            }}
        """)
    
    def get_task_data(self):
        """Get task data from dialog"""
        name = self.name_edit.text().strip()
        duration = self.duration_spin.value()
        priority = self.priority_spin.value()
        
        # Get selected dependencies
        dependencies = []
        for i in range(self.dep_list.count()):
            item = self.dep_list.item(i)
            if item.checkState() == Qt.Checked:
                dependencies.append(item.data(Qt.UserRole))
        
        return name, duration, priority, dependencies


class Schedule:
    def __init__(self, tasks, workday_start=8, workday_end=18):
        self.tasks = tasks
        self.workday_start = workday_start
        self.workday_end = workday_end
        self.assignments = {}
        
    def assign(self, task_id, start_time):
        self.assignments[task_id] = start_time
    
    def get_assignment(self, task_id):
        return self.assignments.get(task_id)
    
    def copy(self):
        new_schedule = Schedule(self.tasks, self.workday_start, self.workday_end)
        new_schedule.assignments = dict(self.assignments)
        return new_schedule
    
    def random_initialization(self):
        for task in self.tasks:
            max_start = self.workday_end - task.duration
            if max_start >= self.workday_start:
                start_time = random.uniform(self.workday_start, max_start)
                self.assignments[task.id] = start_time



class ScheduleOptimizer:
    """Local search optimization for task schedules"""
    
    def __init__(self, tasks, workday_start=8, workday_end=18):
        self.tasks = {t.id: t for t in tasks}
        self.workday_start = workday_start
        self.workday_end = workday_end
        
        # Statistics
        self.iterations = 0
        self.improvements = 0
        self.execution_time = 0
        self.fitness_history = []
        
        self.best_schedule = None
        self.best_fitness = float('-inf')
        self.current_schedule = None
    
    def reset_stats(self):
        """Reset optimizer statistics"""
        self.iterations = 0
        self.improvements = 0
        self.execution_time = 0
        self.fitness_history = []
        self.best_schedule = None
        self.best_fitness = float('-inf')
    
    def calculate_fitness(self, schedule):
        """
        Calculate fitness of a schedule
        Returns: (fitness_score, conflict_count)
        Lower conflicts = higher fitness score
        """
        conflicts = 0
        
        # 1. Count unassigned tasks (high penalty)
        unassigned = 0
        for task in self.tasks.values():
            if task.id not in schedule.assignments:
                conflicts += 100
                unassigned += 1
        
        # 2. Check constraint violations
        overlap_conflicts = 0
        dependency_conflicts = 0
        bounds_conflicts = 0
        
        for task in self.tasks.values():
            if task.id not in schedule.assignments:
                continue
            
            start_time = schedule.assignments[task.id]
            end_time = start_time + task.duration
            
            # Out of bounds
            if start_time < self.workday_start or end_time > self.workday_end:
                conflicts += 50
                bounds_conflicts += 1
            
            # Check overlaps
            for other in self.tasks.values():
                if other.id == task.id or other.id not in schedule.assignments:
                    continue
                
                other_start = schedule.assignments[other.id]
                other_end = other_start + other.duration
                
                if not (end_time <= other_start or start_time >= other_end):
                    conflicts += 20  # Reduced from 30
                    overlap_conflicts += 1
            
            # Check dependencies
            for dep_id in task.dependencies:
                if dep_id in schedule.assignments:
                    dep_task = self.tasks[dep_id]
                    dep_end = schedule.assignments[dep_id] + dep_task.duration
                    if start_time < dep_end:
                        conflicts += 40
                        dependency_conflicts += 1
        
        # 3. Calculate idle time penalty (reduced impact)
        idle_time = 0
        if schedule.assignments:
            assigned_tasks = [(schedule.assignments[t.id], t) 
                            for t in self.tasks.values() if t.id in schedule.assignments]
            if len(assigned_tasks) > 1:
                assigned_tasks.sort(key=lambda x: x[0])
                
                for i in range(len(assigned_tasks) - 1):
                    current_end = assigned_tasks[i][0] + assigned_tasks[i][1].duration
                    next_start = assigned_tasks[i + 1][0]
                    idle = max(0, next_start - current_end)
                    idle_time += idle
                    conflicts += idle * 0.3  # Reduced from 0.5
        
        # Calculate fitness score (higher is better)
        # Perfect schedule = 10000, subtract conflicts
        max_score = 10000
        fitness_score = max(0, max_score - conflicts)
        
        return fitness_score
    
    def get_neighbors(self, schedule):
        """Generate neighbor schedules"""
        neighbors = []
        
        # Strategy 1: Move tasks
        for task in self.tasks.values():
            if task.id in schedule.assignments:
                for offset in [-0.5, 0.5, -1, 1, -2, 2]:
                    neighbor = schedule.copy()
                    new_time = schedule.assignments[task.id] + offset
                    if self.workday_start <= new_time <= self.workday_end - task.duration:
                        neighbor.assignments[task.id] = new_time
                        neighbors.append(neighbor)
        
        # Strategy 2: Swap tasks
        task_list = [t for t in self.tasks.values() if t.id in schedule.assignments]
        for i in range(min(len(task_list), 5)):
            for j in range(i + 1, min(i + 4, len(task_list))):
                neighbor = schedule.copy()
                t1, t2 = task_list[i], task_list[j]
                if t1.id in neighbor.assignments and t2.id in neighbor.assignments:
                    neighbor.assignments[t1.id], neighbor.assignments[t2.id] = \
                        neighbor.assignments[t2.id], neighbor.assignments[t1.id]
                    neighbors.append(neighbor)
        
        return neighbors
    
    def hill_climbing(self, max_iterations=1000, max_sideways=10):
        """Hill Climbing with sideways moves"""
        self.reset_stats()
        start_time = time.time()
        
        current = Schedule(list(self.tasks.values()), self.workday_start, self.workday_end)
        current.random_initialization()
        current_fitness = self.calculate_fitness(current)
        
        self.best_schedule = current.copy()
        self.best_fitness = current_fitness
        self.fitness_history.append(current_fitness)
        
        sideways_count = 0
        
        for iteration in range(max_iterations):
            self.iterations += 1
            
            neighbors = self.get_neighbors(current)
            if not neighbors:
                break
            
            best_neighbor = None
            best_neighbor_fitness = current_fitness
            
            for neighbor in neighbors:
                fitness = self.calculate_fitness(neighbor)
                if fitness > best_neighbor_fitness:
                    best_neighbor = neighbor
                    best_neighbor_fitness = fitness
            
            if best_neighbor is None:
                for neighbor in neighbors:
                    fitness = self.calculate_fitness(neighbor)
                    if fitness == current_fitness and sideways_count < max_sideways:
                        best_neighbor = neighbor
                        best_neighbor_fitness = fitness
                        sideways_count += 1
                        break
                
                if best_neighbor is None:
                    break
            else:
                sideways_count = 0
                self.improvements += 1
            
            current = best_neighbor
            current_fitness = best_neighbor_fitness
            self.fitness_history.append(current_fitness)
            
            if current_fitness > self.best_fitness:
                self.best_schedule = current.copy()
                self.best_fitness = current_fitness
        
        self.execution_time = time.time() - start_time
        self.current_schedule = current
        
        stats = {
            'final_fitness': self.best_fitness,
            'iterations': self.iterations,
            'time_taken': self.execution_time,
            'improvements': self.improvements,
            'plateaus': sideways_count,
            'fitness_history': self.fitness_history
        }
        return self.best_schedule, stats

    
    def simulated_annealing(self, max_iterations=1000, initial_temp=100, cooling_rate=0.95):
        """Simulated Annealing with cooling schedule"""
        self.reset_stats()
        start_time = time.time()
        
        current = Schedule(list(self.tasks.values()), self.workday_start, self.workday_end)
        current.random_initialization()
        current_fitness = self.calculate_fitness(current)
        
        self.best_schedule = current.copy()
        self.best_fitness = current_fitness
        self.fitness_history.append(current_fitness)
        
        temperature = initial_temp
        
        for iteration in range(max_iterations):
            self.iterations += 1
            
            neighbors = self.get_neighbors(current)
            if not neighbors:
                break
            
            neighbor = random.choice(neighbors)
            neighbor_fitness = self.calculate_fitness(neighbor)
            
            delta = neighbor_fitness - current_fitness
            
            if delta > 0:
                current = neighbor
                current_fitness = neighbor_fitness
                self.improvements += 1
            else:
                probability = math.exp(delta / temperature)
                if random.random() < probability:
                    current = neighbor
                    current_fitness = neighbor_fitness
            
            self.fitness_history.append(current_fitness)
            
            if current_fitness > self.best_fitness:
                self.best_schedule = current.copy()
                self.best_fitness = current_fitness
            
            temperature *= cooling_rate
            if temperature < 0.01:
                break
        
        self.execution_time = time.time() - start_time
        self.current_schedule = current
        
        stats = {
            'final_fitness': self.best_fitness,
            'iterations': self.iterations,
            'time_taken': self.execution_time,
            'improvements': self.improvements,
            'plateaus': 0,
            'fitness_history': self.fitness_history
        }
        return self.best_schedule, stats
    
    def min_conflicts(self, max_iterations=1000):
        """Min-Conflicts heuristic for CSP repair"""
        self.reset_stats()
        start_time = time.time()
        
        current = Schedule(list(self.tasks.values()), self.workday_start, self.workday_end)
        current.random_initialization()
        current_fitness = self.calculate_fitness(current)
        
        self.best_schedule = current.copy()
        self.best_fitness = current_fitness
        self.fitness_history.append(current_fitness)
        
        for iteration in range(max_iterations):
            self.iterations += 1
            
            # Find tasks with conflicts
            conflicted_tasks = []
            for task in self.tasks.values():
                if task.id not in current.assignments:
                    continue
                
                start_time = current.assignments[task.id]
                end_time = start_time + task.duration
                
                has_conflict = False
                
                if start_time < self.workday_start or end_time > self.workday_end:
                    has_conflict = True
                
                for other in self.tasks.values():
                    if other.id == task.id or other.id not in current.assignments:
                        continue
                    other_start = current.assignments[other.id]
                    other_end = other_start + other.duration
                    if not (end_time <= other_start or start_time >= other_end):
                        has_conflict = True
                        break
                
                for dep_id in task.dependencies:
                    if dep_id in current.assignments:
                        dep_end = current.assignments[dep_id] + self.tasks[dep_id].duration
                        if start_time < dep_end:
                            has_conflict = True
                            break
                
                if has_conflict:
                    conflicted_tasks.append(task)
            
            if not conflicted_tasks:
                break
            
            task = random.choice(conflicted_tasks)
            
            best_time = current.assignments[task.id]
            min_conflicts_count = float('inf')
            
            for _ in range(20):
                test_time = random.uniform(self.workday_start, 
                                          self.workday_end - task.duration)
                
                conflicts = 0
                test_end = test_time + task.duration
                
                if test_time < self.workday_start or test_end > self.workday_end:
                    conflicts += 1
                
                for other in self.tasks.values():
                    if other.id == task.id or other.id not in current.assignments:
                        continue
                    other_start = current.assignments[other.id]
                    other_end = other_start + other.duration
                    if not (test_end <= other_start or test_time >= other_end):
                        conflicts += 1
                
                for dep_id in task.dependencies:
                    if dep_id in current.assignments:
                        dep_end = current.assignments[dep_id] + self.tasks[dep_id].duration
                        if test_time < dep_end:
                            conflicts += 1
                
                if conflicts < min_conflicts_count:
                    min_conflicts_count = conflicts
                    best_time = test_time
            
            current.assignments[task.id] = best_time
            current_fitness = self.calculate_fitness(current)
            self.fitness_history.append(current_fitness)
            
            if current_fitness > self.best_fitness:
                self.best_schedule = current.copy()
                self.best_fitness = current_fitness
                self.improvements += 1
        
        self.execution_time = time.time() - start_time
        self.current_schedule = current
        
        stats = {
            'final_fitness': self.best_fitness,
            'iterations': self.iterations,
            'time_taken': self.execution_time,
            'improvements': self.improvements,
            'plateaus': 0,
            'fitness_history': self.fitness_history
        }
        return self.best_schedule, stats



class ProgressChart(QWidget):
    """Animated chart showing optimization progress"""
    
    def __init__(self):
        super().__init__()
        self.data_points = []
        self.setMinimumSize(400, 250)
    
    def set_data(self, data_points):
        """Set the fitness history data"""
        self.data_points = data_points
        self.update()
    
    def paintEvent(self, event):
        """Draw ultra-modern, professional progress chart"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        
        # Modern gradient background
        bg_gradient = QLinearGradient(0, 0, 0, self.height())
        bg_gradient.setColorAt(0, QColor(250, 251, 252))
        bg_gradient.setColorAt(1, QColor(240, 242, 245))
        painter.fillRect(self.rect(), bg_gradient)
        
        if len(self.data_points) < 2:
            # Modern empty state
            painter.setFont(QFont('Segoe UI', 14, QFont.Bold))
            painter.setPen(QPen(QColor(COLORS['text_light'])))
            text_rect = self.rect()
            painter.drawText(text_rect.adjusted(0, -20, 0, -20), Qt.AlignCenter, "🚀 Optimization Not Started")
            painter.setFont(QFont('Segoe UI', 11))
            painter.drawText(text_rect.adjusted(0, 20, 0, 20), Qt.AlignCenter, 
                           "Run an algorithm to see real-time progress")
            return
        
        margin = 50
        chart_width = self.width() - 2 * margin
        chart_height = self.height() - 2 * margin
        
        min_fitness = min(self.data_points)
        max_fitness = max(self.data_points)
        fitness_range = max_fitness - min_fitness if max_fitness != min_fitness else 1
        
        # Draw modern title with badge
        painter.setFont(QFont('Segoe UI', 13, QFont.Bold))
        painter.setPen(QPen(QColor(COLORS['primary'])))
        title_text = f"📈 Fitness Evolution • {len(self.data_points)} Iterations"
        painter.drawText(margin, 25, title_text)
        
        # Draw value range labels
        painter.setFont(QFont('Segoe UI', 9))
        painter.setPen(QPen(QColor(COLORS['text_light'])))
        painter.drawText(5, margin + 10, f"{int(max_fitness)}")
        painter.drawText(5, self.height() - margin, f"{int(min_fitness)}")
        
        # Draw modern grid with subtle lines
        painter.setPen(QPen(QColor(220, 220, 230, 150), 1, Qt.DashLine))
        for i in range(1, 5):
            y = margin + (chart_height * i / 5)
            painter.drawLine(margin, int(y), self.width() - margin, int(y))
        
        # Draw vertical grid
        x_step = chart_width / max(len(self.data_points) - 1, 1)
        for i in range(0, len(self.data_points), max(1, len(self.data_points) // 10)):
            x = margin + i * x_step
            painter.drawLine(int(x), margin, int(x), self.height() - margin)
        
        # Calculate points
        points = []
        for i, fitness in enumerate(self.data_points):
            x = margin + i * x_step
            y_normalized = (fitness - min_fitness) / fitness_range
            y = self.height() - margin - (y_normalized * chart_height)
            points.append(QPointF(x, y))
        
        # Draw area gradient under the line (glassmorphism effect)
        if len(points) > 1:
            area_path = QPainterPath()
            area_path.moveTo(points[0].x(), self.height() - margin)
            for point in points:
                area_path.lineTo(point)
            area_path.lineTo(points[-1].x(), self.height() - margin)
            area_path.closeSubpath()
            
            area_gradient = QLinearGradient(0, margin, 0, self.height() - margin)
            area_gradient.setColorAt(0, QColor(52, 152, 219, 80))
            area_gradient.setColorAt(1, QColor(52, 152, 219, 20))
            painter.fillPath(area_path, area_gradient)
        
        # Draw main line with modern gradient
        if len(points) > 1:
            line_gradient = QLinearGradient(margin, 0, self.width() - margin, 0)
            line_gradient.setColorAt(0, QColor(COLORS['accent']))
            line_gradient.setColorAt(0.5, QColor(COLORS['success']))
            line_gradient.setColorAt(1, QColor(COLORS['warning']))
            
            painter.setPen(QPen(QBrush(line_gradient), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            
            for i in range(len(points) - 1):
                painter.drawLine(points[i], points[i + 1])
        
        # Draw modern data points with glow effect
        for i, point in enumerate(points[::max(1, len(points) // 30)]):
            # Outer glow
            glow_gradient = QRadialGradient(point, 8)
            accent_color = QColor(COLORS['accent'])
            accent_glow = QColor(accent_color)
            accent_glow.setAlpha(100)
            accent_fade = QColor(accent_color)
            accent_fade.setAlpha(0)
            glow_gradient.setColorAt(0, accent_glow)
            glow_gradient.setColorAt(1, accent_fade)
            painter.setBrush(glow_gradient)
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(point, 8, 8)
            
            # Inner dot
            painter.setBrush(QBrush(QColor(COLORS['accent'])))
            painter.setPen(QPen(QColor('white'), 2))
            painter.drawEllipse(point, 4, 4)
        
        # Highlight best point
        if points:
            best_idx = self.data_points.index(max(self.data_points))
            if best_idx < len(points):
                best_point = points[best_idx]
                
                # Pulsing circle for best
                for radius in [15, 12, 9]:
                    painter.setPen(QPen(QColor(46, 204, 113, 255 - radius * 10), 2))
                    painter.setBrush(Qt.NoBrush)
                    painter.drawEllipse(best_point, radius, radius)
                
                # Best point marker
                painter.setBrush(QBrush(QColor(46, 204, 113)))
                painter.setPen(QPen(QColor('white'), 2))
                painter.drawEllipse(best_point, 6, 6)
                
                # Label
                painter.setFont(QFont('Segoe UI', 9, QFont.Bold))
                painter.setPen(QPen(QColor(46, 204, 113)))
                label_text = f"★ Best: {int(max(self.data_points))}"
                painter.drawText(int(best_point.x()) - 30, int(best_point.y()) - 15, label_text)
        
        # Draw axes with modern style
        painter.setPen(QPen(QColor(COLORS['primary']), 2))
        painter.drawLine(margin, margin, margin, self.height() - margin)
        painter.drawLine(margin, self.height() - margin, 
                        self.width() - margin, self.height() - margin)
        
        # Draw iteration labels
        painter.setFont(QFont('Segoe UI', 9))
        painter.setPen(QPen(QColor(COLORS['text'])))
        painter.drawText(margin - 5, self.height() - margin + 20, "0")
        painter.drawText(self.width() - margin - 10, self.height() - margin + 20, 
                        str(len(self.data_points)))
        
        # Draw stats box (modern card)
        stats_x, stats_y = self.width() - 180, 45
        stats_width, stats_height = 160, 80
        
        # Card shadow
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(0, 0, 0, 30))
        painter.drawRoundedRect(stats_x + 3, stats_y + 3, stats_width, stats_height, 10, 10)
        
        # Card background
        painter.setBrush(QColor(255, 255, 255, 240))
        painter.setPen(QPen(QColor(COLORS['border']), 1))
        painter.drawRoundedRect(stats_x, stats_y, stats_width, stats_height, 10, 10)
        
        # Stats content
        painter.setFont(QFont('Segoe UI', 9, QFont.Bold))
        painter.setPen(QPen(QColor(COLORS['primary'])))
        painter.drawText(stats_x + 10, stats_y + 20, "📊 Statistics")
        
        painter.setFont(QFont('Segoe UI', 8))
        painter.setPen(QPen(QColor(COLORS['text'])))
        painter.drawText(stats_x + 10, stats_y + 40, f"Best: {int(max(self.data_points))}")
        painter.drawText(stats_x + 10, stats_y + 55, f"Current: {int(self.data_points[-1])}")
        painter.drawText(stats_x + 10, stats_y + 70, f"Avg: {int(sum(self.data_points)/len(self.data_points))}")
        
        improvement = ((self.data_points[-1] - self.data_points[0]) / max(self.data_points[0], 1)) * 100
        color = QColor(46, 204, 113) if improvement > 0 else QColor(231, 76, 60)
        painter.setPen(QPen(color))
        painter.drawText(stats_x + 10, stats_y + 95, f"Δ {improvement:+.1f}%")
        painter.drawText(5, margin, f"{max_fitness:.0f}")
        painter.drawText(margin - 20, self.height() - margin + 20, "0")
        painter.drawText(self.width() - margin - 20, self.height() - margin + 20, 
                        f"{len(self.data_points)}")



class OptimizationTab(QWidget):
    """Main tab for schedule optimization algorithms"""
    
    def __init__(self):
        super().__init__()
        self.tasks = []
        self.optimizer = None
        self.current_schedule = None
        self.algorithm_results = {}
        self.init_ui()
        self.show_initial_instructions()
    
    def create_sample_tasks(self):
        """Create sample tasks for optimization"""
        tasks_data = [
            ("Install Traffic Lights", 4, 3, [], None, None),
            ("Road Repair Main St", 6, 2, [], (9, 17), None),
            ("Deploy Sensors", 3, 4, ["Install Traffic Lights"], None, None),
            ("Network Setup", 5, 3, [], (10, 15), None),
            ("Build Bus Stop A", 4, 2, ["Road Repair Main St"], None, None),
            ("Build Bus Stop B", 4, 2, ["Road Repair Main St"], None, None),
            ("Smart Lighting Install", 3, 3, ["Network Setup"], None, None),
            ("System Integration", 8, 5, ["Deploy Sensors", "Network Setup", "Smart Lighting Install"], None, None),
        ]
        
        self.tasks = []
        for i, (name, duration, priority, deps, time_window, resource) in enumerate(tasks_data):
            task = Task(i, name, duration, priority, deps, time_window, resource)
            self.tasks.append(task)
        
        self.optimizer = ScheduleOptimizer(self.tasks)
    
    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # Header
        header = QLabel("🔧 Task 4: Schedule Optimization Using Local Search")
        header.setFont(QFont('Arial', 16, QFont.Bold))
        header.setStyleSheet(f"color: {COLORS['primary']}; padding: 10px;")
        layout.addWidget(header)
        
        desc = QLabel(
            "Optimize task schedules using Hill Climbing, Simulated Annealing, and Min-Conflicts algorithms.\n"
            "Compare algorithm performance and visualize fitness progress."
        )
        desc.setFont(QFont('Arial', 10))
        desc.setStyleSheet(f"color: {COLORS['text_light']}; padding: 5px;")
        desc.setWordWrap(True)
        layout.addWidget(desc)
        
        # Task Management Panel
        task_mgmt_panel = QHBoxLayout()
        
        btn_add_task = QPushButton("➕ Add Task")
        btn_add_task.setFont(QFont('Arial', 10, QFont.Bold))
        btn_add_task.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['success']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 12px 25px;
                min-height: 48px;
                max-height: 48px;
            }}
            QPushButton:hover {{
                background: {COLORS['accent']};
            }}
        """)
        btn_add_task.clicked.connect(self.add_task)
        task_mgmt_panel.addWidget(btn_add_task)
        
        btn_clear_tasks = QPushButton("🗑️ Clear All Tasks")
        btn_clear_tasks.setFont(QFont('Arial', 10, QFont.Bold))
        btn_clear_tasks.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['danger']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 12px 25px;
                min-height: 48px;
                max-height: 48px;
            }}
            QPushButton:hover {{
                background: {COLORS['warning']};
            }}
        """)
        btn_clear_tasks.clicked.connect(self.clear_tasks)
        task_mgmt_panel.addWidget(btn_clear_tasks)
        
        btn_load_default = QPushButton("🔄 Load Default Tasks")
        btn_load_default.setFont(QFont('Arial', 10, QFont.Bold))
        btn_load_default.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['secondary']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 12px 25px;
                min-height: 48px;
                max-height: 48px;
            }}
            QPushButton:hover {{
                background: {COLORS['accent']};
            }}
        """)
        btn_load_default.clicked.connect(self.load_default_tasks)
        task_mgmt_panel.addWidget(btn_load_default)
        
        task_mgmt_panel.addStretch()
        layout.addLayout(task_mgmt_panel)
        
        # Control panel
        control_panel = QHBoxLayout()
        
        btn_hill = QPushButton("🏔️ Hill Climbing")
        btn_hill.setFont(QFont('Arial', 11))
        btn_hill.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['primary']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 15px 30px;
                font-weight: bold;
            
                min-height: 50px;
                max-height: 50px;}}
            QPushButton:hover {{
                background: {COLORS['secondary']};
            }}
            QPushButton:pressed {{
                background: {COLORS['accent']};
            }}
        """)
        btn_hill.clicked.connect(lambda: self.run_algorithm('hill_climbing'))
        control_panel.addWidget(btn_hill)
        
        btn_sa = QPushButton("🌡️ Simulated Annealing")
        btn_sa.setFont(QFont('Arial', 11))
        btn_sa.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['warning']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 15px 30px;
                font-weight: bold;
            
                min-height: 50px;
                max-height: 50px;}}
            QPushButton:hover {{
                background: {COLORS['accent']};
            }}
            QPushButton:pressed {{
                background: {COLORS['primary']};
            }}
        """)
        btn_sa.clicked.connect(lambda: self.run_algorithm('simulated_annealing'))
        control_panel.addWidget(btn_sa)
        
        btn_mc = QPushButton("⚙️ Min-Conflicts")
        btn_mc.setFont(QFont('Arial', 11))
        btn_mc.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['success']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 15px 30px;
                font-weight: bold;
            
                min-height: 50px;
                max-height: 50px;}}
            QPushButton:hover {{
                background: {COLORS['danger']};
            }}
            QPushButton:pressed {{
                background: {COLORS['primary']};
            }}
        """)
        btn_mc.clicked.connect(lambda: self.run_algorithm('min_conflicts'))
        control_panel.addWidget(btn_mc)
        
        btn_compare = QPushButton("📊 Compare All")
        btn_compare.setFont(QFont('Arial', 11))
        btn_compare.setStyleSheet(f"""
            QPushButton {{
                background: {COLORS['accent']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 15px 30px;
                font-weight: bold;
            
                min-height: 50px;
                max-height: 50px;}}
            QPushButton:hover {{
                background: {COLORS['primary']};
            }}
            QPushButton:pressed {{
                background: {COLORS['success']};
            }}
        """)
        btn_compare.clicked.connect(self.compare_algorithms)
        control_panel.addWidget(btn_compare)
        
        layout.addLayout(control_panel)
        
        # Visualization panel
        viz_layout = QHBoxLayout()
        
        # Left: Progress chart
        chart_group = QGroupBox("Fitness Progress")
        chart_group.setFont(QFont('Arial', 10, QFont.Bold))
        chart_group.setStyleSheet(f"""
            QGroupBox {{
                color: {COLORS['text']};
                border: 2px solid {COLORS['border']};
                border-radius: 8px;
                margin-top: 10px;
                padding: 15px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }}
        """)
        chart_layout = QVBoxLayout()
        self.chart = ProgressChart()
        self.chart.setMinimumSize(400, 300)  # Ensure chart is visible
        chart_layout.addWidget(self.chart)
        chart_group.setLayout(chart_layout)
        viz_layout.addWidget(chart_group, 2)
        
        # Right: Schedule table
        schedule_group = QGroupBox("Optimized Schedule")
        schedule_group.setFont(QFont('Arial', 10, QFont.Bold))
        schedule_group.setStyleSheet(f"""
            QGroupBox {{
                color: {COLORS['text']};
                border: 2px solid {COLORS['border']};
                border-radius: 8px;
                margin-top: 10px;
                padding: 15px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }}
        """)
        schedule_layout = QVBoxLayout()
        self.schedule_table = QTableWidget()
        self.schedule_table.setColumnCount(5)  # Added ID column
        self.schedule_table.setHorizontalHeaderLabels(["ID", "Task", "Duration", "Priority", "Dependencies"])
        self.schedule_table.horizontalHeader().setStretchLastSection(True)
        self.schedule_table.cellDoubleClicked.connect(self.edit_task_at_row)  # Enable editing
        self.schedule_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.schedule_table.setStyleSheet(f"""
            QTableWidget {{
                background: {COLORS['surface']};
                border: 1px solid {COLORS['border']};
                gridline-color: {COLORS['border']};
            }}
            QHeaderView::section {{
                background: {COLORS['primary']};
                color: white;
                padding: 8px;
                border: none;
                font-weight: bold;
            }}
            QTableWidget::item:hover {{
                background: {COLORS['accent_light']};
            }}
        """)
        schedule_layout.addWidget(self.schedule_table)
        schedule_group.setLayout(schedule_layout)
        viz_layout.addWidget(schedule_group, 1)
        
        layout.addLayout(viz_layout, 2)
        
        # Comparison table
        comp_group = QGroupBox("Algorithm Comparison")
        comp_group.setFont(QFont('Arial', 10, QFont.Bold))
        comp_group.setStyleSheet(f"""
            QGroupBox {{
                color: {COLORS['text']};
                border: 2px solid {COLORS['border']};
                border-radius: 8px;
                margin-top: 10px;
                padding: 15px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }}
        """)
        comp_layout = QVBoxLayout()
        self.comparison_table = QTableWidget()
        self.comparison_table.setColumnCount(6)
        self.comparison_table.setHorizontalHeaderLabels([
            "Algorithm", "Final Fitness", "Iterations", "Time (s)", "Improvements", "Plateaus"
        ])
        self.comparison_table.horizontalHeader().setStretchLastSection(True)
        self.comparison_table.setStyleSheet(f"""
            QTableWidget {{
                background: {COLORS['surface']};
                border: 1px solid {COLORS['border']};
                gridline-color: {COLORS['border']};
            }}
            QHeaderView::section {{
                background: {COLORS['secondary']};
                color: white;
                padding: 8px;
                border: none;
                font-weight: bold;
            }}
        """)
        comp_layout.addWidget(self.comparison_table)
        comp_group.setLayout(comp_layout)
        layout.addWidget(comp_group, 1)
        
        self.setLayout(layout)
    
    def show_initial_instructions(self):
        """Show initial instructions with all tasks"""
        self.load_default_tasks()
    
    def update_task_table(self):
        """Update task table display"""
        self.schedule_table.setRowCount(len(self.tasks))
        for i, task in enumerate(self.tasks):
            self.schedule_table.setItem(i, 0, QTableWidgetItem(str(task.id)))
            self.schedule_table.setItem(i, 1, QTableWidgetItem(task.name))
            self.schedule_table.setItem(i, 2, QTableWidgetItem(f"{task.duration}h"))
            self.schedule_table.setItem(i, 3, QTableWidgetItem(f"P{task.priority}"))
            deps = ", ".join([str(d) for d in task.dependencies]) if task.dependencies else "-"
            self.schedule_table.setItem(i, 4, QTableWidgetItem(deps))
    
    def load_default_tasks(self):
        """Load default sample tasks"""
        self.create_sample_tasks()
        self.update_task_table()
    
    def add_task(self):
        """Add new task"""
        new_id = max([t.id for t in self.tasks], default=-1) + 1
        new_task = Task(new_id, f"New Task {new_id}", 3, 3, [])
        
        dialog = TaskEditorDialog(new_task, self.tasks, self)
        if dialog.exec_() == QDialog.Accepted:
            name, duration, priority, dependencies = dialog.get_task_data()
            if name:
                new_task.name = name
                new_task.duration = duration
                new_task.priority = priority
                new_task.dependencies = dependencies
                self.tasks.append(new_task)
                self.update_task_table()
    
    def edit_task_at_row(self, row, column):
        """Edit task when double-clicked"""
        if row < len(self.tasks):
            task = self.tasks[row]
            dialog = TaskEditorDialog(task, self.tasks, self)
            if dialog.exec_() == QDialog.Accepted:
                name, duration, priority, dependencies = dialog.get_task_data()
                if name:
                    task.name = name
                    task.duration = duration
                    task.priority = priority
                    task.dependencies = dependencies
                    self.update_task_table()
    
    def clear_tasks(self):
        """Clear all tasks"""
        reply = QMessageBox.question(self, "Clear All Tasks",
                                    "Are you sure you want to remove all tasks?",
                                    QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.tasks = []
            self.update_task_table()
            self.chart.clear_data()
            self.comparison_table.setRowCount(0)
    
    def run_algorithm(self, algorithm_name):
        """Run selected optimization algorithm"""
        if not self.tasks:
            QMessageBox.warning(self, "No Tasks", "Please add some tasks first!")
            return
        
        # Recreate optimizer with current tasks
        self.optimizer = ScheduleOptimizer(self.tasks)
        
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        if algorithm_name == 'hill_climbing':
            schedule, stats = self.optimizer.hill_climbing()
            display_name = "Hill Climbing"
        elif algorithm_name == 'simulated_annealing':
            schedule, stats = self.optimizer.simulated_annealing()
            display_name = "Simulated Annealing"
        elif algorithm_name == 'min_conflicts':
            schedule, stats = self.optimizer.min_conflicts()
            display_name = "Min-Conflicts"
        
        self.current_schedule = schedule
        self.algorithm_results[algorithm_name] = (schedule, stats)
        
        QApplication.restoreOverrideCursor()
        
        self.display_results(display_name, schedule, stats)
    
    def display_results(self, algorithm_name, schedule, stats):
        """Display optimization results in popup window"""
        # Update progress chart
        self.chart.set_data(stats['fitness_history'])
        
        # Update schedule table
        self.update_schedule_table(schedule)
        
        # Update comparison table with single result
        self.comparison_table.setRowCount(1)
        self.comparison_table.setItem(0, 0, QTableWidgetItem(algorithm_name))
        self.comparison_table.setItem(0, 1, QTableWidgetItem(f"{stats['final_fitness']:.1f}"))
        self.comparison_table.setItem(0, 2, QTableWidgetItem(str(stats['iterations'])))
        self.comparison_table.setItem(0, 3, QTableWidgetItem(f"{stats['time_taken']:.2f}"))
        self.comparison_table.setItem(0, 4, QTableWidgetItem(str(stats['improvements'])))
        self.comparison_table.setItem(0, 5, QTableWidgetItem(str(stats.get('plateaus', 0))))
        
        # Create popup results
        result_text = f"{'='*60}\n"
        result_text += f"Algorithm: {algorithm_name}\n"
        result_text += f"{'='*60}\n\n"
        
        result_text += f"📊 Performance Metrics:\n"
        result_text += f"  • Final Fitness: {stats['final_fitness']:.1f}\n"
        result_text += f"  • Iterations: {stats['iterations']}\n"
        result_text += f"  • Improvements: {stats['improvements']}\n"
        result_text += f"  • Plateaus: {stats.get('plateaus', 0)}\n"
        result_text += f"  • Execution Time: {stats['time_taken']:.2f} seconds\n\n"
        
        result_text += f"📋 Optimized Schedule:\n"
        assignments = []
        for task_id in range(len(self.tasks)):
            time_slot = schedule.get_assignment(task_id)
            if time_slot is not None:
                task = self.tasks[task_id]
                assignments.append((task, time_slot, time_slot + task.duration))
        
        assignments.sort(key=lambda x: x[1])
        
        for task, start, end in assignments:
            result_text += f"  {task.name}: {start}:00 - {end}:00 (Priority {task.priority})\n"
        
        result_text += f"\n✅ Optimization Complete!"
        
        # Show popup
        popup = OptimizationResultsPopup(f"{algorithm_name} Results", result_text, self)
        popup.show()
    
    def update_schedule_table(self, schedule):
        """Update schedule table with assignments"""
        assignments = []
        for task_id in range(len(self.tasks)):
            time_slot = schedule.get_assignment(task_id)
            if time_slot is not None:
                task = self.tasks[task_id]
                assignments.append((task, time_slot, time_slot + task.duration))
        
        assignments.sort(key=lambda x: x[1])
        
        self.schedule_table.setRowCount(len(assignments))
        for i, (task, start, end) in enumerate(assignments):
            self.schedule_table.setItem(i, 0, QTableWidgetItem(task.name))
            self.schedule_table.setItem(i, 1, QTableWidgetItem(f"{start}:00"))
            self.schedule_table.setItem(i, 2, QTableWidgetItem(f"{end}:00"))
            self.schedule_table.setItem(i, 3, QTableWidgetItem(f"P{task.priority}"))
    
    def compare_algorithms(self):
        """Run all algorithms and compare"""
        if not self.tasks:
            QMessageBox.warning(self, "No Tasks", "Please add some tasks first!")
            return
        
        # Recreate optimizer with current tasks
        self.optimizer = ScheduleOptimizer(self.tasks)
        
        QApplication.setOverrideCursor(Qt.WaitCursor)
        
        algorithms = [
            ('hill_climbing', 'Hill Climbing'),
            ('simulated_annealing', 'Simulated Annealing'),
            ('min_conflicts', 'Min-Conflicts')
        ]
        
        results = []
        for algo_key, algo_name in algorithms:
            if algo_key == 'hill_climbing':
                schedule, stats = self.optimizer.hill_climbing()
            elif algo_key == 'simulated_annealing':
                schedule, stats = self.optimizer.simulated_annealing()
            elif algo_key == 'min_conflicts':
                schedule, stats = self.optimizer.min_conflicts()
            
            results.append((algo_name, schedule, stats))
            self.algorithm_results[algo_key] = (schedule, stats)
        
        QApplication.restoreOverrideCursor()
        
        # Display best result
        best_result = max(results, key=lambda x: x[2]['final_fitness'])
        self.current_schedule = best_result[1]
        self.chart.set_data(best_result[2]['fitness_history'])
        self.update_schedule_table(best_result[1])
        
        # Update comparison table
        self.comparison_table.setRowCount(len(results))
        for i, (algo_name, schedule, stats) in enumerate(results):
            self.comparison_table.setItem(i, 0, QTableWidgetItem(algo_name))
            self.comparison_table.setItem(i, 1, QTableWidgetItem(f"{stats['final_fitness']:.1f}"))
            self.comparison_table.setItem(i, 2, QTableWidgetItem(str(stats['iterations'])))
            self.comparison_table.setItem(i, 3, QTableWidgetItem(f"{stats['time_taken']:.2f}"))
            self.comparison_table.setItem(i, 4, QTableWidgetItem(str(stats['improvements'])))
            self.comparison_table.setItem(i, 5, QTableWidgetItem(str(stats.get('plateaus', 0))))



def main():
    """Main function for standalone execution"""
    app = QApplication(sys.argv)
    
    window = QMainWindow()
    window.setWindowTitle("Smart City Schedule Optimization")
    window.setGeometry(100, 100, 1400, 900)
    
    # Set background
    window.setStyleSheet(f"background-color: {COLORS['background']};")
    
    # Create and set main widget
    main_widget = OptimizationTab()
    window.setCentralWidget(main_widget)
    
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
