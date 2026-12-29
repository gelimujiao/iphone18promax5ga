#!/usr/bin/env python3
"""Repository invariant checker for Operator 5GA Helper (stdlib only)."""
import hashlib
import os
import plistlib
import re
import struct
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CBN_DIR = os.path.join(REPO_ROOT, "CBN5GTool")
RES_DIR = os.path.join(REPO_ROOT, "Resources")


def strip_comments_and_strings(text: str) -> str:
    out = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
        elif c == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
        elif c == '"':
            i += 1
            while i < n:
                if text[i] == "\\":
                    i += 2
                elif text[i] == '"':
                    i += 1
                    break
                else:
                    i += 1
        elif c == "'":
            i += 1
            while i < n:
                if text[i] == "\\":
                    i += 2
                elif text[i] == "'":
                    i += 1
                    break
                else:
                    i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def check_plists() -> None:
    paths = [os.path.join(CBN_DIR, "Info.plist")] + sorted(
        os.path.join(RES_DIR, f) for f in os.listdir(RES_DIR) if f.endswith(".plist")
    )
    for p in paths:
        with open(p, "rb") as fp:
            plistlib.load(fp)
    print(f"[OK] Validated {len(paths)} plist files")


def check_carrier_invariants() -> None:
    expected = {
        "cbn_official_base.plist": None,
        "cbn_73_fallback.plist": None,
        "cmcc_official_742_clean.plist": None,
        "cmcc_official_base.plist": None,
        "unicom_official_742_clean.plist": None,
        "unicom_official_base.plist": None,
        "telecom_official_742_clean.plist": "ims.mnc011.mcc460.3gppnetwork.org",
        "telecom_official_base.plist": "ims.mnc011.mcc460.3gppnetwork.org",
    }
    for fn, exp_sim in expected.items():
        with open(os.path.join(RES_DIR, fn), "rb") as fp:
            d = plistlib.load(fp)
        assert d.get("Show5GStandaloneSwitch") is True, f"{fn}: Show5GStandaloneSwitch != True"
        assert d.get("Enable5GStandaloneByDefault") is True, f"{fn}: Enable5GStandaloneByDefault != True"
        assert d.get("ShowVoNRSwitch") is True, f"{fn}: ShowVoNRSwitch != True"
        assert d.get("SupportsVoNR") is True, f"{fn}: SupportsVoNR != True"
        assert d.get("DataIndicatorOverrideForNRMmwave") == "NRCA", f"{fn}: NRCA != 'NRCA'"
        got_sim = (d.get("IMSConfig", {}).get("SIM") or {}).get("CarrierDomain")
        assert got_sim == exp_sim, f"{fn}: IMSConfig.SIM.CarrierDomain={got_sim!r}, expected {exp_sim!r}"

    carriers = {
        "cmcc": ["46000", "46002", "46004", "46007", "46008", "46013"],
        "unicom": ["46001", "46006", "46009", "46010"],
        "telecom": ["46011", "46003", "46005", "46012"],
    }
    required_ims = {"ConferenceCalling", "Media", "SMS", "Signaling", "Voice", "XCAP"}
    for ct, plmns in carriers.items():
        for suffix in ("_official_742_clean.plist", "_official_base.plist"):
            fn = ct + suffix
            with open(os.path.join(RES_DIR, fn), "rb") as fp:
                d = plistlib.load(fp)
            assert d.get("DerPriFileVersion") == "6.2.162", f"{fn}: DerPriFileVersion != 6.2.162"
            assert d.get("DerPriFileName"), f"{fn}: DerPriFileName missing"
            sims = set(d.get("SupportedSIMs") or [])
            missing = [p for p in plmns if p not in sims]
            assert not missing, f"{fn}: SupportedSIMs missing {missing}"
            ims_keys = set((d.get("IMSConfig") or {}).keys())
            assert required_ims.issubset(ims_keys), f"{fn}: IMSConfig missing {required_ims - ims_keys}"
            # Merge directives must never leak into deployed overlay dictionaries.
            assert "_Exclude" not in d, f"{fn}: top-level _Exclude leaked into merged config"
            attach = d.get("AttachAPN") or {}
            assert "_Exclude" not in attach, f"{fn}: AttachAPN._Exclude leaked into merged config"
            if ct in ("unicom", "telecom"):
                assert "EnableLTEAfterUpgrade" not in d, f"{fn}: EnableLTEAfterUpgrade should be excluded by override"
            if ct == "telecom":
                assert "CDMAInternationalRoaming" not in d, f"{fn}: CDMAInternationalRoaming should be excluded by override"
                assert "3GPP2" not in attach, f"{fn}: AttachAPN.3GPP2 should be excluded by override"

    with open(os.path.join(RES_DIR, "cbn_official_base.plist"), "rb") as fp:
        cbn = plistlib.load(fp)
    with open(os.path.join(RES_DIR, "cbn_73_fallback.plist"), "rb") as fp:
        cbn_fb = plistlib.load(fp)
    assert cbn_fb == cbn, "cbn_73_fallback.plist must match cbn_official_base.plist"
    ims_keys = set(cbn.get("IMSConfig", {}).keys())
    required_cbn_ims = {"ConferenceCalling", "Media", "SMS", "Signaling", "Voice", "XCAP"}
    assert required_cbn_ims.issubset(ims_keys), f"cbn_official_base.plist missing IMSConfig keys: {required_cbn_ims - ims_keys}"
    print("[OK] Verified 8 overlay bases (SA=True, VoNR=True, NRCA=NRCA, IMSConfig.SIM exact, CBN IMSConfig complete)")


def check_objc_and_sha_pins() -> None:
    for fn in sorted(os.listdir(CBN_DIR)):
        if not fn.endswith((".h", ".m")):
            continue
        with open(os.path.join(CBN_DIR, fn), "r", encoding="utf-8") as fp:
            src = fp.read()
        stripped = strip_comments_and_strings(src)
        stack = []
        pairs = {")": "(", "]": "[", "}": "{"}
        for ch in stripped:
            if ch in "([{":
                stack.append(ch)
            elif ch in ")]}":
                assert stack and stack[-1] == pairs[ch], f"{fn}: unbalanced {ch}"
                stack.pop()
        assert not stack, f"{fn}: unclosed delimiters {stack}"

    with open(os.path.join(CBN_DIR, "StandaloneEngine.h"), "r", encoding="utf-8") as fp:
        hdr = fp.read()
    with open(os.path.join(CBN_DIR, "StandaloneEngine.m"), "r", encoding="utf-8") as fp:
        eng = fp.read()
    with open(os.path.join(CBN_DIR, "ViewController.m"), "r", encoding="utf-8") as fp:
        vc = fp.read()

    for m in re.findall(r"^[-+]\s*\([^)]+\)\s*([A-Za-z_][A-Za-z0-9_]*)(?::|;)", hdr, re.M):
        pat = rf"^[-+]\s*\([^)]+\)\s*{re.escape(m)}(?:\s*:|\s*\{{)"
        assert re.search(pat, eng, re.M), f"StandaloneEngine.h method {m} missing in .m"

    norm_defs = re.findall(r"^static NSString \*SA_NormalizePrivateVar\(", eng, re.M)
    assert len(norm_defs) == 1, f"Expected 1 SA_NormalizePrivateVar definition, found {len(norm_defs)}"
    assert len(re.findall(r"^static NSData \*SA_LoadAndVerifyBundledAsset\(", eng, re.M)) == 1, (
        "Expected SA_LoadAndVerifyBundledAsset helper"
    )
    assert len(re.findall(r"^static NSString \*SA_ExtractOverlayVersion\(", eng, re.M)) == 1, (
        "Expected SA_ExtractOverlayVersion helper"
    )
    assert '@[@"73.0", @"74.0", @"74.0.2"]' in eng, "Expected ensured overlay list to cover 73.0, 74.0, and 74.0.2"
    assert "restoreOfficialCleanFallbackForCarrierType:" in eng, "Missing official fallback restore"
    assert "deepResetCarrierForType:" in eng, "Missing deep reset method"
    assert "cleanupOldAutoBackupsKeepRecent:" in eng, "Missing auto snapshot cleanup method"
    assert "verifyBundledAssets" in eng, "Missing bundled asset self-check method"
    assert "onOfficialFallbackTapped:" in vc, "Missing official fallback UI entry"
    assert "onCleanupAutoBackupsTapped" in vc, "Missing cleanup UI entry"

    # Regression 1: installOtherCarrierForSlot: must roll back on !ok before returning YES.
    m_inst_other = re.search(
        r"-\s*\(BOOL\)\s*installOtherCarrierForSlot:[^\n;]*\{\n(.*?)^\}", eng, re.S | re.M
    )
    assert m_inst_other, "Missing installOtherCarrierForSlot: implementation"
    inst_other_body = m_inst_other.group(1)
    idx_rollback = inst_other_body.find("if (!ok)")
    assert idx_rollback != -1, "installOtherCarrierForSlot: missing if (!ok) rollback branch"
    assert "restoreFromSnapshotDirUnlocked:snapDir" in inst_other_body[idx_rollback:], (
        "installOtherCarrierForSlot: !ok branch must call restoreFromSnapshotDirUnlocked:snapDir"
    )
    idx_ret_yes = inst_other_body.rfind("return YES;")
    assert idx_ret_yes != -1 and idx_rollback < idx_ret_yes, (
        "installOtherCarrierForSlot: if (!ok) rollback must appear before return YES"
    )

    # Regression 2: restoreFromSnapshotDirUnlocked: must use single writeErrs array and check it before locking dirs.
    m_restore = re.search(
        r"-\s*\(BOOL\)\s*restoreFromSnapshotDirUnlocked:[^\n;]*\{\n(.*?)^\}", eng, re.S | re.M
    )
    assert m_restore, "Missing restoreFromSnapshotDirUnlocked: implementation"
    restore_body = m_restore.group(1)
    assert "if (writeErrs.count > 0)" in restore_body, (
        "restoreFromSnapshotDirUnlocked: must check if (writeErrs.count > 0)"
    )
    assert "if (failMsgs.count == 0)" not in restore_body and "failMsgs" not in restore_body, (
        "restoreFromSnapshotDirUnlocked: must not use split failMsgs array"
    )

    # Regression 3: createManualBackupWithNote: must have no unreachable code after @finally unlock block.
    m_manual_bk = re.search(
        r"-\s*\(nullable NSDictionary \*\)\s*createManualBackupWithNote:[^\n;]*\{\n(.*?)^\}",
        eng,
        re.S | re.M,
    )
    assert m_manual_bk, "Missing createManualBackupWithNote: implementation"
    manual_bk_body = m_manual_bk.group(1)
    fin_idx = manual_bk_body.rfind("@finally")
    assert fin_idx != -1, "createManualBackupWithNote: missing @finally unlock"
    after_finally = re.sub(r"^\s*\{\s*\[opLockRef unlock\];\s*\}\s*", "", manual_bk_body[fin_idx + len("@finally"):]).strip()
    assert after_finally == "", (
        f"createManualBackupWithNote: has unreachable code after @finally: {after_finally[:80]!r}"
    )

    # Regression 4: ViewController refreshBothSlotsReadOnly must not directly access _manualType1/_manualType2.
    m_refresh = re.search(
        r"-\s*\(void\)\s*refreshBothSlotsReadOnly\s*\{(.*?)^\}", vc, re.S | re.M
    )
    assert m_refresh, "Missing refreshBothSlotsReadOnly implementation in ViewController.m"
    refresh_body = strip_comments_and_strings(m_refresh.group(1))
    assert "_manualType1" not in refresh_body and "_manualType2" not in refresh_body, (
        "ViewController refreshBothSlotsReadOnly must use synchronized locals mt1/mt2 instead of raw _manualType1/_manualType2"
    )

    # Regression 5: VC-Engine dictionary key parity for status and backup summaries.
    m_status = re.search(
        r"-\s*\(NSDictionary \*\)\s*statusWithSlot:\(NSString \*\)slot carrierType:\(NSString \*\)type\s*\{(.*?)^\}",
        eng,
        re.S | re.M,
    )
    assert m_status, "Missing statusWithSlot:carrierType: implementation"
    eng_st_keys = set(re.findall(r'@"([a-z0-9_]+)":', m_status.group(1)))
    vc_st_keys = set(re.findall(r'\bst\[@"([a-z0-9_]+)"\]', vc))
    assert vc_st_keys and vc_st_keys.issubset(eng_st_keys), (
        f"ViewController reads status keys missing from statusWithSlot:carrierType:: {sorted(vc_st_keys - eng_st_keys)}"
    )

    m_bk = re.search(
        r"-\s*\(NSDictionary \*\)\s*backupSummaryFromDir:.*?\n(.*?)^\}", eng, re.S | re.M
    )
    assert m_bk, "Missing backupSummaryFromDir: implementation"
    eng_bk_keys = set(re.findall(r'@"([A-Za-z0-9_]+)":', m_bk.group(1)))
    vc_bk_keys = set(re.findall(r'\b(?:bk|created|imp)\[@"([A-Za-z0-9_]+)"\]', vc))
    assert vc_bk_keys and vc_bk_keys.issubset(eng_bk_keys), (
        f"ViewController reads backup keys missing from backupSummaryFromDir:: {sorted(vc_bk_keys - eng_bk_keys)}"
    )

    # Regression 6: SA_SafeSymlink must never fall back to destructive SA_EnsureSymlink.
    m_safe_sym = re.search(
        r"static BOOL SA_SafeSymlink\([^\n;]*\{\n(.*?)^\}", eng, re.S | re.M
    )
    assert m_safe_sym, "Missing SA_SafeSymlink implementation"
    assert "SA_EnsureSymlink(" not in strip_comments_and_strings(m_safe_sym.group(1)), (
        "SA_SafeSymlink must not fall back to SA_EnsureSymlink (would unlink existing valid symlink)"
    )

    # Regression 7: SA_WriteInPlace must attempt atomic mkstemp before any in-place ftruncate.
    m_wip = re.search(
        r"static BOOL SA_WriteInPlace\([^\n;]*\{\n(.*?)^\}", eng, re.S | re.M
    )
    assert m_wip, "Missing SA_WriteInPlace implementation"
    wip_body = strip_comments_and_strings(m_wip.group(1))
    idx_mkstemp = wip_body.find("mkstemp(")
    idx_ftrunc = wip_body.find("ftruncate(")
    assert idx_mkstemp != -1 and idx_ftrunc != -1 and idx_mkstemp < idx_ftrunc, (
        "SA_WriteInPlace must attempt atomic mkstemp+rename before in-place ftruncate"
    )

    # Regression 8: restoreForSlot: must sort install_* snapshots numerically via SA_CompareInstallDirNames.
    m_rfs = re.search(
        r"-\s*\(BOOL\)\s*restoreForSlot:[^\n;]*\{\n(.*?)^\}", eng, re.S | re.M
    )
    assert m_rfs, "Missing restoreForSlot: implementation"
    rfs_body = m_rfs.group(1)
    assert "SA_CompareInstallDirNames" in rfs_body, (
        "restoreForSlot: must use SA_CompareInstallDirNames for numeric install_* sorting"
    )
    assert "[instDirs sortUsingSelector:@selector(compare:)]" not in rfs_body, (
        "restoreForSlot: must not sort instDirs lexicographically"
    )

    # Regression 9: applyStatus:toSlot: must gate UIMenu rebuilds via refreshCarrierMenuForSlot:.
    m_apply = re.search(
        r"-\s*\(void\)\s*applyStatus:[^\n;]*\{\n(.*?)^\}", vc, re.S | re.M
    )
    assert m_apply, "Missing applyStatus:toSlot: implementation in ViewController.m"
    apply_body = strip_comments_and_strings(m_apply.group(1))
    assert "refreshCarrierMenuForSlot:" in apply_body, (
        "applyStatus:toSlot: must call refreshCarrierMenuForSlot: instead of unconditionally rebuilding UIMenu"
    )
    assert "b.changeBtn.menu = [self carrierMenuForSlot:slot];" not in apply_body, (
        "applyStatus:toSlot: must not unconditionally assign b.changeBtn.menu"
    )

    # Regression 10: APFS BFU readability (PROTECTION_CLASS_D) and MEP slot isolation.
    assert "SA_SetProtectionClassD(" in wip_body and "F_SETPROTECTIONCLASS" in eng, (
        "SA_WriteInPlace must set APFS PROTECTION_CLASS_D (4) for BFU CommCenter readability"
    )
    m_slot_obj = re.search(
        r"-\s*\(CTCarrier \*\)\s*carrierObjectForSlot:[^\n;]*\{\n(.*?)^\}", eng, re.S | re.M
    )
    assert m_slot_obj and "usesSlotSuffixKeys" in m_slot_obj.group(1), (
        "carrierObjectForSlot: must guard usesSlotSuffixKeys to prevent MEP single-channel slot cloning"
    )
    assert "activeOverlayMCCMNCForSlot:" in eng and "carrierTypeFromBundleTarget:" in eng, (
        "MEP carrier detection must check active Overlay MCCMNC and BundleLinks targets"
    )

    all_m_src = {}
    builtin_sels = {"compare:", "doubleValue", "boolValue", "unsignedIntValue", "lowercaseString", "length"}
    total_sels = 0
    for fn in sorted(os.listdir(CBN_DIR)):
        if not fn.endswith(".m"):
            continue
        with open(os.path.join(CBN_DIR, fn), "r", encoding="utf-8") as fp:
            src_m = fp.read()
        all_m_src[fn] = src_m
        assert "ws->" not in src_m, f"Unsafe weak-self ivar dereference (ws->) found in {fn}"
        assert "__attribute__((cleanup(" not in src_m, (
            f"Use @try/@finally instead of __attribute__((cleanup(...))) for lock safety in {fn}"
        )
        assert not re.search(r"@available\b|__builtin_available\b", src_m), (
            f"Avoid @available/__builtin_available in {fn} (requires libclang_rt.ios.a under Linux clang-17)"
        )

        # Static C function declaration-before-use check (matches clang-17 strict C99/C11)
        clean_m = strip_comments_and_strings(src_m)
        clean_lines = clean_m.splitlines()
        decl_line = {}
        pat_cfunc = re.compile(r"^static\s+[A-Za-z_][A-Za-z0-9_\s\*]*?\b([A-Za-z_][A-Za-z0-9_]*)\s*\([^;]*\)\s*([;{])")
        for idx, line in enumerate(clean_lines, 1):
            m = pat_cfunc.match(line)
            if m:
                name = m.group(1)
                if name not in decl_line:
                    decl_line[name] = idx
        for name, first_decl in decl_line.items():
            call_pat = re.compile(rf"\b{re.escape(name)}\s*\(")
            for idx, line in enumerate(clean_lines, 1):
                if idx >= first_decl:
                    break
                assert not call_pat.search(line), (
                    f"{fn}:{idx}: static C function {name}() called before declaration on line {first_decl}"
                )

        # Full multi-part @selector(...) verification
        defined_sels = set()
        raw_lines = src_m.splitlines()
        i = 0
        while i < len(raw_lines):
            if re.match(r"^[-+]\s*\(", raw_lines[i]):
                sig = raw_lines[i]
                while "{" not in sig and ";" not in sig and i + 1 < len(raw_lines):
                    i += 1
                    sig += " " + raw_lines[i].strip()
                sig_head = sig.split("{")[0].split(";")[0].strip()
                ms = re.match(r"^[-+]\s*\([^)]+\)\s*(.*)", sig_head)
                if ms:
                    rest = ms.group(1).strip()
                    if ":" in rest:
                        parts = re.findall(r"([A-Za-z_][A-Za-z0-9_]*)\s*:", rest)
                        sel_full = "".join(p + ":" for p in parts)
                    else:
                        m2 = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)", rest)
                        sel_full = m2.group(1) if m2 else ""
                    if sel_full:
                        defined_sels.add(sel_full)
            i += 1

        sels_m = sorted(set(re.findall(r"@selector\(([A-Za-z_][A-Za-z0-9_:]*)\)", src_m)))
        for sel in sels_m:
            if sel in builtin_sels:
                continue
            assert sel in defined_sels, f"{fn} missing full selector impl: {sel}"
        total_sels += len(sels_m)

    assert not re.search(r"\*errOut\s*=\s*SA_MakeError\(", eng), (
        "Type mismatch: *errOut (NSString **) must not be assigned NSError * from SA_MakeError()"
    )

    consts = dict(re.findall(r'static NSString \* const (k\w+SHA)\s*=\s*@"([0-9a-f]{64})";', eng))
    asset_pairs = re.findall(r'@"src":\s*@"([^"]+)"[^}]*@"sha":\s*(?:@"([0-9a-f]{64})"|(k\w+SHA))', eng)
    assert len(asset_pairs) >= 20, f"Unexpectedly few SHA-pinned assets: {len(asset_pairs)}"
    for fn, hexsha, kname in asset_pairs:
        want = hexsha or consts[kname]
        with open(os.path.join(RES_DIR, fn), "rb") as fp:
            got = hashlib.sha256(fp.read()).hexdigest()
        assert got == want, f"SHA-256 mismatch for {fn}: got={got} want={want}"

    print(
        f"[OK] ObjC checks passed (delimiters, .h/.m parity, static C order, {total_sels} full selectors, "
        f"{len(asset_pairs)} SHA-256 pinned assets, zero ws->, zero @available)"
    )


def check_images_and_versions() -> None:
    for fn in ("donate_qr.jpg", "donate_wechat.jpg"):
        with open(os.path.join(RES_DIR, fn), "rb") as fp:
            assert fp.read(3) == b"\xff\xd8\xff", f"{fn} is not a valid JPEG"

    for fn, exp_w, exp_h in (("AppIcon60x60@2x.png", 120, 120), ("AppIcon60x60@3x.png", 180, 180)):
        with open(os.path.join(RES_DIR, fn), "rb") as fp:
            hdr = fp.read(29)
        assert hdr[:8] == b"\x89PNG\r\n\x1a\n" and hdr[12:16] == b"IHDR", f"{fn} is not a valid PNG"
        w, h, bit_depth, color_type = struct.unpack(">IIBB", hdr[16:26])
        assert (w, h) == (exp_w, exp_h), f"{fn}: size={w}x{h}, expected {exp_w}x{exp_h}"
        assert color_type == 2 and bit_depth == 8, f"{fn}: expected 8-bit RGB (no alpha), got depth={bit_depth} type={color_type}"

    with open(os.path.join(CBN_DIR, "Info.plist"), "rb") as fp:
        info = plistlib.load(fp)
    assert info.get("CFBundleLocalizations") == ["zh_CN"], "Info.plist missing CFBundleLocalizations=['zh_CN']"
    icon_files = ((info.get("CFBundleIcons") or {}).get("CFBundlePrimaryIcon") or {}).get("CFBundleIconFiles")
    assert icon_files == ["AppIcon60x60"], f"Info.plist CFBundleIconFiles mismatch: {icon_files}"
    ver = str(info["CFBundleShortVersionString"])
    bld = str(info["CFBundleVersion"])

    with open(os.path.join(REPO_ROOT, "build_standalone.sh"), "r", encoding="utf-8") as fp:
        bsh = fp.read()
    assert f'd["CFBundleShortVersionString"] = "{ver}"' in bsh, "build_standalone.sh version mismatch"
    assert f'd["CFBundleVersion"] = "{bld}"' in bsh, "build_standalone.sh build mismatch"
    assert f'pl["CFBundleShortVersionString"] == "{ver}"' in bsh, "build_standalone.sh assert version mismatch"
    assert f'pl["CFBundleVersion"] == "{bld}"' in bsh, "build_standalone.sh assert build mismatch"

    with open(os.path.join(REPO_ROOT, "scripts", "build_ipa_linux.sh"), "r", encoding="utf-8") as fp:
        lsh = fp.read()
    assert '"donate_wechat.jpg"' in lsh and '"donate_qr.jpg"' in lsh, "build_ipa_linux.sh missing QR checks"
    assert f'"CFBundleShortVersionString", "{ver}"' in lsh, "build_ipa_linux.sh fallback version mismatch"

    print(f"[OK] QR images valid & versions aligned: v{ver} (build {bld})")


def check_no_secrets() -> None:
    bad_ext = (".pem", ".p12", ".key", ".mobileprovision")
    bad_hits = []
    for root, dirs, files in os.walk(REPO_ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "build", ".build", "out")]
        if "_CodeSignature" in dirs:
            bad_hits.append(os.path.join(root, "_CodeSignature"))
        for fn in files:
            if fn.endswith(bad_ext) or fn.endswith("_signed.ipa"):
                bad_hits.append(os.path.join(root, fn))
    assert not bad_hits, f"Forbidden signing artifacts in repo: {bad_hits}"
    print("[OK] Zero signing secrets or signed IPAs in workspace")


def check_lf_line_endings() -> None:
    bad = []
    for root, dirs, files in os.walk(REPO_ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "build", ".build", "out")]
        for fn in files:
            if fn.endswith((".sh", ".yml", ".yaml")):
                p = os.path.join(root, fn)
                with open(p, "rb") as fp:
                    if b"\r\n" in fp.read():
                        bad.append(os.path.relpath(p, REPO_ROOT))
    assert not bad, f"CRLF line endings found in shell/YAML files: {bad}"
    print("[OK] LF line endings verified for all .sh/.yml/.yaml files")


def check_config_normalizer() -> None:
    script = os.path.join(REPO_ROOT, "scripts", "normalize_carrier_configs.py")
    assert os.path.isfile(script), "scripts/normalize_carrier_configs.py missing"
    sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))
    try:
        import normalize_carrier_configs as norm
    finally:
        sys.path.pop(0)
    for ct in norm.CARRIERS:
        clean, base = norm.build_carrier(ct)
        for fn, want in ((f"{ct}_official_742_clean.plist", clean), (f"{ct}_official_base.plist", base)):
            with open(os.path.join(RES_DIR, fn), "rb") as fp:
                got = plistlib.load(fp)
            assert got == want, f"{fn}: drifted from official carrier.plist + overrides merge; run scripts/normalize_carrier_configs.py"
    print("[OK] Carrier overlay resources match official carrier.plist + overrides merge")


def main() -> int:
    check_plists()
    check_carrier_invariants()
    check_config_normalizer()
    check_objc_and_sha_pins()
    check_images_and_versions()
    check_lf_line_endings()
    check_no_secrets()
    print("[PASS] All repository checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
