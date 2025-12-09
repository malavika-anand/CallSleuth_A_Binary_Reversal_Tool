# graph_builder.py
from typing import Dict, Tuple, Set
import graphviz

from analyzer import CallMap, FuncInfoMap


PositionMap = Dict[str, Tuple[float, float]]


def build_graphviz_and_layout(
    func_infos: FuncInfoMap,
    call_map: CallMap,
) -> PositionMap:
    """
    Construct GraphViz Digraph and obtain deterministic coordinates via .pipe(format="plain").
    Returns: positions dict: func_name -> (x, y)
    """
    all_nodes: Set[str] = set(func_infos.keys()) | set(call_map.keys())
    for dsts in call_map.values():
        all_nodes.update(dsts)

    dot = graphviz.Digraph(
        "CallSleuth",
        graph_attr={
            "rankdir": "LR",
            "bgcolor": "black",
        },
        node_attr={
            "shape": "box",
            "style": "filled",
            "fontname": "Helvetica",
            "fontsize": "10",
        },
        edge_attr={
            "color": "white",
            "arrowhead": "normal",
        },
    )

    for name in sorted(all_nodes):
        dot.node(name)

    for src, dsts in call_map.items():
        for dst in dsts:
            dot.edge(src, dst)

    plain_bytes = dot.pipe(format="plain")
    plain = plain_bytes.decode("utf-8")

    positions: PositionMap = {}
    for line in plain.splitlines():
        parts = line.strip().split()
        if not parts:
            continue
        if parts[0] == "node" and len(parts) >= 4:
            _, name, x_str, y_str = parts[:4]
            x = float(x_str)
            y = float(y_str)
            positions[name] = (x, y)

    return positions
