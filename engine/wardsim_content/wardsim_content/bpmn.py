# SPDX-License-Identifier: Apache-2.0
"""Export a chain as a BPMN 2.0 diagram, for review by people who do not read YAML (Choice 4).

The chain format is our own but is kept close to BPMN's ideas, so the export is direct: each
step is a task, each dependency a sequence flow, a step that several others wait on is followed
by a parallel gateway, and a step that waits on several others is preceded by one. Alternative
paths become end events reached from the step that can take them.

The file carries a simple left-to-right layout so that a BPMN viewer can open it.
"""

from __future__ import annotations

from xml.etree import ElementTree as ET

from wardsim_content.schema import Chain

BPMN = "http://www.omg.org/spec/BPMN/20100524/MODEL"
BPMNDI = "http://www.omg.org/spec/BPMN/20100524/DI"
DC = "http://www.omg.org/spec/DD/20100524/DC"
DI = "http://www.omg.org/spec/DD/20100524/DI"

_W, _H, _GAP_X, _GAP_Y = 120, 60, 80, 40


def _id(*parts: str) -> str:
    return "_".join(p.replace("-", "_").replace(" ", "_").replace("/", "_") for p in parts)


def chain_to_bpmn(chain: Chain) -> str:
    """The chain as BPMN 2.0 XML."""
    for prefix, uri in (("bpmn", BPMN), ("bpmndi", BPMNDI), ("dc", DC), ("di", DI)):
        ET.register_namespace(prefix, uri)
    definitions = ET.Element(
        f"{{{BPMN}}}definitions", {"id": _id("defs", chain.chain), "targetNamespace": "wardsim"}
    )
    process = ET.SubElement(
        definitions,
        f"{{{BPMN}}}process",
        {"id": _id("chain", chain.chain), "isExecutable": "false"},
    )

    successors: dict[str, list[str]] = {s.step: [] for s in chain.steps}
    for step in chain.steps:
        for earlier in step.after:
            successors[earlier].append(step.step)

    # Depth of each step, for the layout: one more than its deepest predecessor.
    depth: dict[str, int] = {}
    pending = list(chain.steps)
    while pending:
        for step in list(pending):
            if all(a in depth for a in step.after):
                depth[step.step] = 1 + max((depth[a] for a in step.after), default=0)
                pending.remove(step)

    nodes: dict[str, tuple[str, int, int, str]] = {}  # id -> (tag, column, row, label)
    flows: list[tuple[str, str]] = []
    rows: dict[int, int] = {}

    def place(node: str, tag: str, column: int, label: str = "") -> None:
        row = rows.get(column, 0)
        rows[column] = row + 1
        nodes[node] = (tag, column, row, label)

    place("start", "startEvent", 0)
    for step in chain.steps:
        column = depth[step.step] * 2
        task = _id("step", step.step)
        label = step.step + (f"\n{', '.join(step.who)}" if step.who else "")
        place(task, "task", column, label)
        entry = task
        if len(step.after) > 1:
            entry = _id("join", step.step)
            place(entry, "parallelGateway", column - 1)
            flows.append((entry, task))
        if not step.after:
            flows.append(("start", entry))
        for earlier in step.after:
            source = _id("step", earlier)
            if len(successors[earlier]) > 1:
                source = _id("fork", earlier)
            flows.append((source, entry))
    last = max(depth.values(), default=0) * 2 + 2
    place("end", "endEvent", last)
    for step in chain.steps:
        task = _id("step", step.step)
        if len(successors[step.step]) > 1:
            fork = _id("fork", step.step)
            place(fork, "parallelGateway", depth[step.step] * 2 + 1)
            flows.append((task, fork))
        if not successors[step.step]:
            flows.append((task, "end"))
        taken = [step.time_limit.otherwise] if step.time_limit else []
        for branch in step.branches_on.values():
            taken.extend(branch.values())
        for path in sorted(set(taken)):
            end = _id("path", path)
            if end not in nodes:
                place(end, "endEvent", last, path)
            flows.append((task, end))

    for node, (tag, _column, _row, label) in nodes.items():
        attributes = {"id": node}
        if label:
            attributes["name"] = label
        ET.SubElement(process, f"{{{BPMN}}}{tag}", attributes)
    for number, (source, target) in enumerate(dict.fromkeys(flows)):
        ET.SubElement(
            process,
            f"{{{BPMN}}}sequenceFlow",
            {"id": f"flow_{number}", "sourceRef": source, "targetRef": target},
        )

    diagram = ET.SubElement(definitions, f"{{{BPMNDI}}}BPMNDiagram", {"id": "diagram"})
    plane = ET.SubElement(
        diagram, f"{{{BPMNDI}}}BPMNPlane", {"id": "plane", "bpmnElement": _id("chain", chain.chain)}
    )
    centre: dict[str, tuple[int, int]] = {}
    for node, (tag, column, row, _label) in nodes.items():
        width, height = (_W, _H) if tag == "task" else (36, 36)
        x = column * (_W + _GAP_X) // 2 + (_W - width) // 2
        y = row * (_H + _GAP_Y) + (_H - height) // 2
        centre[node] = (x + width // 2, y + height // 2)
        shape = ET.SubElement(
            plane, f"{{{BPMNDI}}}BPMNShape", {"id": f"{node}_di", "bpmnElement": node}
        )
        ET.SubElement(
            shape,
            f"{{{DC}}}Bounds",
            {"x": str(x), "y": str(y), "width": str(width), "height": str(height)},
        )
    for number, (source, target) in enumerate(dict.fromkeys(flows)):
        edge = ET.SubElement(
            plane,
            f"{{{BPMNDI}}}BPMNEdge",
            {"id": f"flow_{number}_di", "bpmnElement": f"flow_{number}"},
        )
        for x, y in (centre[source], centre[target]):
            ET.SubElement(edge, f"{{{DI}}}waypoint", {"x": str(x), "y": str(y)})
    ET.indent(definitions)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(definitions, encoding="unicode")
