"""Regression tests for the instructor-provided Appendix A datasets."""

import contextlib
import io
import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main


class DataAndLogicTests(unittest.TestCase):
    def test_prerequisite_data_and_cycle_detection(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main.prerequisite_check("courses.csv", "A1")
            main.prerequisite_check("cycle_courses.csv", "A2")
        result = out.getvalue()
        self.assertIn("CS112 - Capstone Project", result)
        self.assertIn("CIRCULAR PREREQUISITE DETECTED", result)
        self.assertIn("CS201 -> CS202 -> CS203 -> CS201", result)

    def test_logic_rule_classifications(self):
        outcomes = {}
        for rule in (f"R{i}" for i in range(1, 9)):
            results = [main.truth_eval(rule, *bits) for bits in itertools.product((False, True), repeat=4)]
            outcomes[rule] = "tautology" if all(results) else "contradiction" if not any(results) else "contingency"
        self.assertEqual(outcomes, {
            "R1": "contingency", "R2": "tautology", "R3": "contradiction", "R4": "tautology",
            "R5": "contingency", "R6": "tautology", "R7": "contradiction", "R8": "contingency",
        })
        true_counts = {}
        for rule in (f"R{i}" for i in range(1, 9)):
            true_counts[rule] = sum(main.truth_eval(rule, *bits) for bits in itertools.product((False, True), repeat=4))
        self.assertEqual(true_counts, {"R1": 14, "R2": 16, "R3": 0, "R4": 16, "R5": 10, "R6": 16, "R7": 0, "R8": 10})
        self.assertEqual(len(main.read_csv("rules.csv")), 8)

    def test_exact_exam_coloring(self):
        graph = {"A": {"B", "C"}, "B": {"A", "C"}, "C": {"A", "B"}, "D": {"C"}}
        colors, attempts = main.minimum_coloring(graph)
        self.assertEqual(max(colors.values()) + 1, 3)
        self.assertEqual(attempts, [(1, False), (2, False), (3, True)])
        for vertex, neighbors in graph.items():
            self.assertTrue(all(colors[vertex] != colors[neighbor] for neighbor in neighbors))

    def test_appendix_exam_graph_is_colored_with_minimum_slots(self):
        graph, enrollments = main.exam_conflict_graph(main.read_csv("enrollments.csv"))
        colors, attempts = main.minimum_coloring(graph)
        self.assertEqual(max(colors.values()) + 1, 3)
        self.assertEqual(attempts, [(1, False), (2, False), (3, True)])
        for subjects in enrollments.values():
            for i, subject in enumerate(subjects):
                for other in subjects[i + 1:]:
                    self.assertNotEqual(colors[subject], colors[other])


class RouteAndCountingTests(unittest.TestCase):
    def test_full_report_runs_all_five_modules(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main.run_all()
        report = out.getvalue()
        for section in (
            "Appendix A1", "Appendix A2", "LOGIC RULE VALIDATOR", "EXAM SCHEDULER",
            "ROUTE FINDER", "COUNTING CALCULATOR",
        ):
            with self.subTest(section=section):
                self.assertIn(section, report)
        self.assertNotIn("Invalid input", report)
        self.assertIn("Answer: 1, 10, 45, 120, 210, 252, 210, 120, 45, 10, 1", report)

    def test_campus_routes_mst_and_traversals(self):
        graph = main.campus_graph()
        self.assertEqual(main.shortest_path(graph, "Main Gate", "Computer Lab"),
                         (["Main Gate", "Administration", "Library", "Computer Lab"], 450))
        self.assertEqual(main.shortest_path(graph, "Main Gate", "Dormitory"),
                         (["Main Gate", "Canteen", "Dormitory"], 420))
        self.assertEqual(main.traverse(graph, "Main Gate"), [
            "Main Gate", "Administration", "Canteen", "CST Building", "Library", "Dormitory", "Gymnasium", "Computer Lab"])
        self.assertEqual(main.traverse(graph, "Main Gate", depth_first=True), [
            "Main Gate", "Administration", "CST Building", "Computer Lab", "Dormitory", "Canteen", "Gymnasium", "Library"])
        self.assertEqual(main.shortest_path(graph, "not a place", "Dormitory"), ([], float("inf")))
        self.assertEqual(main.traverse(graph, "not a place"), [])
        disconnected = {"A": [("B", 2)], "B": [("A", 2)], "C": []}
        forest, _ = main.minimum_spanning_tree(disconnected)
        self.assertEqual(len(forest), 1)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main.campus_module()
        self.assertIn("Total: 960 m across 7 edges", out.getvalue())

    def test_all_appendix_counting_answers(self):
        expected = {
            "C1": 6720, "C2": 495, "C3": 420, "C4": 720, "C5": 120, "C6": 240,
            "C7": 1_757_600, "C8": 1_404_000, "C9": 20_160, "C10": 59, "C11": 35,
            "C12": [1, 10, 45, 120, 210, 252, 210, 120, 45, 10, 1],
        }
        for row in main.read_csv("counting.csv"):
            with self.subTest(problem=row["ID"]):
                inputs = [row[key] for key in sorted((k for k in row if k and k.startswith("Input")), key=lambda k: int(k[5:])) if row[key] not in ("", None)]
                _, answer = main.count_result(row["ID"], inputs)
                self.assertEqual(answer, expected[row["ID"]])

    def test_invalid_counting_inputs_are_reported(self):
        with self.assertRaisesRegex(ValueError, "r ≤ n"):
            main.count_result("C1", ["4", "5"])
        with self.assertRaisesRegex(ValueError, "at most 26"):
            main.count_result("C8", ["27", "2"])
        with self.assertRaisesRegex(ValueError, "letters only"):
            main.count_result("C9", ["AB2"])
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            main.count_result("C10", ["60", "10", "10", "10", "10", "10", "10", "0"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
