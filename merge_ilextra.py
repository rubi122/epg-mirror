#!/usr/bin/env python3
"""Merge ilextra (yes i24/kalkala/channel16 + HOT CMS channels) into corrected.xml.
Strips stale tvteam blocks for those ids and appends the fresh Mac-built feed."""
import re
import sys
from datetime import datetime, timezone
import xml.etree.ElementTree as ET

REPLACE_IDS = {
    "ch2824", "ch3134", "channel16", "ch1171",
    # HOT CMS
    "ch1147", "ch1163", "ch1173", "ch1139", "ch1174",
    "ch1161", "ch1172", "ch1140", "ch1192", "ch1133",
    "ch1153", "ch1144", "ch1142", "ch1178", "ch1182",
    "ch1175", "ch2630",
    # Cellcom (live-block fallback when tvteam has no forward data)
    "ch2499", "ch2639", "ch2495", "ch2494", "ch2640", "hotisraelidrama.il", "ch1153", "ch2630", "ch1175",
}


def strip_ids(xml, ids):
    for cid in ids:
        xml = re.sub(r'<channel id="%s">.*?</channel>\s*' % re.escape(cid), "", xml, flags=re.S)
        xml = re.sub(r'<programme[^>]*channel="%s".*?</programme>\s*' % re.escape(cid), "", xml, flags=re.S)
    return xml


def main():
    base, extra, out = sys.argv[1], sys.argv[2], sys.argv[3]
    b = open(base, encoding="utf-8", errors="replace").read()
    e = open(extra, encoding="utf-8", errors="replace").read()
    # Only supersede a base station when this supplement actually carries its
    # current, dated programme. Reused IDs and generated hourly filler must
    # never erase the base provider's real guide.
    root = ET.fromstring(e)
    now = datetime.now(timezone.utc)
    programmes = [p for p in root.findall("programme")
                  if (p.findtext("title") or "").strip()
                  and not (p.findtext("title") or "").startswith("שידור חי · ")]
    eligible = set()
    for p in programmes:
        if p.get("channel") not in REPLACE_IDS:
            continue
        start, end = (datetime.strptime(p.attrib[k], "%Y%m%d%H%M%S %z") for k in ("start", "stop"))
        if start <= now < end:
            eligible.add(p.get("channel"))
    # TVTeam reuses ch2494 for Channel 16; never replace it with Cellcom Drama.
    eligible.discard("ch2494")
    b = strip_ids(b, eligible)
    nodes = [c for c in root.findall("channel") if c.get("id") in eligible]
    nodes.extend(p for p in programmes if p.get("channel") in eligible)
    frag = "\n".join(ET.tostring(node, encoding="unicode") for node in nodes)
    idx = b.rfind("</tv>")
    if idx == -1:
        open(out, "w", encoding="utf-8").write(b); return
    open(out, "w", encoding="utf-8").write(b[:idx] + frag + b[idx:])


if __name__ == "__main__":
    main()
