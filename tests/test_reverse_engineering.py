"""Tests for S65 — reverse engineering."""

from __future__ import annotations

import unittest

from capri_runtime.reverse_engineering import (
    Block,
    CallGraph,
    ControlFlowGraph,
    Function,
    Instruction,
    disassemble,
    detect_anti_analysis,
    extract_constants,
    find_call_targets,
)


class TestDisassembly(unittest.TestCase):
    def test_disassemble_lines(self) -> None:
        func = disassemble([
            "push rbp",
            "mov rbp, rsp",
            "; comment",
            "",
            "ret",
        ])
        self.assertEqual(func.mnemonics(), ["push", "mov", "ret"])

    def test_extract_constants(self) -> None:
        instructions = [
            Instruction("mov", "eax, 0x1000"),
            Instruction("cmp", "ebx, 4096"),
            Instruction("ret", ""),
        ]
        constants = extract_constants(instructions)
        self.assertIn("0x1000", constants)
        self.assertIn("4096", constants)


class TestControlFlow(unittest.TestCase):
    def _cfg(self) -> ControlFlowGraph:
        cfg = ControlFlowGraph()
        a = Block("A")
        a.add(Instruction("nop"))
        a.add_successor("B")
        b = Block("B")
        b.add(Instruction("cmp"))
        b.add_successor("C")
        b.add_successor("D")
        c = Block("C")
        d = Block("D")
        d.add_successor("B")  # cycle B -> D -> B
        cfg.add_block(a)
        cfg.add_block(b)
        cfg.add_block(c)
        cfg.add_block(d)
        return cfg

    def test_successors_predecessors(self) -> None:
        cfg = self._cfg()
        self.assertEqual(cfg.successors("A"), ["B"])
        self.assertIn("B", cfg.predecessors("C"))

    def test_reachable(self) -> None:
        cfg = self._cfg()
        reachable = cfg.reachable("A")
        self.assertEqual(sorted(reachable), ["B", "C", "D"])

    def test_cycle_detection(self) -> None:
        cfg = self._cfg()
        self.assertTrue(cfg.is_cyclic())

    def test_acyclic(self) -> None:
        cfg = ControlFlowGraph()
        a = Block("A"); a.add_successor("B")
        b = Block("B"); b.add_successor("C")
        c = Block("C")
        cfg.add_block(a); cfg.add_block(b); cfg.add_block(c)
        self.assertFalse(cfg.is_cyclic())


class TestCallGraph(unittest.TestCase):
    def test_transitive_callees(self) -> None:
        graph = CallGraph()
        graph.add(Function("main", ControlFlowGraph(), calls=["a"]))
        graph.add(Function("a", ControlFlowGraph(), calls=["b"]))
        graph.add(Function("b", ControlFlowGraph(), calls=[]))
        self.assertEqual(graph.callees("main"), ["a"])
        self.assertEqual(graph.all_callees("main"), ["a", "b"])


class TestIRHeuristics(unittest.TestCase):
    def test_call_targets(self) -> None:
        instructions = [
            Instruction("call", "decrypt_routine"),
            Instruction("jmp", "epilogue"),
            Instruction("ret", ""),
        ]
        targets = find_call_targets(instructions)
        self.assertEqual(targets, ["decrypt_routine", "epilogue"])

    def test_anti_analysis_detection(self) -> None:
        instructions = [
            Instruction("cmp", "eax, 1"),
            Instruction("je", "fail"),
            Instruction("sleep", "100"),
        ]
        flags = detect_anti_analysis(instructions)
        self.assertIn("conditional self-check pattern", flags)
        self.assertIn("delay/sleep instruction (timing anti-analysis)", flags)

    def test_clean_disassembly(self) -> None:
        instructions = [Instruction("mov", "eax, 1"), Instruction("ret", "")]
        self.assertEqual(detect_anti_analysis(instructions), [])


if __name__ == "__main__":
    unittest.main()
