# GSU Smart Campus Scheduler

This command-line program implements all five modules in the CS 11 final project brief. It reads the Appendix A datasets from the CSV files in `data/`, computes the results, and prints the working used by each module. The CSV values reproduce the supplied brief.

## Requirements

- Python 3.10 or later
- No third-party packages

## Run

Open a terminal in this folder and run the full report:

```text
python main.py
```

Run a single module:

```text
python main.py prerequisites
python main.py logic
python main.py exams
python main.py routes
python main.py counting
```

For the counting calculator, `--interactive` prompts for each problem's numeric inputs (or the word for C9). Press Enter to keep the Appendix A example value.

```text
python main.py counting --interactive
```

Run the regression tests with Python's built-in test runner:

```text
python -m unittest discover -s tests -v
```

The tests cover cycle reporting, all eight rule classifications, exact graph coloring, shortest campus routes and the spanning-tree total, every Appendix A counting answer, and invalid counting inputs.

## Modules

1. **Prerequisite checker:** topologically orders A1 and detects/reports the cycle in A2.
2. **Logic rule validator:** prints all 16 assignments of P, Q, R, E for every rule and classifies each formula.
3. **Exam scheduler:** builds the conflict graph from student enrollments and finds an exact minimum coloring by backtracking.
4. **Route finder:** computes shortest routes with Dijkstra's algorithm, a minimum spanning tree with Kruskal's algorithm, and alphabetical-neighbor BFS/DFS traversals.
5. **Counting calculator:** evaluates all twelve A6 problems and shows the formula. Interactive mode accepts replacement inputs.

## Data files

Edit the CSV files only when using a different instructor-provided dataset. `courses.csv`, `cycle_courses.csv`, `rules.csv`, `enrollments.csv`, `campus_map.csv`, and `counting.csv` correspond to Appendix A Tables A1–A6.
