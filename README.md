# CallSleuth: A Binary Reversal Tool

## Overview: 
CallSleuth is a static analysis tool that generates interactive HTML call graphs for both C source programs and compiled binaries (Windows EXE, Linux ELF).
It uses: 
1. **angr**: To analyze functions and decompile pseudocode
2. **GraphViz**: To compute graph layout
3. **PyVis**: To render an interactive graph view

The tool highlights recursion, dead code, PLT functions, runtime noise, high fan-out functions, and exposes on-click pseudocode inside the HTML interface.
It is designed for students, reverse engineers, and anyone exploring program structure visually.


## Features:
1. **Static Call Graph Extraction** supports:
   - C Source files via built-in paarser
   - Binaries through `angr`'s CGF
  It then produces a clean and accurate call graph. 

2. **Interactive Graph with Semantic Colors**
   Each function node is colored based on its type. 
   - Recursive Function: Red
   - SCC Cycle: Orange
   - Dead Function (Available only in C mode): Gray
   - High Fan-Outs: Yellow
   - PLT/Library Call: Cyan
   - Normal Function: Blue

3. **Pseudocode on Click**
   Click any function in the HTML graph to display:
   - `angr` decompiled pseudocode (if available)
   - Fallback disassembly
   - Clean formatted output
  
4. **Noise Cleanup Mode**
   - `--clean` removes CRT startup functions, MINGW boilerplate, PLT Wrappers and Compiler-           generated helpers.

## Limitations: 
1. Pseudocode Quality: `angr` is not a full decompiler. Pseudocode for optimized/stripped binaries may be incomplete or replaced with IR/disassembly
2. Dead Code Detection Works Only for Source Files
3. Large Binaries mean large Graphs: Some EXEs (e.g., MinGW C runtime) contain hundreds of        nodes. Use --clean to filter out noise
4. Requires GraphViz Installed System-Wide

## Installation:
1. Install Python Dependencies:
   `pip install angr pyvis graphviz`

2. Install GraphViz
   - Windows: (https://graphviz.org/download/)
   - macOS:
     `brew install graphviz`
   - Linux:
     `sudo apt install graphviz`

## Steps to Run the Tool:
**Step 1: Compile the same C files:**
Example files are located in `examples/`

 - Windows/MinGW:
   `gcc examples/<file_name>.c -o examples/<file_name>.exe`
  
 - Linux/Mac:
   `gcc examples/<file_name>.c -o examples/<file_name>`

**Step 2: Run CallSleuth on a Binary**
 - Generate an interactive HTML view
   `python callsleuth/main.py examples/<file_name>.exe --binary --clean -o <file_name>.html`

**Step 3: Open your Graph**
Results will appear under
`sample_results/
    <file_name1>.html
    <file_name2>.html`
Open the HTML file in your browser and drag, zoom, click nodes to view pseudocode.

**Additional Command**
1. Analyze C source directly
   `python callsleuth/main.py examples/<file_name>.c -o  <file_name>.html`

## References:
1. ChatGPT: (https://chatgpt.com/share/69377e52-bd18-800b-a60b-c6283e79ffb2)
2. `angr`: (https://angr.io)
3. GraphViz: (https://graphviz.org)
4. PyVis: (https://pyvis.readthedocs.io)


