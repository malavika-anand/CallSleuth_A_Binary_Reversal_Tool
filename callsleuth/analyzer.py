import re
from dataclasses import dataclass
from typing import Dict, Set, Tuple, List
from collections import defaultdict

import networkx as nx


@dataclass
class FunctionInfo:
    name: str
    is_external: bool = False
    pseudocode: str = ""  # pseudocode or disassembly


CallMap = Dict[str, Set[str]]
FuncInfoMap = Dict[str, FunctionInfo]


# ---------- C SOURCE ANALYSIS (lightweight, regex-based) ----------

FUNC_DEF_RE = re.compile(
    r'([A-Za-z_]\w*)\s*\([^;]*\)\s*\{',
    re.MULTILINE
)


def analyze_c_source(path: str) -> Tuple[FuncInfoMap, CallMap]:
    """
    Very lightweight C analyzer (good enough for your project demo).
    - Finds function definitions by regex
    - For each function body, finds calls to other known functions
    """
    with open(path, "r", encoding="utf-8") as f:
        code = f.read()

    matches = list(FUNC_DEF_RE.finditer(code))
    func_names: List[str] = [m.group(1) for m in matches]

    func_infos: FuncInfoMap = {}
    call_map: CallMap = defaultdict(set)

    # derive function bodies
    boundaries = []
    for i, m in enumerate(matches):
        start = m.start()
        brace_pos = code.find("{", m.end() - 1)
        end = matches[i + 1].start() if i + 1 < len(matches) else len(code)
        boundaries.append((m.group(1), brace_pos + 1, end))

    for name, body_start, body_end in boundaries:
        body = code[body_start:body_end]
        # crude "pseudocode": function body text
        pseudocode = body.strip()
        func_infos[name] = FunctionInfo(name=name, is_external=False,
                                        pseudocode=pseudocode or f"{name}() {{ ... }}")

    # build call map
    for name, body_start, body_end in boundaries:
        body = code[body_start:body_end]
        for callee in func_names:
            if callee == name:
                # allow self calls (recursion) too
                pattern = r'\b' + re.escape(callee) + r'\s*\('
                if re.search(pattern, body):
                    call_map[name].add(callee)
            else:
                pattern = r'\b' + re.escape(callee) + r'\s*\('
                if re.search(pattern, body):
                    call_map[name].add(callee)

    # ensure every function is present in call_map
    for n in func_names:
        call_map.setdefault(n, set())

    return func_infos, call_map


# ---------- GRAPH ANALYSIS & CATEGORIES ----------

def _build_nx_graph(call_map: CallMap) -> nx.DiGraph:
    G = nx.DiGraph()
    all_nodes = set(call_map.keys())
    for callees in call_map.values():
        all_nodes.update(callees)

    for n in all_nodes:
        G.add_node(n)
    for src, dsts in call_map.items():
        for dst in dsts:
            G.add_edge(src, dst)
    return G


def _find_entrypoints(func_infos: FuncInfoMap, call_map: CallMap) -> List[str]:
    # Prefer functions whose name contains "main"
    all_funcs = set(call_map.keys()) | set(func_infos.keys())
    main_like = [f for f in all_funcs if "main" in f.lower()]
    if main_like:
        return main_like

    # Fallback: in-degree == 0
    G = _build_nx_graph(call_map)
    roots = [n for n in G.nodes() if G.in_degree(n) == 0]
    return roots or list(all_funcs)


def _compute_dead(call_map: CallMap, entrypoints: List[str]) -> Set[str]:
    G = _build_nx_graph(call_map)
    reachable: Set[str] = set()

    for root in entrypoints:
        if root in G:
            reachable.add(root)
            reachable.update(nx.descendants(G, root))

    all_nodes = set(G.nodes())
    return all_nodes - reachable


def _compute_recursive(call_map: CallMap) -> Set[str]:
    recursive = set()
    for f, callees in call_map.items():
        if f in callees:
            recursive.add(f)
    return recursive


def _compute_scc(call_map: CallMap) -> Set[str]:
    G = _build_nx_graph(call_map)
    scc_nodes: Set[str] = set()
    for comp in nx.strongly_connected_components(G):
        if len(comp) > 1:
            scc_nodes.update(comp)
    return scc_nodes


def _compute_high_fanout(call_map: CallMap, threshold: int) -> Set[str]:
    return {f for f, callees in call_map.items() if len(callees) >= threshold}


def _ensure_all_functions(func_infos: FuncInfoMap, call_map: CallMap) -> None:
    all_nodes = set(call_map.keys())
    for dsts in call_map.values():
        all_nodes.update(dsts)

    for name in all_nodes:
        if name not in func_infos:
            func_infos[name] = FunctionInfo(
                name=name,
                is_external=True,
                pseudocode="External / PLT function"
            )


def analyze_callgraph(
    func_infos: FuncInfoMap,
    call_map: CallMap,
    clean: bool = False,
    high_fanout_threshold: int = 8,
) -> Tuple[FuncInfoMap, CallMap, Dict[str, str]]:
    """
    Returns:
      - possibly pruned func_infos
      - possibly pruned call_map
      - categories: func_name -> one of
        {"dead", "external", "recursive", "scc", "high_fanout", "normal"}
    """
    _ensure_all_functions(func_infos, call_map)

    entrypoints = _find_entrypoints(func_infos, call_map)
    dead = _compute_dead(call_map, entrypoints)
    recursive = _compute_recursive(call_map)
    scc = _compute_scc(call_map)
    high_fanout = _compute_high_fanout(call_map, high_fanout_threshold)

    if clean:
        # Only keep nodes reachable from entrypoints
        alive = set(func_infos.keys()) - dead

        # Filter call_map
        new_call_map = {}
        for f in alive:
            new_call_map[f] = {c for c in call_map.get(f, set()) if c in alive}

        call_map = new_call_map

        # Filter func_infos
        func_infos = {f: info for f, info in func_infos.items() if f in alive}

        # Dead list becomes empty after removal
        dead = set()

    # categories with precedence:
    # dead > external > recursive > scc > high_fanout > normal
    categories: Dict[str, str] = {}
    for name, info in func_infos.items():
        if name in dead:
            cat = "dead"
        elif info.is_external:
            cat = "external"
        elif name in recursive:
            cat = "recursive"
        elif name in scc:
            cat = "scc"
        elif name in high_fanout:
            cat = "high_fanout"
        else:
            cat = "normal"
        categories[name] = cat

    return func_infos, call_map, categories
