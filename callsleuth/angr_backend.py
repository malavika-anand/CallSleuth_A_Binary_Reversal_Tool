# angr_backend.py
import logging
from typing import Tuple
from collections import defaultdict

from analyzer import FunctionInfo, FuncInfoMap, CallMap


# -------------------------------------------------------------
# Suppress ALL angr, cle, vex, capstone logging
# -------------------------------------------------------------
logging.getLogger().setLevel(logging.ERROR)
for name in [
    "angr", "pyvex", "cle", "claripy",
    "angr.project", "angr.analyses",
    "angr.loader", "angr.block",
    "angr.engines", "capstone"
]:
    logging.getLogger(name).setLevel(logging.CRITICAL)


# -------------------------------------------------------------
# Extract C pseudocode if possible, else fallback safely
# -------------------------------------------------------------
def extract_pseudocode(func, proj, cfg):
    """
    Attempt:
       1. decompiler (C pseudocode)
       2. capstone assembly
       3. raw block.disassembly
       4. VEX pp()
       5. hex dump
    Always returns a STRING.
    """
    # ---- Attempt real decompilation ----
    try:
        decomp = proj.analyses.Decompiler(func, cfg=cfg)
        code = decomp.codegen.text
        if code and isinstance(code, str) and code.strip():
            return code
    except Exception:
        pass

    # ---- Try basic disassembly from blocks ----
    block_texts = []
    try:
        for i, block in enumerate(func.blocks):
            if i >= 5:
                break

            # Capstone pretty print
            try:
                if hasattr(block, "capstone") and block.capstone:
                    asm = block.capstone.pp()
                    if asm and asm.strip():
                        block_texts.append(asm)
                        continue
            except Exception:
                pass

            # .disassembly attribute
            try:
                if block.disassembly:
                    block_texts.append(str(block.disassembly))
                    continue
            except Exception:
                pass

            # VEX IRSB
            try:
                irsb = proj.factory.block(block.addr).vex
                block_texts.append(irsb.pp())
                continue
            except Exception:
                pass

            # hex dump
            try:
                block_texts.append(block.bytes.hex())
                continue
            except Exception:
                pass

            # fallback
            block_texts.append(f"<block 0x{block.addr:x}>")

        if block_texts:
            return "\n\n".join(block_texts)
    except Exception:
        pass

    # Final guaranteed fallback
    return f"<no pseudocode available for {func.name}>"


# -------------------------------------------------------------
# Main function: produce func_infos + call_map
# -------------------------------------------------------------
def analyze_binary_with_angr(path: str) -> Tuple[FuncInfoMap, CallMap]:
    try:
        import angr
    except ImportError as e:
        raise RuntimeError("Install angr via: pip install angr") from e

    proj = angr.Project(path, auto_load_libs=False)
    cfg = proj.analyses.CFGFast(normalize=True)

    func_infos: FuncInfoMap = {}
    call_map: CallMap = defaultdict(set)

    # ------------------------------
    # PROCESS FUNCTIONS
    # ------------------------------
    for func in cfg.kb.functions.values():
        name = func.name

        if name in func_infos:
            continue

        is_external = bool(
            getattr(func, "is_plt", False)
            or getattr(func, "is_simprocedure", False)
        )

        pseudocode = extract_pseudocode(func, proj, cfg)

        func_infos[name] = FunctionInfo(
            name=name,
            is_external=is_external,
            pseudocode=pseudocode
        )

    # ------------------------------
    # BUILD CALL GRAPH
    # ------------------------------
    for func in cfg.kb.functions.values():
        src = func.name

        for callsite in func.get_call_sites():
            try:
                target_addr = func.get_call_target(callsite)
            except Exception:
                continue

            if not target_addr:
                continue

            target = cfg.kb.functions.get(target_addr)
            if not target:
                continue

            call_map[src].add(target.name)

    # Ensure all appear
    for f in func_infos.keys():
        call_map.setdefault(f, set())

    return func_infos, call_map
