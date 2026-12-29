#!/usr/bin/env python3
"""Normalize carrier overlay configuration resources (stdlib only).

Sources of truth (SHA-256 pinned official assets, never modified here):
  Resources/<carrier>_bundle_carrier.plist + <carrier>_bundle_root_override.plist

Outputs regenerated:
  Resources/<carrier>_official_742_clean.plist  (Overlay base, per Apple override merge semantics)
  Resources/<carrier>_official_base.plist       (clean base + official DerPri declaration)
  Resources/cbn_73_fallback.plist               (mirrors cbn_official_base.plist)

Usage:
  python scripts/normalize_carrier_configs.py           # rewrite resources
  python scripts/normalize_carrier_configs.py --check   # verify resources are up to date
"""
import copy
import os
import plistlib
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES_DIR = os.path.join(REPO_ROOT, "Resources")

# Full PLMN lists supported by each carrier (keep in sync with StandaloneEngine mccmncListForCarrierType:)
CARRIER_PLMNS = {
    "cmcc": ["46000", "46002", "46004", "46007", "46008", "46013"],
    "unicom": ["46001", "46006", "46009", "46010"],
    "telecom": ["46011", "46003", "46005", "46012"],
}
CARRIERS = ("cmcc", "unicom", "telecom")
# Automatic mode must never hardcode CarrierDomain for these carriers (cold SIM PLMNs break voice).
NO_HARDCODED_CARRIER_DOMAIN = ("cmcc", "unicom")


def load_plist(path):
    with open(path, "rb") as fp:
        return plistlib.load(fp)


def plist_format(path):
    with open(path, "rb") as fp:
        head = fp.read(6)
    return plistlib.FMT_BINARY if head == b"bplist" else plistlib.FMT_XML


def save_plist(path, data, fmt):
    with open(path, "wb") as fp:
        plistlib.dump(data, fp, fmt=fmt, sort_keys=True)


def merge_override(base, override):
    """Merge an Apple carrier override dict onto base plist.

    Semantics: keys named in a dict's ``_Exclude`` array are removed from the
    result at that level (whether they came from base or override); the
    ``_Exclude`` marker itself is never carried into the merged result. Plain
    dicts merge recursively; all other values replace.
    """
    out = copy.deepcopy(base) if isinstance(base, dict) else {}
    if not isinstance(override, dict):
        return out
    excluded = set(override.get("_Exclude") or [])
    for k in excluded:
        out.pop(k, None)
    for k, v in override.items():
        if k == "_Exclude" or k in excluded:
            continue
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge_override(out[k], v)
        elif isinstance(v, dict):
            out[k] = merge_override({}, v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def normalize_clean(carrier_type, merged):
    merged.pop("_Exclude", None)
    # 5G SA switch visible + enabled by default + VoNR switch + keep 5GA (NRCA) indicator (all four carriers).
    merged["Show5GStandaloneSwitch"] = True
    merged["Enable5GStandaloneByDefault"] = True
    merged["ShowVoNRSwitch"] = True
    merged["SupportsVoNR"] = True
    merged["DataIndicatorOverrideForNRMmwave"] = "NRCA"
    # SupportedSIMs must cover every PLMN of this carrier, not only the primary/secondary MNCs.
    sims = list(merged.get("SupportedSIMs") or [])
    for code in CARRIER_PLMNS[carrier_type]:
        if code not in sims:
            sims.append(code)
    merged["SupportedSIMs"] = sims
    # Never hardcode IMS carrier domain for cmcc/unicom in automatic mode.
    if carrier_type in NO_HARDCODED_CARRIER_DOMAIN:
        ims = merged.get("IMSConfig")
        if isinstance(ims, dict):
            ims.pop("SIM", None)
    return merged


def build_carrier(carrier_type):
    carrier = load_plist(os.path.join(RES_DIR, f"{carrier_type}_bundle_carrier.plist"))
    override = load_plist(os.path.join(RES_DIR, f"{carrier_type}_bundle_root_override.plist"))
    clean = normalize_clean(carrier_type, merge_override(carrier, override))

    base = copy.deepcopy(clean)
    base["DerPriFileName"] = override.get("DerPriFileName", "overrides_V53_V54_V57.der.pri")
    base["DerPriFileVersion"] = override.get("DerPriFileVersion", "6.2.162")
    return clean, base


def containers_with_exclude(node):
    hits = []
    if isinstance(node, dict):
        if "_Exclude" in node:
            hits.append("_Exclude")
        for k, v in node.items():
            if isinstance(v, (dict, list)):
                hits.extend(containers_with_exclude(v))
    elif isinstance(node, list):
        for v in node:
            if isinstance(v, (dict, list)):
                hits.extend(containers_with_exclude(v))
    return hits


def main():
    check_only = "--check" in sys.argv[1:]
    planned = []
    for ct in CARRIERS:
        clean, base = build_carrier(ct)
        planned.append((f"{ct}_official_742_clean.plist", clean))
        planned.append((f"{ct}_official_base.plist", base))

    cbn_base_path = os.path.join(RES_DIR, "cbn_official_base.plist")
    cbn_fallback = copy.deepcopy(load_plist(cbn_base_path))
    cbn_fallback["Show5GStandaloneSwitch"] = True
    cbn_fallback["Enable5GStandaloneByDefault"] = True
    cbn_fallback["ShowVoNRSwitch"] = True
    cbn_fallback["SupportsVoNR"] = True
    cbn_fallback["DataIndicatorOverrideForNRMmwave"] = "NRCA"
    planned.append(("cbn_73_fallback.plist", cbn_fallback))

    drift = []
    for fn, data in planned:
        path = os.path.join(RES_DIR, fn)
        # Validate merged result never leaks Apple merge markers.
        if containers_with_exclude(data):
            raise SystemExit(f"{fn}: merged result still contains _Exclude markers")
        if check_only:
            cur = load_plist(path)
            if cur != data:
                drift.append(fn)
        else:
            save_plist(path, data, plist_format(path))
            print(f"wrote {fn} ({len(data)} keys)")

    if check_only:
        if drift:
            print("out-of-date resources: " + ", ".join(drift))
            return 1
        print(f"[OK] {len(planned)} carrier overlay resources are normalized")
    return 0


if __name__ == "__main__":
    sys.exit(main())
