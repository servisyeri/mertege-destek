"""Validate native Windows version receipts; this does not validate signatures."""
import argparse
import json
from pathlib import Path, PureWindowsPath


def verify(records, version="1.5.5.74"):
    if version not in {"1.5.5.74", "1.5.5.75"}:
        raise ValueError("Unsupported candidate version")
    paths = [PureWindowsPath(record["path"]) for record in records]
    if len(set(paths)) != 3:
        raise ValueError("Expected three distinct artifact paths")
    names = [path.name for path in paths]
    if sorted(names) != ["MertegeDestek.exe", "MertegeDestek.exe", "librustdesk.dll"]:
        raise ValueError("Expected wrapper, inner EXE and own Rust DLL")
    libraries = [path for path in paths if path.name == "librustdesk.dll"]
    stage = libraries[0].parent
    if stage.name != "MertegeDestek-stage" or set(paths) != {stage / "librustdesk.dll", stage / "MertegeDestek.exe", stage.parent / "MertegeDestek.exe"}:
        raise ValueError("Expected wrapper and both members of the same portable stage")
    expected = {"CompanyName": "Markatim Ltd. Şti.", "ProductName": "Mertege Destek", "FileVersion": version, "ProductVersion": version}
    for record, name in zip(records, names):
        if not record["versionResourcePresent"] or not record["strings"]:
            raise ValueError("Missing metadata: " + record["path"])
        fixed = record.get("fixed", {})
        if fixed.get("fileVersion") != version or fixed.get("productVersion") != version or fixed.get("fileType") != (2 if name.endswith(".dll") else 1):
            raise ValueError("Wrong fixed metadata: " + record["path"])
        for locale, fields in record["strings"].items():
            if any(fields.get(key) != value for key, value in expected.items()) or fields.get("OriginalFilename") != name:
                raise ValueError("Wrong string metadata: " + record["path"] + " " + locale)
            if "Purslane" not in fields.get("LegalCopyright", ""):
                raise ValueError("Upstream copyright not retained")
    return {"metadata": "PASS", "ownBinaries": 3, "signatureVerified": False, "customerAccepted": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--version", choices=["1.5.5.74", "1.5.5.75"], default="1.5.5.74")
    args = parser.parse_args()
    print(json.dumps(verify(json.loads(args.receipt.read_text()), args.version), indent=2))
