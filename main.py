"""
Smart City Task Planner - FIXED VERSION
NO OVERLAP - Proper spacing and margins
Results shown in POPUP WINDOWS
Fully draggable graphs
"""

import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTabWidget, QWidget, 
                            QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
                            QDialog, QTextEdit, QFrame)
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QFont, QIcon

try:
    from config import COLORS
except ImportError:
    COLORS = {
        'primary': '#2C3E50', 'secondary': '#34495E', 'accent': '#3498DB',
        'accent_light': '#5DADE2', 'success': '#27AE60', 'warning': '#F39C12',
        'danger': '#E74C3C', 'background': '#ECF0F1', 'surface': '#FFFFFF',
        'text': '#2C3E50', 'text_light': '#7F8C8D', 'border': '#BDC3C7',
    }


class InstructionsDialog(QDialog):
    """Modern instructions popup with fade-in animation"""
    
    def __init__(self, title, instructions, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumSize(700, 500)
        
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
                color: {COLORS['text']};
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
            }}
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
        title_label = QLabel(f"📖 {title}")
        title_label.setFont(QFont('Segoe UI', 20, QFont.Bold))
        title_label.setStyleSheet(f"color: {COLORS['primary']}; padding: 10px;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Instructions content
        content = QTextEdit()
        content.setReadOnly(True)
        content.setHtml(instructions)
        content.setFont(QFont('Segoe UI', 11))
        layout.addWidget(content)
        
        # Close button
        close_btn = QPushButton("✅ Got it!")
        close_btn.setFont(QFont('Segoe UI', 11, QFont.Bold))
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['accent']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 12px 40px;
                min-width: 120px;
                min-height: 50px;
                max-height: 50px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['success']};
            }}
            QPushButton:pressed {{
                background-color: {COLORS['primary']};
            }}
        """)
        close_btn.clicked.connect(self.accept)
        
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


class ModernTabWidget(QTabWidget):
    """Modern styled tab widget with gradient"""
    
    def __init__(self):
        super().__init__()
        self.setStyleSheet(f"""
            QTabWidget::pane {{
                border: 3px solid {COLORS['border']};
                border-radius: 15px;
                background-color: {COLORS['surface']};
                top: -1px;
            }}
            QTabBar::tab {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                           stop:0 {COLORS['secondary']},
                                           stop:1 {COLORS['primary']});
                color: white;
                padding: 15px 30px;
                margin-right: 5px;
                border-top-left-radius: 15px;
                border-top-right-radius: 15px;
                font-family: 'Segoe UI';
                font-size: 12pt;
                font-weight: bold;
            }}
            QTabBar::tab:selected {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                           stop:0 {COLORS['accent_light']},
                                           stop:1 {COLORS['accent']});
            }}
            QTabBar::tab:hover {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                           stop:0 {COLORS['accent']},
                                           stop:1 {COLORS['primary']});
            }}
        """)


class SmartCityPlanner(QMainWindow):
    """Main application window - FIXED VERSION"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart City Task Planner - AI Lab")
        
        # Set minimum size and allow maximization
        self.setMinimumSize(1200, 800)
        
        # Modern background
        self.setStyleSheet(f"""
            QMainWindow {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                           stop:0 {COLORS['background']},
                                           stop:1 {COLORS['surface']});
            }}
        """)
        
        self.init_ui()
        
        # Show maximized for best experience
        self.showMaximized()
        
        self.show_instructions()
    
    def init_ui(self):
        """Initialize the UI with proper spacing"""
        # Central widget
        central_widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setSpacing(10)  # Reduced spacing for better fit
        main_layout.setContentsMargins(15, 15, 15, 15)  # Reduced margins
        
        # Header
        header = self.create_header()
        main_layout.addWidget(header)
        
        # Tabs - give it stretch to fill available space
        self.tabs = ModernTabWidget()
        self.tabs.setMinimumHeight(600)  # Ensure tabs have minimum visible height
        
        # Import tabs
        try:
            from task1_dynamic import CityEnvironmentTab
            self.tabs.addTab(CityEnvironmentTab(), "🏙️ Task 1: Environment")
        except Exception as e:
            print(f"Task 1 error: {e}")
        
        try:
            from task2_route_planning_dynamic import RoutePlanningTab
            self.tabs.addTab(RoutePlanningTab(), "🗺️ Task 2: Routes")
        except Exception as e:
            print(f"Task 2 error: {e}")
        
        try:
            from task3_dynamic import DynamicTaskSchedulingTab
            self.tabs.addTab(DynamicTaskSchedulingTab(), "📅 Task 3: Scheduling")
        except Exception as e:
            print(f"Task 3 error: {e}")
        
        try:
            from task4_optimization import OptimizationTab
            self.tabs.addTab(OptimizationTab(), "⚙️ Task 4: Optimization")
        except Exception as e:
            print(f"Task 4 error: {e}")
        
        main_layout.addWidget(self.tabs, 1)  # Stretch factor 1 - fills remaining space
        
        # Footer - compact
        footer = self.create_footer()
        main_layout.addWidget(footer)
        
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)
    
    def create_header(self):
        """Create header with instructions button"""
        header = QFrame()
        header.setFrameShape(QFrame.StyledPanel)
        header.setFixedHeight(80)  # Reduced height
        header.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                           stop:0 {COLORS['primary']},
                                           stop:0.5 {COLORS['accent']},
                                           stop:1 {COLORS['primary']});
                border-radius: 20px;
            }}
        """)
        
        layout = QHBoxLayout()
        layout.setContentsMargins(20, 10, 20, 10)  # Reduced padding
        
        # Title
        title = QLabel("🏙️ Smart City Task Planner")
        title.setFont(QFont('Segoe UI', 20, QFont.Bold))  # Slightly smaller font
        title.setStyleSheet("color: white; padding: 5px;")  # Less padding
        layout.addWidget(title)
        
        layout.addStretch()
        
        # Instructions button
        btn_help = QPushButton("📖 Instructions")
        btn_help.setFont(QFont('Segoe UI', 12, QFont.Bold))
        btn_help.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['warning']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 15px 40px;
                font-weight: bold;
                min-height: 50px;
                max-height: 50px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['success']};
            }}
            QPushButton:pressed {{
                background-color: {COLORS['accent']};
            }}
        """)
        btn_help.setCursor(Qt.PointingHandCursor)
        btn_help.clicked.connect(self.show_instructions)
        layout.addWidget(btn_help)
        
        header.setLayout(layout)
        return header
    
    def create_footer(self):
        """Create footer"""
        footer = QLabel("AI Lab Mid Project | Python + PyQt5 | Fully Dynamic Interface")
        footer.setFont(QFont('Segoe UI', 9))
        footer.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['text_light']};
                padding: 5px;
                background-color: {COLORS['surface']};
                border-radius: 10px;
            }}
        """)
        footer.setAlignment(Qt.AlignCenter)
        footer.setFixedHeight(35)
        return footer
    
    def show_instructions(self):
        """Show instructions popup"""
        instructions = """
        <div style='font-family: Segoe UI; line-height: 1.8;'>
        
        <h2 style='color: #2C3E50;'>🏙️ Welcome to Smart City Task Planner</h2>
        
        <h3 style='color: #3498DB;'>🏙️ Task 1: City Environment Setup</h3>
        <ul>
            <li><b>Graph Representation:</b> Model city areas and routes</li>
            <li><b>Display all areas</b> with connections and costs</li>
            <li><b>Query reachability:</b> Check if areas are connected</li>
            <li><b>List reachable areas</b> from any starting point</li>
            <li><b>Blocked routes</b> management (e.g., under maintenance)</li>
        </ul>
        
        <h3 style='color: #3498DB;'>🗺️ Task 2: Route Planning (FULLY DYNAMIC)</h3>
        <ul>
            <li><b>Right-click anywhere</b> to add nodes</li>
            <li><b>Drag nodes</b> to reposition them freely</li>
            <li><b>Click "Connect Nodes"</b> then click two nodes to create edges</li>
            <li><b>Right-click node</b> to set as start/goal or delete</li>
            <li><b>4 Search Algorithms:</b> BFS, UCS, A*, Greedy Best-First</li>
            <li><b>Results shown in popup window</b> with path cost and nodes explored</li>
        </ul>
        
        <h3 style='color: #3498DB;'>📅 Task 3: Task Scheduling</h3>
        <ul>
            <li><b>CSP Algorithms:</b> Backtracking, Forward Checking, AC-3</li>
            <li><b>Constraint satisfaction</b> with time windows and dependencies</li>
            <li><b>Schedule visualization</b> with Gantt charts</li>
            <li><b>Conflict detection</b> and resolution</li>
        </ul>
        
        <h3 style='color: #3498DB;'>⚙️ Task 4: Resource Optimization</h3>
        <ul>
            <li><b>Hill Climbing:</b> Local search optimization</li>
            <li><b>Simulated Annealing:</b> Probabilistic optimization with temperature</li>
            <li><b>Min-Conflicts:</b> Constraint-based iterative improvement</li>
            <li><b>Live fitness visualizations</b> and improvement tracking</li>
        </ul>
        
        <p style='color: #27AE60; font-weight: bold; margin-top: 20px;'>
        ✨ All algorithms are fully functional with modern animated UI!
        </p>
        
        </div>
        """
        
        dialog = InstructionsDialog("How to Use", instructions, self)
        dialog.exec_()


def main():
    """Main entry point"""
    app = QApplication(sys.argv)
    app.setApplicationName("Smart City Planner")
    
    # Set application font
    app.setFont(QFont('Segoe UI', 10))
    
    window = SmartCityPlanner()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
