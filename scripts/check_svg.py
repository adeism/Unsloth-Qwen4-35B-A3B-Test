"""Validator SVG sederhana: cek well-formed XML, root <svg>, dan ukuran."""

import json
import sys
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"


def validate_svg(svg_text: str) -> dict:
    report = {"valid": False, "checks": {}, "errors": []}

    # 1. Well-formed XML
    try:
        root = ET.fromstring(svg_text)
        report["checks"]["well_formed_xml"] = True
    except ET.ParseError as e:
        report["checks"]["well_formed_xml"] = False
        report["errors"].append(f"XML parse error: {e}")
        return report

    # 2. Root element harus <svg>
    tag = root.tag.split("}")[-1]
    report["checks"]["root_is_svg"] = tag == "svg"
    if tag != "svg":
        report["errors"].append(f"Root element bukan <svg> melainkan <{tag}>")

    # 3. Ukuran konten masuk akal
    report["checks"]["size_bytes"] = len(svg_text.encode("utf-8"))
    report["checks"]["size_ok"] = 200 <= len(svg_text) <= 200_000

    # 4. Elemen gambar yang berarti (bukan svg kosong)
    elem_count = sum(1 for _ in root.iter())
    report["checks"]["element_count"] = elem_count
    report["checks"]["has_content"] = elem_count >= 5

    report["valid"] = all([
        report["checks"]["well_formed_xml"],
        report["checks"]["root_is_svg"],
        report["checks"]["size_ok"],
        report["checks"]["has_content"],
    ])
    return report


if __name__ == "__main__":
    text = open(sys.argv[1], encoding="utf-8").read()
    report = validate_svg(text)
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["valid"] else 1)
