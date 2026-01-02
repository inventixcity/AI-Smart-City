"""
Task 2: FULLY DYNAMIC Route Planning with Custom Graph Builder
- Create custom graphs
- Drag nodes anywhere
- Add/remove nodes and edges
- Results shown in popup windows
- Professional modern UI
"""

import sys
import heapq
import math
import time
from collections import deque
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QLabel, QGroupBox, QSplitter, QTableWidget,
                            QTableWidgetItem, QHeaderView, QApplication,
                            QMainWindow, QInputDialog, QMessageBox, QDialog,
                            QTextEdit, QGraphicsView, QGraphicsScene,
                            QGraphicsEllipseItem, QGraphicsLineItem,
                            QGraphicsTextItem, QGraphicsItem, QMenu)
from PyQt5.QtCore import Qt, QTimer, QPointF, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QPainter, QColor, QFont, QPen, QBrush, QLinearGradient

try:
    from config import COLORS
except ImportError:
    COLORS = {
        'primary': '#2C3E50', 'secondary': '#34495E', 'accent': '#3498DB',
        'success': '#27AE60', 'warning': '#F39C12', 'danger': '#E74C3C',
        'background': '#ECF0F1', 'surface': '#FFFFFF', 'text': '#2C3E50',
        'text_light': '#7F8C8D', 'border': '#BDC3C7',
    }


class DraggableGraphNode(QGraphicsEllipseItem):
    """Fully draggable node that can be placed anywhere"""
    
    def __init__(self, x, y, label, radius=30, node_type='default'):
        super().__init__(-radius, -radius, radius*2, radius*2)
        self.label = label
        self.node_type = node_type
        self.radius = radius
        self.edges = []
        
        self.setPos(x, y)
        self.setFlag(QGraphicsItem.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, True)
        
        # Set colors based on type
        colors = {
            'start': COLORS['success'],
            'goal': COLORS['danger'],
            'path': COLORS['warning'],
            'visited': COLORS['accent'],
            'default': COLORS['primary']
        }
        
        base_color = QColor(colors.get(node_type, colors['default']))
        gradient = QLinearGradient(0, -radius, 0, radius)
        gradient.setColorAt(0, base_color.lighter(140))
        gradient.setColorAt(1, base_color.darker(120))
        
        self.setBrush(QBrush(gradient))
        self.setPen(QPen(QColor(COLORS['border']), 3))
        self.setZValue(10)
        
        # Add text label
        self.text_item = QGraphicsTextItem(str(label), self)
        self.text_item.setDefaultTextColor(Qt.white)
        font = QFont('Segoe UI', 12, QFont.Bold)
        self.text_item.setFont(font)
        
        text_rect = self.text_item.boundingRect()
        self.text_item.setPos(-text_rect.width() / 2, -text_rect.height() / 2)
    
    def add_edge(self, edge):
        self.edges.append(edge)
    
    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange:
            for edge in self.edges:
                edge.update_position()
        return super().itemChange(change, value)
    
    def contextMenuEvent(self, event):
        """Show context menu on right-click"""
        menu = QMenu()
        
        if self.node_type == 'default':
            set_start = menu.addAction("🟢 Set as Start")
            set_goal = menu.addAction("🔴 Set as Goal")
        elif self.node_type == 'start':
            reset_action = menu.addAction("⚪ Reset to Default")
        elif self.node_type == 'goal':
            reset_action = menu.addAction("⚪ Reset to Default")
        
        delete_action = menu.addAction("🗑️ Delete Node")
        
        action = menu.exec_(event.screenPos())
        
        if action == delete_action:
            self.scene().node_deleted.emit(self)
        elif self.node_type == 'default':
            if action == set_start:
                # Reset any existing start node
                for label, node in self.scene().views()[0].nodes.items():
                    if node.node_type == 'start' and node != self:
                        node.set_node_type('default')
                self.set_node_type('start')
            elif action == set_goal:
                # Reset any existing goal node
                for label, node in self.scene().views()[0].nodes.items():
                    if node.node_type == 'goal' and node != self:
                        node.set_node_type('default')
                self.set_node_type('goal')
        elif action and hasattr(self, 'reset_action'):
            self.set_node_type('default')
    
    def set_node_type(self, node_type):
        """Change node type and update appearance"""
        self.node_type = node_type
        
        colors = {
            'start': COLORS['success'],
            'goal': COLORS['danger'],
            'path': COLORS['warning'],
            'visited': COLORS['accent'],
            'default': COLORS['primary']
        }
        
        base_color = QColor(colors.get(node_type, colors['default']))
        gradient = QLinearGradient(0, -self.radius, 0, self.radius)
        gradient.setColorAt(0, base_color.lighter(140))
        gradient.setColorAt(1, base_color.darker(120))
        
        self.setBrush(QBrush(gradient))


class DraggableGraphEdge(QGraphicsLineItem):
    """Edge that updates when nodes move"""
    
    def __init__(self, node1, node2, cost=1.0):
        super().__init__()
        self.node1 = node1
        self.node2 = node2
        self.cost = cost
        
        self.setPen(QPen(QColor(COLORS['border']), 4))
        self.setZValue(1)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        
        node1.add_edge(self)
        node2.add_edge(self)
        
        # Add cost label BEFORE update_position
        self.cost_label = QGraphicsTextItem(f"{cost:.1f}")
        self.cost_label.setDefaultTextColor(QColor(COLORS['text']))
        font = QFont('Segoe UI', 10, QFont.Bold)
        self.cost_label.setFont(font)
        self.cost_label.setZValue(5)
        
        self.update_position()
    
    def update_position(self):
        p1 = self.node1.scenePos()
        p2 = self.node2.scenePos()
        self.setLine(p1.x(), p1.y(), p2.x(), p2.y())
        
        # Update cost label position
        mid_x = (p1.x() + p2.x()) / 2
        mid_y = (p1.y() + p2.y()) / 2
        self.cost_label.setPos(mid_x - 10, mid_y - 15)
    
    def contextMenuEvent(self, event):
        """Context menu to edit edge cost"""
        menu = QMenu()
        
        edit_cost = menu.addAction("✏️ Edit Cost")
        delete_edge = menu.addAction("🗑️ Delete Edge")
        
        action = menu.exec_(event.screenPos())
        
        if action == delete_edge:
            self.scene().edge_deleted.emit(self)
        elif action == edit_cost:
            from PyQt5.QtWidgets import QInputDialog
            cost, ok = QInputDialog.getDouble(None, "Edit Edge Cost",
                                             f"Enter new cost for edge:",
                                             value=self.cost, min=0.1, decimals=1)
            if ok:
                self.cost = cost
                self.cost_label.setPlainText(f"{cost:.1f}")


class CustomGraphScene(QGraphicsScene):
    """Custom scene with signals for node/edge operations"""
    
    node_deleted = pyqtSignal(object)
    edge_deleted = pyqtSignal(object)
    node_selected = pyqtSignal(object)
    
    def __init__(self):
        super().__init__()
        self.setSceneRect(0, 0, 1200, 700)


class InteractiveGraphView(QGraphicsView):
    """Fully interactive graph editor"""
    
    def __init__(self):
        super().__init__()
        self.scene = CustomGraphScene()
        self.setScene(self.scene)
        
        self.nodes = {}
        self.edges = []
        self.selected_node = None
        self.connecting_mode = False
        self.first_node = None
        
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setDragMode(QGraphicsView.NoDrag)  # Allow free dragging
        
        self.setStyleSheet(f"""
            QGraphicsView {{
                background-color: {COLORS['surface']};
                border: 3px solid {COLORS['border']};
                border-radius: 20px;
            }}
        """)
        
        self.zoom_level = 1.0
        
        # Connect signals
        self.scene.node_deleted.connect(self.delete_node)
        self.scene.edge_deleted.connect(self.delete_edge)
    
    def wheelEvent(self, event):
        """Zoom with mouse wheel"""
        factor = 1.15
        
        if event.angleDelta().y() > 0:
            self.scale(factor, factor)
            self.zoom_level *= factor
        else:
            self.scale(1/factor, 1/factor)
            self.zoom_level /= factor
        
        if self.zoom_level < 0.3:
            self.resetTransform()
            self.zoom_level = 1.0
        elif self.zoom_level > 3.0:
            self.resetTransform()
            self.scale(3.0, 3.0)
            self.zoom_level = 3.0
    
    def mousePressEvent(self, event):
        """Handle mouse clicks"""
        if event.button() == Qt.RightButton and not self.connecting_mode:
            # Right-click to add node
            pos = self.mapToScene(event.pos())
            self.add_node_at(pos.x(), pos.y())
        elif event.button() == Qt.LeftButton and self.connecting_mode:
            # Left-click to select nodes for connecting
            item = self.itemAt(event.pos())
            if item and (isinstance(item, DraggableGraphNode) or 
                        (item.parentItem() and isinstance(item.parentItem(), DraggableGraphNode))):
                node = item if isinstance(item, DraggableGraphNode) else item.parentItem()
                self.handle_connection_click(node)
        else:
            super().mousePressEvent(event)
    
    def add_node_at(self, x, y):
        """Add a new node at specific position"""
        label, ok = QInputDialog.getText(None, "Add Node", "Enter node label:")
        if ok and label:
            if label in self.nodes:
                QMessageBox.warning(None, "Duplicate", "Node already exists!")
                return
            
            node = DraggableGraphNode(x, y, label)
            self.scene.addItem(node)
            self.scene.addItem(node.text_item)
            self.nodes[label] = node
    
    def add_node(self, x, y, label, node_type='default'):
        """Add node programmatically"""
        if label in self.nodes:
            return self.nodes[label]
        
        node = DraggableGraphNode(x, y, label, 30, node_type)
        self.scene.addItem(node)
        self.scene.addItem(node.text_item)
        self.nodes[label] = node
        return node
    
    def add_edge(self, label1, label2):
        """Add edge between two nodes"""
        if label1 not in self.nodes or label2 not in self.nodes:
            return
        
        node1 = self.nodes[label1]
        node2 = self.nodes[label2]
        
        # Calculate distance as cost
        p1 = node1.scenePos()
        p2 = node2.scenePos()
        dx = p2.x() - p1.x()
        dy = p2.y() - p1.y()
        cost = math.sqrt(dx*dx + dy*dy) / 50  # Normalize
        
        edge = DraggableGraphEdge(node1, node2, cost)
        self.scene.addItem(edge)
        self.scene.addItem(edge.cost_label)
        self.edges.append(edge)
    
    def start_connecting_mode(self):
        """Enable connection mode"""
        self.connecting_mode = True
        self.first_node = None
        self.setDragMode(QGraphicsView.NoDrag)
    
    def stop_connecting_mode(self):
        """Disable connection mode"""
        self.connecting_mode = False
        self.first_node = None
    
    def handle_connection_click(self, node):
        """Handle node selection for connecting"""
        if self.first_node is None:
            self.first_node = node
            node.setPen(QPen(QColor(COLORS['warning']), 5))
        else:
            if self.first_node != node:
                self.add_edge(self.first_node.label, node.label)
            self.first_node.setPen(QPen(QColor(COLORS['border']), 3))
            self.first_node = None
    
    def delete_node(self, node):
        """Delete a node and its edges"""
        # Remove edges
        for edge in node.edges[:]:
            if edge in self.edges:
                self.edges.remove(edge)
            if edge.cost_label.scene():
                self.scene.removeItem(edge.cost_label)
            self.scene.removeItem(edge)
        
        # Remove node
        if node.label in self.nodes:
            del self.nodes[node.label]
        self.scene.removeItem(node.text_item)
        self.scene.removeItem(node)
    
    def delete_edge(self, edge):
        """Delete an edge"""
        if edge in self.edges:
            self.edges.remove(edge)
        if edge.cost_label and edge.cost_label.scene():
            self.scene.removeItem(edge.cost_label)
        if edge.scene():
            self.scene.removeItem(edge)
    
    def clear_graph(self):
        """Clear all nodes and edges"""
        self.scene.clear()
        self.nodes.clear()
        self.edges.clear()


class ResultsPopupWindow(QDialog):
    """Modern popup for displaying algorithm results"""
    
    def __init__(self, title, results_data, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(False)  # Non-modal so multiple can be open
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
            QTableWidget {{
                background-color: {COLORS['surface']};
                border: 2px solid {COLORS['border']};
                border-radius: 15px;
                font-family: 'Segoe UI';
                font-size: 11pt;
            }}
            QHeaderView::section {{
                background: {COLORS['primary']};
                color: white;
                padding: 12px;
                font-weight: bold;
                border: none;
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
        
        # Results table
        table = QTableWidget()
        table.setColumnCount(2)
        table.setHorizontalHeaderLabels(["Metric", "Value"])
        table.horizontalHeader().setStretchLastSection(True)
        table.setRowCount(len(results_data))
        
        for i, (key, value) in enumerate(results_data.items()):
            table.setItem(i, 0, QTableWidgetItem(str(key)))
            table.setItem(i, 1, QTableWidgetItem(str(value)))
        
        layout.addWidget(table)
        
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


class PathFinder:
    """Path finding algorithms"""
    
    def __init__(self, graph_view):
        self.graph_view = graph_view
    
    def get_neighbors(self, node_label):
        """Get neighbors with costs"""
        neighbors = []
        node = self.graph_view.nodes.get(node_label)
        if not node:
            return neighbors
        
        for edge in node.edges:
            other = edge.node2 if edge.node1 == node else edge.node1
            cost = edge.cost
            neighbors.append((other.label, cost))
        
        return neighbors
    
    def bfs(self, start, goal):
        """Breadth-First Search"""
        if start not in self.graph_view.nodes or goal not in self.graph_view.nodes:
            return None, [], 0
        
        queue = deque([(start, [start])])
        visited = {start}
        nodes_explored = 0
        
        while queue:
            current, path = queue.popleft()
            nodes_explored += 1
            
            if current == goal:
                return path, list(visited), nodes_explored
            
            for neighbor, _ in self.get_neighbors(current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))
        
        return None, list(visited), nodes_explored
    
    def ucs(self, start, goal):
        """Uniform Cost Search (Dijkstra)"""
        if start not in self.graph_view.nodes or goal not in self.graph_view.nodes:
            return None, [], 0
        
        pq = [(0, start, [start])]
        visited = set()
        nodes_explored = 0
        
        while pq:
            cost, current, path = heapq.heappop(pq)
            
            if current in visited:
                continue
            
            visited.add(current)
            nodes_explored += 1
            
            if current == goal:
                return path, list(visited), nodes_explored
            
            for neighbor, edge_cost in self.get_neighbors(current):
                if neighbor not in visited:
                    new_cost = cost + edge_cost
                    heapq.heappush(pq, (new_cost, neighbor, path + [neighbor]))
        
        return None, list(visited), nodes_explored
    
    def astar(self, start, goal):
        """A* Search"""
        if start not in self.graph_view.nodes or goal not in self.graph_view.nodes:
            return None, [], 0
        
        def heuristic(n1, n2):
            # Validate both nodes exist
            if n1 not in self.graph_view.nodes or n2 not in self.graph_view.nodes:
                return float('inf')
            p1 = self.graph_view.nodes[n1].scenePos()
            p2 = self.graph_view.nodes[n2].scenePos()
            dx = p2.x() - p1.x()
            dy = p2.y() - p1.y()
            return math.sqrt(dx*dx + dy*dy) / 50
        
        pq = [(heuristic(start, goal), 0, start, [start])]
        visited = set()
        nodes_explored = 0
        
        while pq:
            _, cost, current, path = heapq.heappop(pq)
            
            if current in visited:
                continue
            
            visited.add(current)
            nodes_explored += 1
            
            if current == goal:
                return path, list(visited), nodes_explored
            
            for neighbor, edge_cost in self.get_neighbors(current):
                if neighbor not in visited and neighbor in self.graph_view.nodes:
                    new_cost = cost + edge_cost
                    f_score = new_cost + heuristic(neighbor, goal)
                    heapq.heappush(pq, (f_score, new_cost, neighbor, path + [neighbor]))
        
        return None, list(visited), nodes_explored
    
    def greedy(self, start, goal):
        """Greedy Best-First Search"""
        if start not in self.graph_view.nodes or goal not in self.graph_view.nodes:
            return None, [], 0
        
        def heuristic(n1, n2):
            # Validate both nodes exist
            if n1 not in self.graph_view.nodes or n2 not in self.graph_view.nodes:
                return float('inf')
            p1 = self.graph_view.nodes[n1].scenePos()
            p2 = self.graph_view.nodes[n2].scenePos()
            dx = p2.x() - p1.x()
            dy = p2.y() - p1.y()
            return math.sqrt(dx*dx + dy*dy) / 50
        
        pq = [(heuristic(start, goal), start, [start])]
        visited = set()
        nodes_explored = 0
        
        while pq:
            _, current, path = heapq.heappop(pq)
            
            if current in visited:
                continue
            
            visited.add(current)
            nodes_explored += 1
            
            if current == goal:
                return path, list(visited), nodes_explored
            
            for neighbor, _ in self.get_neighbors(current):
                if neighbor not in visited and neighbor in self.graph_view.nodes:
                    h_score = heuristic(neighbor, goal)
                    heapq.heappush(pq, (h_score, neighbor, path + [neighbor]))
        
        return None, list(visited), nodes_explored


class RoutePlanningTab(QWidget):
    """Fully dynamic route planning with custom graph builder"""
    
    def __init__(self):
        super().__init__()
        self.start_node = None
        self.goal_node = None
        self.init_ui()
        self.create_default_graph()
    
    def init_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(15, 15, 15, 15)
        
        # Header
        header = QWidget()
        header.setFixedHeight(70)  # Reduced height
        header.setStyleSheet(f"""
            QWidget {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                           stop:0 {COLORS['primary']},
                                           stop:1 {COLORS['accent']});
                border-radius: 20px;
            }}
        """)
        
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(20, 10, 20, 10)  # Reduced padding
        
        title = QLabel("🗺️ Dynamic Route Planning - Custom Graph Builder")
        title.setFont(QFont('Segoe UI', 16, QFont.Bold))  # Smaller font
        title.setStyleSheet("color: white;")
        header_layout.addWidget(title)
        
        header.setLayout(header_layout)
        main_layout.addWidget(header)
        
        # Instructions
        instructions = QLabel(
            "🖱️ Right-click to add nodes • Drag nodes anywhere • "
            "Click 'Connect Nodes' then click two nodes • Right-click node to delete"
        )
        instructions.setFont(QFont('Segoe UI', 10))
        instructions.setStyleSheet(f"color: {COLORS['text_light']}; padding: 5px;")
        instructions.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(instructions)
        
        # Main content
        content = QHBoxLayout()
        
        # Left panel - Controls
        left_panel = QWidget()
        left_panel.setFixedWidth(280)
        left_layout = QVBoxLayout()
        left_layout.setSpacing(15)
        
        # Graph controls
        graph_group = QGroupBox("🎨 Graph Builder")
        graph_group.setFont(QFont('Segoe UI', 11, QFont.Bold))
        graph_layout = QVBoxLayout()
        
        btn_connect = QPushButton("🔗 Connect Nodes")
        btn_connect.setFont(QFont('Segoe UI', 11, QFont.Bold))
        btn_connect.setStyleSheet(self.get_button_style(COLORS['success']))
        btn_connect.clicked.connect(self.toggle_connect_mode)
        graph_layout.addWidget(btn_connect)
        self.btn_connect = btn_connect
        
        btn_clear = QPushButton("🗑️ Clear Graph")
        btn_clear.setFont(QFont('Segoe UI', 11, QFont.Bold))
        btn_clear.setStyleSheet(self.get_button_style(COLORS['danger']))
        btn_clear.clicked.connect(self.clear_graph)
        graph_layout.addWidget(btn_clear)
        
        btn_default = QPushButton("🔄 Load Default")
        btn_default.setFont(QFont('Segoe UI', 11, QFont.Bold))
        btn_default.setStyleSheet(self.get_button_style(COLORS['secondary']))
        btn_default.clicked.connect(self.create_default_graph)
        graph_layout.addWidget(btn_default)
        
        graph_group.setLayout(graph_layout)
        left_layout.addWidget(graph_group)
        
        # Algorithm controls
        algo_group = QGroupBox("🚀 Algorithms")
        algo_group.setFont(QFont('Segoe UI', 11, QFont.Bold))
        algo_layout = QVBoxLayout()
        
        algorithms = [
            ("BFS", COLORS['accent']),
            ("UCS", COLORS['success']),
            ("A*", COLORS['warning']),
            ("Greedy", COLORS['secondary']),
        ]
        
        for algo, color in algorithms:
            btn = QPushButton(f"▶️ Run {algo}")
            btn.setFont(QFont('Segoe UI', 11, QFont.Bold))
            btn.setStyleSheet(self.get_button_style(color))
            btn.clicked.connect(lambda checked, a=algo.lower().replace('*', 'star'): self.run_algorithm(a))
            algo_layout.addWidget(btn)
        
        algo_group.setLayout(algo_layout)
        left_layout.addWidget(algo_group)
        
        left_layout.addStretch()
        left_panel.setLayout(left_layout)
        content.addWidget(left_panel)
        
        # Right panel - Graph view
        self.graph_view = InteractiveGraphView()
        self.graph_view.setMinimumSize(600, 400)  # Ensure graph is visible
        content.addWidget(self.graph_view, stretch=3)  # More space for graph
        
        main_layout.addLayout(content, 1)  # Stretch factor to fill space
        
        # Status
        self.status_label = QLabel("Ready - Right-click to add nodes")
        self.status_label.setFont(QFont('Segoe UI', 10))
        self.status_label.setStyleSheet(f"color: {COLORS['text_light']}; padding: 8px;")
        main_layout.addWidget(self.status_label)
        
        self.setLayout(main_layout)
    
    def get_button_style(self, color):
        """Generate button stylesheet"""
        hover = QColor(color).lighter(115).name()
        return f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 12px 25px;
                font-weight: bold;
            
                min-height: 50px;
                max-height: 50px;}}
            QPushButton:hover {{
                background-color: {hover};
            }}
        """
    
    def create_default_graph(self):
        """Create default graph"""
        self.graph_view.clear_graph()
        
        positions = [
            (150, 150, 'A', 'start'),
            (350, 100, 'B', 'default'),
            (350, 250, 'C', 'default'),
            (550, 150, 'D', 'default'),
            (750, 100, 'E', 'default'),
            (750, 250, 'F', 'goal'),
        ]
        
        for x, y, label, node_type in positions:
            self.graph_view.add_node(x, y, label, node_type)
            if node_type == 'start':
                self.start_node = label
            elif node_type == 'goal':
                self.goal_node = label
        
        connections = [
            ('A', 'B'), ('A', 'C'), ('B', 'D'),
            ('C', 'D'), ('D', 'E'), ('D', 'F'), ('E', 'F')
        ]
        
        for n1, n2 in connections:
            self.graph_view.add_edge(n1, n2)
        
        self.status_label.setText("✅ Default graph loaded")
    
    def toggle_connect_mode(self):
        """Toggle connection mode"""
        if self.graph_view.connecting_mode:
            self.graph_view.stop_connecting_mode()
            self.btn_connect.setText("🔗 Connect Nodes")
            self.status_label.setText("Connection mode disabled")
        else:
            self.graph_view.start_connecting_mode()
            self.btn_connect.setText("⏸️ Stop Connecting")
            self.status_label.setText("Click two nodes to connect them")
    
    def clear_graph(self):
        """Clear the graph"""
        reply = QMessageBox.question(self, "Clear Graph",
                                    "Remove all nodes and edges?",
                                    QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.graph_view.clear_graph()
            self.status_label.setText("Graph cleared")
    
    def run_algorithm(self, algorithm):
        """Run pathfinding algorithm and show results in popup"""
        # Find start and goal nodes
        start = goal = None
        for label, node in self.graph_view.nodes.items():
            if node.node_type == 'start':
                start = label
            elif node.node_type == 'goal':
                goal = label
        
        if not start or not goal:
            QMessageBox.warning(self, "Missing Nodes",
                              "Please set start (green) and goal (red) nodes!\n\n"
                              "Right-click a node and select from menu.")
            return
        
        pathfinder = PathFinder(self.graph_view)
        
        start_time = time.time()
        
        if algorithm == 'bfs':
            path, visited, explored = pathfinder.bfs(start, goal)
        elif algorithm == 'ucs':
            path, visited, explored = pathfinder.ucs(start, goal)
        elif algorithm == 'astar':
            path, visited, explored = pathfinder.astar(start, goal)
        elif algorithm == 'greedy':
            path, visited, explored = pathfinder.greedy(start, goal)
        
        elapsed = time.time() - start_time
        
        # Highlight path on graph
        self.highlight_path(path if path else [])
        
        # Show results in popup
        if path:
            # Calculate total path cost
            total_cost = 0
            for i in range(len(path) - 1):
                for neighbor, cost in pathfinder.get_neighbors(path[i]):
                    if neighbor == path[i + 1]:
                        total_cost += cost
                        break
            
            results = {
                "Algorithm": algorithm.upper(),
                "Path Found": " → ".join(path),
                "Path Length": len(path),
                "Total Cost": f"{total_cost:.2f}",
                "Nodes Explored": explored,
                "Nodes Visited": len(visited),
                "Time Taken": f"{elapsed*1000:.2f} ms",
                "Success": "✅ Yes"
            }
            
            popup = ResultsPopupWindow(f"{algorithm.upper()} Results", results, self)
            popup.show()
            
            self.status_label.setText(f"✅ Path found: {' → '.join(path)} | Cost: {total_cost:.2f}")
        else:
            QMessageBox.information(self, "No Path",
                                  f"No path found from {start} to {goal}")
            self.status_label.setText("❌ No path found")
    
    def highlight_path(self, path):
        """Highlight the path on the graph"""
        # Reset all nodes and edges to default colors
        for label, node in self.graph_view.nodes.items():
            if node.node_type not in ['start', 'goal']:
                node.set_node_type('default')
        
        for edge in self.graph_view.edges:
            edge.setPen(QPen(QColor(COLORS['border']), 4))
        
        # Highlight path nodes
        for label in path:
            node = self.graph_view.nodes.get(label)
            if node and node.node_type not in ['start', 'goal']:
                node.set_node_type('path')
        
        # Highlight path edges
        for i in range(len(path) - 1):
            node1 = self.graph_view.nodes.get(path[i])
            node2 = self.graph_view.nodes.get(path[i + 1])
            if node1 and node2:
                for edge in node1.edges:
                    if (edge.node1 == node1 and edge.node2 == node2) or \
                       (edge.node1 == node2 and edge.node2 == node1):
                        edge.setPen(QPen(QColor(COLORS['warning']), 6))


def main():
    app = QApplication(sys.argv)
    
    window = QMainWindow()
    window.setWindowTitle("Dynamic Route Planning")
    window.setGeometry(100, 100, 1600, 900)
    window.setStyleSheet(f"background-color: {COLORS['background']};")
    
    tab = RoutePlanningTab()
    window.setCentralWidget(tab)
    
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
