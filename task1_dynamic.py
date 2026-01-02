"""
Task 1: FULLY DYNAMIC City Environment Setup
- Drag nodes anywhere
- Right-click to add/delete areas
- Edit routes and costs
- Popup results windows
- Query reachability
"""

import sys
from collections import deque
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QLabel, QGroupBox, QApplication, QMainWindow,
                            QInputDialog, QMessageBox, QDialog, QTextEdit,
                            QGraphicsView, QGraphicsScene, QGraphicsEllipseItem,
                            QGraphicsLineItem, QGraphicsTextItem, QGraphicsItem,
                            QMenu, QTableWidget, QTableWidgetItem, QHeaderView)
from PyQt5.QtCore import Qt, QPointF, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QPainter, QColor, QFont, QPen, QBrush, QLinearGradient
import math

try:
    from config import COLORS
except ImportError:
    COLORS = {
        'primary': '#2C3E50', 'secondary': '#34495E', 'accent': '#3498DB',
        'success': '#27AE60', 'warning': '#F39C12', 'danger': '#E74C3C',
        'background': '#ECF0F1', 'surface': '#FFFFFF', 'text': '#2C3E50',
        'text_light': '#7F8C8D', 'border': '#BDC3C7',
    }


class ResultsPopup(QDialog):
    """Popup window for displaying results"""
    
    def __init__(self, title, data, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(False)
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
            }}
            QPushButton {{
                background-color: {COLORS['primary']};
                color: white;
                border: none;
                border-radius: 40px;
                padding: 15px 35px;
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
        
        # Content
        if isinstance(data, dict):
            table = QTableWidget()
            table.setColumnCount(2)
            table.setHorizontalHeaderLabels(["Property", "Value"])
            table.horizontalHeader().setStretchLastSection(True)
            table.setRowCount(len(data))
            
            for i, (key, value) in enumerate(data.items()):
                table.setItem(i, 0, QTableWidgetItem(str(key)))
                table.setItem(i, 1, QTableWidgetItem(str(value)))
            
            layout.addWidget(table)
        else:
            text = QTextEdit()
            text.setReadOnly(True)
            text.setHtml(str(data))
            text.setFont(QFont('Segoe UI', 11))
            layout.addWidget(text)
        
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


class DraggableCityNode(QGraphicsEllipseItem):
    """Draggable city area node"""
    
    def __init__(self, x, y, label, description="", radius=35):
        super().__init__(-radius, -radius, radius*2, radius*2)
        self.label = label
        self.description = description
        self.radius = radius
        self.edges = []
        
        self.setPos(x, y)
        self.setFlag(QGraphicsItem.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, True)
        
        # Gradient fill
        gradient = QLinearGradient(0, -radius, 0, radius)
        gradient.setColorAt(0, QColor(COLORS['accent']).lighter(140))
        gradient.setColorAt(1, QColor(COLORS['accent']).darker(120))
        
        self.setBrush(QBrush(gradient))
        self.setPen(QPen(QColor(COLORS['border']), 3))
        self.setZValue(10)
        
        # Label
        self.text_item = QGraphicsTextItem(str(label), self)
        self.text_item.setDefaultTextColor(Qt.white)
        font = QFont('Segoe UI', 11, QFont.Bold)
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
        """Right-click menu"""
        menu = QMenu()
        
        edit_action = menu.addAction("✏️ Edit Description")
        delete_action = menu.addAction("🗑️ Delete Area")
        
        action = menu.exec_(event.screenPos())
        
        if action == delete_action:
            self.scene().node_deleted.emit(self)
        elif action == edit_action:
            desc, ok = QInputDialog.getText(None, "Edit Description", 
                                          f"Description for {self.label}:",
                                          text=self.description)
            if ok:
                self.description = desc


class CityEdge(QGraphicsLineItem):
    """Edge connecting city areas"""
    
    def __init__(self, node1, node2, cost=1.0):
        super().__init__()
        self.node1 = node1
        self.node2 = node2
        self.cost = cost
        self.blocked = False
        
        self.setPen(QPen(QColor(COLORS['border']), 4))
        self.setZValue(1)
        
        node1.add_edge(self)
        node2.add_edge(self)
        
        # Cost label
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
        
        # Update label position
        mid_x = (p1.x() + p2.x()) / 2
        mid_y = (p1.y() + p2.y()) / 2
        self.cost_label.setPos(mid_x - 10, mid_y - 15)
        
        # Update style based on blocked status
        if self.blocked:
            self.setPen(QPen(QColor(COLORS['danger']), 4, Qt.DashLine))
        else:
            self.setPen(QPen(QColor(COLORS['border']), 4))
    
    def toggle_blocked(self):
        """Toggle blocked status"""
        self.blocked = not self.blocked
        self.update_position()
    
    def contextMenuEvent(self, event):
        """Right-click menu for edge"""
        menu = QMenu()
        
        if self.blocked:
            unblock = menu.addAction("✅ Unblock Route")
        else:
            block = menu.addAction("🚫 Block Route")
        
        edit = menu.addAction("✏️ Edit Cost")
        delete = menu.addAction("🗑️ Delete Route")
        
        action = menu.exec_(event.screenPos())
        
        if action == delete:
            self.scene().edge_deleted.emit(self)
        elif action == edit:
            cost, ok = QInputDialog.getDouble(None, "Edit Cost", 
                                             f"Travel cost for route:",
                                             value=self.cost, decimals=1)
            if ok:
                self.cost = cost
                self.cost_label.setPlainText(f"{cost:.1f}")
        else:  # block/unblock
            self.toggle_blocked()


class CityGraphScene(QGraphicsScene):
    """Custom scene with signals"""
    
    node_deleted = pyqtSignal(object)
    edge_deleted = pyqtSignal(object)
    
    def __init__(self):
        super().__init__()
        self.setSceneRect(0, 0, 1200, 700)


class DynamicCityView(QGraphicsView):
    """Fully interactive city graph view"""
    
    def __init__(self):
        super().__init__()
        self.scene = CityGraphScene()
        self.setScene(self.scene)
        
        self.nodes = {}
        self.edges = []
        self.connecting_mode = False
        self.first_node = None
        
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setDragMode(QGraphicsView.NoDrag)
        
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
    
    def mousePressEvent(self, event):
        """Handle mouse clicks"""
        if event.button() == Qt.RightButton and not self.connecting_mode:
            # Right-click to add node
            pos = self.mapToScene(event.pos())
            self.add_node_at(pos.x(), pos.y())
        elif event.button() == Qt.LeftButton and self.connecting_mode:
            # Left-click to select nodes for connecting
            item = self.itemAt(event.pos())
            if item and (isinstance(item, DraggableCityNode) or 
                        (item.parentItem() and isinstance(item.parentItem(), DraggableCityNode))):
                node = item if isinstance(item, DraggableCityNode) else item.parentItem()
                self.handle_connection_click(node)
        else:
            super().mousePressEvent(event)
    
    def add_node_at(self, x, y):
        """Add a new node at specific position"""
        label, ok = QInputDialog.getText(None, "Add Area", "Enter area name/code:")
        if ok and label:
            if label in self.nodes:
                QMessageBox.warning(None, "Duplicate", "Area already exists!")
                return
            
            desc, ok2 = QInputDialog.getText(None, "Description", 
                                            f"Description for {label}:")
            if ok2:
                node = DraggableCityNode(x, y, label, desc)
                self.scene.addItem(node)
                self.scene.addItem(node.text_item)
                self.nodes[label] = node
    
    def add_node(self, x, y, label, description=""):
        """Add node programmatically"""
        if label in self.nodes:
            return self.nodes[label]
        
        node = DraggableCityNode(x, y, label, description)
        self.scene.addItem(node)
        self.scene.addItem(node.text_item)
        self.nodes[label] = node
        return node
    
    def add_edge(self, label1, label2, cost=1.0):
        """Add edge between two nodes"""
        if label1 not in self.nodes or label2 not in self.nodes:
            return
        
        node1 = self.nodes[label1]
        node2 = self.nodes[label2]
        
        edge = CityEdge(node1, node2, cost)
        self.scene.addItem(edge)
        self.scene.addItem(edge.cost_label)
        self.edges.append(edge)
    
    def start_connecting_mode(self):
        """Enable connection mode"""
        self.connecting_mode = True
        self.first_node = None
    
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
                cost, ok = QInputDialog.getDouble(None, "Route Cost", 
                                                 f"Travel cost from {self.first_node.label} to {node.label}:",
                                                 value=5.0, decimals=1)
                if ok:
                    self.add_edge(self.first_node.label, node.label, cost)
            self.first_node.setPen(QPen(QColor(COLORS['border']), 3))
            self.first_node = None
    
    def delete_node(self, node):
        """Delete a node and its edges"""
        for edge in node.edges[:]:
            if edge in self.edges:
                self.edges.remove(edge)
            if edge.cost_label.scene():
                self.scene.removeItem(edge.cost_label)
            self.scene.removeItem(edge)
        
        if node.label in self.nodes:
            del self.nodes[node.label]
        self.scene.removeItem(node.text_item)
        self.scene.removeItem(node)
    
    def delete_edge(self, edge):
        """Delete an edge"""
        if edge in self.edges:
            self.edges.remove(edge)
        if edge.cost_label.scene():
            self.scene.removeItem(edge.cost_label)
        self.scene.removeItem(edge)
    
    def clear_graph(self):
        """Clear all nodes and edges"""
        self.scene.clear()
        self.nodes.clear()
        self.edges.clear()
    
    def get_neighbors(self, label):
        """Get neighbors of a node"""
        neighbors = []
        node = self.nodes.get(label)
        if not node:
            return neighbors
        
        for edge in node.edges:
            if edge.blocked:
                continue
            other = edge.node2 if edge.node1 == node else edge.node1
            neighbors.append((other.label, edge.cost))
        
        return neighbors
    
    def find_reachable_bfs(self, start):
        """Find all reachable areas using BFS"""
        if start not in self.nodes:
            return []
        
        visited = set()
        queue = deque([start])
        visited.add(start)
        
        while queue:
            current = queue.popleft()
            for neighbor, _ in self.get_neighbors(current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)
        
        return sorted(visited)


class CityEnvironmentTab(QWidget):
    """Fully dynamic City Environment Setup"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.create_default_city()
    
    def init_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(15, 15, 15, 15)
        
        # Header
        header = QWidget()
        header.setFixedHeight(80)
        header.setStyleSheet(f"""
            QWidget {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                           stop:0 {COLORS['primary']},
                                           stop:1 {COLORS['accent']});
                border-radius: 20px;
            }}
        """)
        
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(20, 15, 20, 15)
        
        title = QLabel("🏙️ Dynamic City Environment - Graph Builder")
        title.setFont(QFont('Segoe UI', 18, QFont.Bold))
        title.setStyleSheet("color: white;")
        header_layout.addWidget(title)
        
        header.setLayout(header_layout)
        main_layout.addWidget(header)
        
        # Instructions
        instructions = QLabel(
            "🖱️ Right-click canvas to add areas • Drag areas anywhere • "
            "Click 'Add Route' then click two areas • Right-click area/route to edit/delete"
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
        
        btn_add_route = QPushButton("🔗 Add Route")
        btn_add_route.setFont(QFont('Segoe UI', 11, QFont.Bold))
        btn_add_route.setStyleSheet(self.get_button_style(COLORS['success']))
        btn_add_route.clicked.connect(self.toggle_connect_mode)
        graph_layout.addWidget(btn_add_route)
        self.btn_add_route = btn_add_route
        
        btn_clear = QPushButton("🗑️ Clear All")
        btn_clear.setFont(QFont('Segoe UI', 11, QFont.Bold))
        btn_clear.setStyleSheet(self.get_button_style(COLORS['danger']))
        btn_clear.clicked.connect(self.clear_graph)
        graph_layout.addWidget(btn_clear)
        
        btn_default = QPushButton("🔄 Load Default")
        btn_default.setFont(QFont('Segoe UI', 11, QFont.Bold))
        btn_default.setStyleSheet(self.get_button_style(COLORS['secondary']))
        btn_default.clicked.connect(self.create_default_city)
        graph_layout.addWidget(btn_default)
        
        graph_group.setLayout(graph_layout)
        left_layout.addWidget(graph_group)
        
        # Query controls
        query_group = QGroupBox("🔍 Queries")
        query_group.setFont(QFont('Segoe UI', 11, QFont.Bold))
        query_layout = QVBoxLayout()
        
        btn_reachable = QPushButton("📍 Find Reachable Areas")
        btn_reachable.setFont(QFont('Segoe UI', 11, QFont.Bold))
        btn_reachable.setStyleSheet(self.get_button_style(COLORS['accent']))
        btn_reachable.clicked.connect(self.find_reachable_areas)
        query_layout.addWidget(btn_reachable)
        
        btn_stats = QPushButton("📊 Show Statistics")
        btn_stats.setFont(QFont('Segoe UI', 11, QFont.Bold))
        btn_stats.setStyleSheet(self.get_button_style(COLORS['warning']))
        btn_stats.clicked.connect(self.show_statistics)
        query_layout.addWidget(btn_stats)
        
        query_group.setLayout(query_layout)
        left_layout.addWidget(query_group)
        
        left_layout.addStretch()
        left_panel.setLayout(left_layout)
        content.addWidget(left_panel)
        
        # Right panel - Graph view
        self.graph_view = DynamicCityView()
        self.graph_view.setMinimumSize(600, 400)  # Ensure graph is visible
        content.addWidget(self.graph_view, stretch=3)  # More space for graph
        
        main_layout.addLayout(content, 1)  # Stretch to fill space
        
        # Status
        self.status_label = QLabel("Ready - Right-click to add areas")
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
                padding: 15px 30px;
                font-weight: bold;
                font-size: 11pt;
            
                min-height: 50px;
                max-height: 50px;}}
            QPushButton:hover {{
                background-color: {hover};
            }}
            QPushButton:pressed {{
                background-color: {QColor(color).darker(110).name()};
            }}
        """
    
    def create_default_city(self):
        """Create default smart city"""
        self.graph_view.clear_graph()
        
        areas = [
            (150, 150, 'H1', 'Central Hospital'),
            (400, 100, 'P1', 'Power Station'),
            (650, 150, 'C1', 'Shopping Mall'),
            (150, 350, 'R1', 'Residential North'),
            (400, 400, 'I1', 'Tech Park'),
            (650, 350, 'C2', 'Business District'),
        ]
        
        for x, y, label, desc in areas:
            self.graph_view.add_node(x, y, label, desc)
        
        routes = [
            ('H1', 'P1', 5), ('H1', 'R1', 3), ('P1', 'C1', 6),
            ('C1', 'C2', 7), ('R1', 'I1', 4), ('I1', 'C2', 5),
            ('P1', 'I1', 8),
        ]
        
        for n1, n2, cost in routes:
            self.graph_view.add_edge(n1, n2, cost)
        
        self.status_label.setText("✅ Default city loaded")
    
    def toggle_connect_mode(self):
        """Toggle connection mode"""
        if self.graph_view.connecting_mode:
            self.graph_view.stop_connecting_mode()
            self.btn_add_route.setText("🔗 Add Route")
            self.status_label.setText("Connection mode disabled")
        else:
            self.graph_view.start_connecting_mode()
            self.btn_add_route.setText("⏸️ Stop Adding")
            self.status_label.setText("Click two areas to connect them")
    
    def clear_graph(self):
        """Clear the graph"""
        reply = QMessageBox.question(self, "Clear Graph",
                                    "Remove all areas and routes?",
                                    QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.graph_view.clear_graph()
            self.status_label.setText("Graph cleared")
    
    def find_reachable_areas(self):
        """Find and display reachable areas"""
        if not self.graph_view.nodes:
            QMessageBox.information(self, "No Areas", "Please add some areas first!")
            return
        
        start, ok = QInputDialog.getItem(self, "Select Start Area", 
                                        "Choose starting area:",
                                        sorted(self.graph_view.nodes.keys()), 0, False)
        if ok:
            reachable = self.graph_view.find_reachable_bfs(start)
            
            results = {
                "Starting Area": start,
                "Total Reachable": len(reachable),
                "Reachable Areas": ", ".join(reachable),
                "Unreachable Areas": ", ".join([n for n in self.graph_view.nodes.keys() if n not in reachable]) or "None"
            }
            
            popup = ResultsPopup(f"Reachability from {start}", results, self)
            popup.show()
            
            self.status_label.setText(f"✅ Found {len(reachable)} reachable areas from {start}")
    
    def show_statistics(self):
        """Show graph statistics in popup"""
        if not self.graph_view.nodes:
            QMessageBox.information(self, "No Data", "Please add some areas first!")
            return
        
        total_cost = sum(edge.cost for edge in self.graph_view.edges)
        blocked_routes = sum(1 for edge in self.graph_view.edges if edge.blocked)
        
        results = {
            "Total Areas": len(self.graph_view.nodes),
            "Total Routes": len(self.graph_view.edges),
            "Blocked Routes": blocked_routes,
            "Active Routes": len(self.graph_view.edges) - blocked_routes,
            "Total Travel Cost": f"{total_cost:.1f} units",
            "Average Cost per Route": f"{total_cost/len(self.graph_view.edges):.1f} units" if self.graph_view.edges else "N/A",
            "Areas List": ", ".join(sorted(self.graph_view.nodes.keys()))
        }
        
        popup = ResultsPopup("City Network Statistics", results, self)
        popup.show()


def main():
    app = QApplication(sys.argv)
    
    window = QMainWindow()
    window.setWindowTitle("Dynamic City Environment")
    window.setGeometry(100, 100, 1600, 900)
    window.setStyleSheet(f"background-color: {COLORS['background']};")
    
    tab = CityEnvironmentTab()
    window.setCentralWidget(tab)
    
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
