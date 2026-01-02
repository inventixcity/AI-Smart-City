# Smart City Planner – Dynamic AI Labs

## Overview

Smart City Planner is a modular, professional-grade Python application for simulating, planning, and optimizing smart city environments. Built with PyQt5, it features interactive GUIs for city setup, route planning, task scheduling, and resource optimization. Each module is fully dynamic, allowing real-time editing, visualization, and algorithmic experimentation.

## Features

- **Task 1: Dynamic City Environment Setup**
  - Drag-and-drop node placement for city areas (hospitals, malls, power stations, etc.)
  - Right-click to add/delete/edit areas and routes
  - Editable route costs
  - Popup windows for results and reachability queries

- **Task 2: Dynamic Route Planning**
  - Custom graph builder for city routes
  - Add/remove nodes and edges interactively
  - Set start/goal nodes for pathfinding
  - Implements BFS, UCS, A*, and Greedy Best-First Search
  - Results shown in popup windows with path cost and nodes explored

- **Task 3: Dynamic Task Scheduling**
  - Editable task list with dependencies and time windows
  - Drag nodes to reschedule, live constraint checking
  - Interactive Gantt chart visualization
  - CSP algorithms: Backtracking, Forward Checking, AC-3
  - Conflict detection and resolution

- **Task 4: Schedule Optimization**
  - Add/edit/delete tasks dynamically
  - Local search algorithms: Hill Climbing, Simulated Annealing, Min-Conflicts
  - Real-time fitness visualization and algorithm comparison
  - Can run independently or as part of the main application

## Project Structure

```
config.py                # Color schemes, UI constants
main.py                  # Main application window, tab management
task1_dynamic.py         # City environment setup module
task2_route_planning_dynamic.py  # Route planning module
task3_dynamic.py         # Task scheduling module
task4_optimization.py    # Schedule optimization module
__pycache__/             # Python cache files
```

## Requirements

- Python 3.7+
- PyQt5

Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Run the Main Application

```bash
python main.py
```

This launches the Smart City Planner with all modules accessible via tabs.

### Run Individual Modules

Each module can be run standalone for focused experimentation:

```bash
python task1_dynamic.py           # City Environment Setup
python task2_route_planning_dynamic.py  # Route Planning
python task3_dynamic.py           # Task Scheduling
python task4_optimization.py      # Schedule Optimization
```

## Configuration

- UI colors and padding are defined in `config.py`.
- Each module imports shared constants for a consistent look and feel.

## Screenshots

*(Add screenshots of each module’s UI for best presentation.)*

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/YourFeature`)
3. Commit your changes (`git commit -am 'Add new feature'`)
4. Push to the branch (`git push origin feature/YourFeature`)
5. Open a pull request

## License

MIT License

## Authors

- Inventix AI Labs
