"""Record the precise runtime library and the available proof inputs, without claiming a proof run."""

import hashlib
import json
from pathlib import Path


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def proof_inventory(root):
    root = Path(root)
    if not root.is_dir():
        return {"available": False, "files": {}}
    files = {
        str(p.relative_to(root)): sha256(p)
        for p in sorted(root.rglob("*"))
        if p.is_file() and p.suffix in (".py", ".cl", ".asm", ".xlsx")
    }
    return {
        "available": True,
        "files": files,
        "note": "Inventory only; hashes do not establish proof success or model-to-binary equivalence.",
    }


def write_provenance(cpp_path, functions, version, prime, proof_root=None):
    folder = Path(cpp_path).parent
    proof_root = (
        Path(proof_root)
        if proof_root
        else Path(__file__).resolve().parents[2] / "Verify_Assembly_Functions"
    )
    inventory = proof_inventory(proof_root)
    libraries = {
        name: sha256(folder / name)
        for name in ("fr.asm", "fr.cpp", "fr.hpp")
        if (folder / name).is_file()
    }
    record = {
        "circom_version": version,
        "prime": prime,
        "libraries_sha256": libraries,
        "modeled_Fr_functions": sorted(functions),
        "proof_root": str(proof_root),
        "proof_inventory": inventory,
        "assembly_matches_proof_input": (
            libraries.get("fr.asm") == inventory["files"].get("fr.asm")
        )
        if "fr.asm" in libraries and "fr.asm" in inventory["files"]
        else None,
    }
    path = folder / "verification_provenance.json"
    path.write_text(json.dumps(record, indent=2) + "\n")
    return str(path)
