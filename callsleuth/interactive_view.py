# interactive_view.py
import json
import os
from pyvis.network import Network

from analyzer import FuncInfoMap, CallMap
from graph_builder import PositionMap


COLOR_MAP = {
    "normal": "lightblue",
    "recursive": "red",
    "scc": "orange",
    "high_fanout": "yellow",
    "dead": "gray",
    "external": "cyan",
}


HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>CallSleuth Visualization</title>

<style>
body, html {
    margin: 0;
    padding: 0;
    height: 100%;
    background-color: black;
    overflow: hidden;
    font-family: Helvetica, sans-serif;
}

/* MAIN LAYOUT */
#container {
    display: flex;
    flex-direction: column;
    height: 100%;
    width: 100%;
}

/* HEADER */
#header {
    height: 60px;
    background-color: #222;
    border-bottom: 2px solid #444;
    padding: 10px 20px;
    color: white;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 15px;
}

#legend span {
    margin-right: 12px;
}

/* BODY */
#main {
    display: flex;
    width: 100%;
    height: calc(100% - 60px);
}

/* LEFT GRAPH AREA */
#graphPane {
    width: 55%;
    height: 100%;
    border-right: 2px solid #444;
}

/* PyVis container override */
#graphPane > div {
    width: 100% !important;
    height: 100% !important;
}

/* RIGHT PSEUDOCODE PANEL */
#codePane {
    width: 45%;
    height: 100%;
    color: white;
    padding: 20px;
    overflow-y: scroll;
    white-space: pre-wrap;
    font-family: Menlo, monospace;
    background-color: #111;
}

#codePane h2 {
    margin-top: 0;
    padding-bottom: 10px;
    border-bottom: 2px solid #444;
}
</style>

</head>

<body>

<div id="container">

    <!-- HEADER -->
    <div id="header">
        <div id="headerTitle">CallSleuth — Analyzing: {{FILENAME}}</div>

        <div id="legend">
            <span style="color: lightblue;">■ normal</span>
            <span style="color: red;">■ recursive</span>
            <span style="color: orange;">■ SCC</span>
            <span style="color: yellow;">■ high fan-out</span>
            <span style="color: gray;">■ dead</span>
            <span style="color: cyan;">■ external</span>
        </div>
    </div>

    <!-- MAIN SPLIT PANE -->
    <div id="main">
        <div id="graphPane">
            {{GRAPH_DIV}}
        </div>

        <div id="codePane">
            <h2>Function Viewer</h2>
            <div id="codeText">Click a node to view pseudocode or disassembly.</div>
        </div>
    </div>

</div>

<script>
var functionData = {{FUNCTION_DATA_JSON}};

setTimeout(function () {
    if (typeof network !== "undefined") {
        network.on("click", function (params) {
            if (!params.nodes || params.nodes.length === 0) return;

            var id = params.nodes[0];
            var info = functionData[id];
            if (!info) return;

            document.getElementById("codeText").textContent = info.pseudocode;
        });
    }
}, 500);
</script>

{{PYVIS_SCRIPTS}}

</body>
</html>
"""


def build_interactive_html(
    func_infos: FuncInfoMap,
    call_map: CallMap,
    positions: PositionMap,
    categories: dict,
    output_name: str,
    filename: str = "",
) -> str:
    """
    Build the full-page interactive HTML UI with:
      - Graph on the left
      - Pseudocode panel on the right
      - Header + legend
      - Deterministic GraphViz coordinates
    """

    out_dir = os.path.join("sample_results")
    os.makedirs(out_dir, exist_ok=True)
    output_path = os.path.join(out_dir, output_name)

    # Build PyVis network (no physics)
    net = Network(height="100%", width="100%", directed=True, bgcolor="#000000")
    net.toggle_physics(False)

    # Build JSON metadata
    func_data = {}
    for name, info in func_infos.items():
        func_data[name] = {
            "category": categories.get(name, "normal"),
            "pseudocode": info.pseudocode or "<no pseudocode>",
            "is_external": info.is_external,
        }

    # Add nodes with GraphViz coords
    for name in func_infos.keys():
        cat = categories.get(name, "normal")
        color = COLOR_MAP.get(cat, "lightblue")

        x, y = positions.get(name, (0.0, 0.0))
        scale = 100
        px = x * scale
        py = -y * scale

        net.add_node(
            name,
            label=name,
            color=color,
            x=px,
            y=py,
            physics=False,
            shape="box",
        )

    # Add edges
    for src, dsts in call_map.items():
        for dst in dsts:
            net.add_edge(src, dst, arrows="to", color="white")

    # Generate PyVis HTML (to extract DIV + scripts)
    raw_html = net.generate_html(notebook=False)

    # Extract the PyVis DIV
    try:
        graph_div = raw_html.split("<body>")[1].split("</body>")[0]
        graph_div = graph_div.split("<script")[0]  # take only the DIV portion
    except:
        graph_div = "<div>Error parsing PyVis HTML</div>"

    # Extract PyVis scripts
    try:
        script_html = "<script" + "<script".join(
            raw_html.split("<script")[1:]
        )
    except:
        script_html = ""

    # Build final HTML
    final_html = (
        HTML_TEMPLATE
        .replace("{{GRAPH_DIV}}", graph_div)
        .replace("{{PYVIS_SCRIPTS}}", script_html)
        .replace("{{FUNCTION_DATA_JSON}}", json.dumps(func_data))
        .replace("{{FILENAME}}", filename)
    )

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(final_html)

    return output_path
