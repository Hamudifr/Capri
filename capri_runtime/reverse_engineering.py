"""Reverse engineering (S65): disassembly, control flow, IR analysis.

A dependency-free reference model of the reverse-engineering layer,
encoded as tested primitives (stdlib only) so it can be trained against
offline.

Covers:
- Disassembly: a sequence of modeled instructions (mnemonic + operands)
- Control flow: basic blocks, successors/predecessors, a control flow
  graph, and reachability
- Function model: functions composed of blocks with a call graph
- IR analysis: constant extraction, string references, call-target
  analysis, and simple pattern matching (anti-analysis detection)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


class ReverseEngineeringError(ValueError):
    """Raised for invalid reverse-engineering inputs."""


# ---------------------------------------------------------------------------
# Instructions and disassembly
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Instruction:
    """One modeled machine instruction."""

    mnemonic: str
    operands: str = ""


@dataclass
class Disassembly:
    """A disassembled function: ordered instructions with addresses."""

    name: str
    instructions: list[Instruction] = field(default_factory=list)

    def add(self, instruction: Instruction) -> None:
        self.instructions.append(instruction)

    def mnemonics(self) -> list[str]:
        return [i.mnemonic for i in self.instructions]


def disassemble(lines: list[str]) -> Disassembly:
    """Parse "mnemonic operands" text lines into a disassembly."""
    func = Disassembly("function")
    for line in lines:
        line = line.strip()
        if not line or line.startswith(";"):
            continue
        parts = line.split(None, 1)
        func.add(Instruction(parts[0], parts[1] if len(parts) > 1 else ""))
    return func


# ---------------------------------------------------------------------------
# Control flow
# ---------------------------------------------------------------------------

@dataclass
class Block:
    """A basic block: a straight-line instruction sequence with one
    entry and exits via successors."""

    name: str
    instructions: list[Instruction] = field(default_factory=list)
    successors: list[str] = field(default_factory=list)

    def add(self, instruction: Instruction) -> None:
        self.instructions.append(instruction)

    def add_successor(self, target: str) -> None:
        if target not in self.successors:
            self.successors.append(target)


@dataclass
class ControlFlowGraph:
    """A CFG of blocks with edges."""

    blocks: dict[str, Block] = field(default_factory=dict)

    def add_block(self, block: Block) -> None:
        self.blocks[block.name] = block

    def successors(self, block_name: str) -> list[str]:
        return list(self.blocks[block_name].successors)

    def predecessors(self, block_name: str) -> list[str]:
        return [name for name, block in self.blocks.items()
                if block_name in block.successors]

    def reachable(self, start: str) -> list[str]:
        """Blocks reachable from ``start`` (BFS)."""
        seen: list[str] = []
        queue = [start]
        visited = {start}
        while queue:
            current = queue.pop(0)
            if current not in self.blocks:
                continue
            for target in self.blocks[current].successors:
                if target not in visited:
                    visited.add(target)
                    seen.append(target)
                    queue.append(target)
        return seen

    def is_cyclic(self) -> bool:
        """True if the CFG contains a cycle."""
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {name: WHITE for name in self.blocks}

        def dfs(node: str) -> bool:
            color[node] = GRAY
            for target in self.blocks[node].successors:
                if target not in self.blocks:
                    continue
                if color[target] == GRAY:
                    return True
                if color[target] == WHITE and dfs(target):
                    return True
            color[node] = BLACK
            return False

        return any(
            color[name] == WHITE and dfs(name) for name in self.blocks
        )


# ---------------------------------------------------------------------------
# Functions and call graph
# ---------------------------------------------------------------------------

@dataclass
class Function:
    """A function: a CFG plus the functions it calls."""

    name: str
    cfg: ControlFlowGraph
    calls: list[str] = field(default_factory=list)


@dataclass
class CallGraph:
    """A graph of functions and their call relationships."""

    functions: dict[str, Function] = field(default_factory=dict)

    def add(self, function: Function) -> None:
        self.functions[function.name] = function

    def callees(self, name: str) -> list[str]:
        """Direct callees of a function."""
        return list(self.functions[name].calls)

    def all_callees(self, name: str) -> list[str]:
        """Transitive callees (BFS)."""
        seen: list[str] = []
        queue = list(self.callees(name))
        visited = set(queue)
        while queue:
            current = queue.pop(0)
            if current not in self.functions:
                continue
            seen.append(current)
            for target in self.callees(current):
                if target not in visited:
                    visited.add(target)
                    queue.append(target)
        return seen


# ---------------------------------------------------------------------------
# IR analysis heuristics
# ---------------------------------------------------------------------------

_CONSTANT_RE = re.compile(r"0x[0-9a-fA-F]+|\b\d{4,}\b")


def extract_constants(instructions: list[Instruction]) -> list[str]:
    """Extract constant operands from instructions."""
    found: list[str] = []
    for instruction in instructions:
        for match in _CONSTANT_RE.findall(instruction.operands):
            if match not in found:
                found.append(match)
    return found


def detect_anti_analysis(instructions: list[Instruction]) -> list[str]:
    """Detect anti-analysis patterns in a disassembly.

    Flags: integrity self-checks (cmp + conditional jump), sleep/delay
    opcodes, and VM-detection loops.
    """
    flags: list[str] = []
    mnemonics = [i.mnemonic.lower() for i in instructions]
    if "cmp" in mnemonics and any(
        j.startswith("j") and j != "jmp" for j in mnemonics
    ):
        flags.append("conditional self-check pattern")
    if "sleep" in mnemonics or "delay" in mnemonics or "pause" in mnemonics:
        flags.append("delay/sleep instruction (timing anti-analysis)")
    if mnemonics.count("cmp") >= 3 and len(mnemonics) < 30:
        flags.append("suspicious comparison density (possible unpacking)")
    return flags


def find_call_targets(instructions: list[Instruction]) -> list[str]:
    """Extract called targets from call instructions."""
    targets: list[str] = []
    for instruction in instructions:
        if instruction.mnemonic.lower() in ("call", "jmp"):
            target = instruction.operands.strip()
            if target and target not in targets:
                targets.append(target)
    return targets
