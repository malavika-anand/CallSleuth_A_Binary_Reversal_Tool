# main.py
import argparse
import os

from analyzer import analyze_c_source, analyze_callgraph
from angr_backend import analyze_binary_with_angr
from graph_builder import build_graphviz_and_layout
from interactive_view import build_interactive_html


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="CallSleuth: Call-graph analysis & interactive HTML visualization"
    )
    p.add_argument("input", help="Input file: C source or compiled binary")

    p.add_argument(
        "--binary",
        action="store_true",
        help="Treat input as compiled binary and use angr CFGFast",
    )

    p.add_argument(
        "--clean",
        action="store_true",
        help="Remove CRT/runtime noise by keeping only functions reachable from main-like entrypoints",
    )

    p.add_argument(
        "--high-fanout",
        type=int,
        default=8,
        help="Threshold for high fan-out dispatcher detection (default: 8)",
    )

    p.add_argument(
        "-o",
        "--output",
        default="callgraph.html",
        help="Output HTML file name (stored under sample_results/interactive_html/)",
    )

    return p.parse_args()

def main():
    args = parse_args()
    
    print(f"[CallSleuth] Analyzing input file: {args.input}")

    if not os.path.exists(args.input):
        raise SystemExit(f"Input file not found: {args.input}")

    if args.binary:
        print("[CallSleuth] Using angr to analyze binary. Please wait...")
        func_infos, call_map = analyze_binary_with_angr(args.input)
    else:
        print("[CallSleuth] Analyzing C source file. Please wait...")
        func_infos, call_map = analyze_c_source(args.input)
        
    print(f"[CallSleuth] Analyzed {len(func_infos)} functions.")

    func_infos, call_map, categories = analyze_callgraph(
        func_infos,
        call_map,
        clean=args.clean,
        high_fanout_threshold=args.high_fanout,
    )
    
    print("[CallSleuth] Building graph layout with GraphViz. Almost there!")

    positions = build_graphviz_and_layout(func_infos, call_map)
    output_path = build_interactive_html(
    func_infos=func_infos,
    call_map=call_map,
    positions=positions,
    categories=categories,
    output_name=args.output,
    filename=os.path.basename(args.input),
    )

    print(f"[CallSleuth] Interactive HTML written to: {output_path}")


if __name__ == "__main__":
    main()
