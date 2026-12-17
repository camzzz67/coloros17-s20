#!/usr/bin/env python3
"""Read-only ColorOS 17 v2 boot-log triage (stdlib only).
Usage: python3 tools/device/triage-boot.py <folder> [--json]
See docs/BOOT-LOG-KIT.md. TWRP getprop/dmesg/logcat are context only;
pstore/* and last_kmsg* are the failed-boot evidence.
"""
import argparse
import gzip
import json
import re
import sys
import zlib
from pathlib import Path

KEY_PROPS = [
    "vendor.tzdaemon", "vendor.tzts_daemon", "vendor.TEEGRIS.loaded",
    "init.svc.tz_service", "init.svc.tzts_service", "init.svc.tz_msg_recv",
    "init.svc.vendor.keymaster-4-0", "init.svc.vendor.keymaster-4-0_strongbox",
    "init.svc.keystore2", "keystore.module_hash.sent", "bpf.progs_loaded",
    "sys.boot_completed", "init.svc.zygote", "init.svc.surfaceflinger",
    "ro.crypto.state",
]

CAUSES = [
    ("netbpfload_compat", "BPF loader compatibility / bpf.progs_loaded (netbpfload)"),
    ("teegris_wait_for_prop", "TEEGRIS wait_for_prop without timeout (vendor.tzdaemon / vendor.tzts_daemon)"),
    ("keymaster_keystore_teegris", "Keymaster 4.0 / keystore2 / TEEGRIS failure"),
    ("fbe_data_crypto", "Data encryption / FBE or /data mount failure (ro.crypto.state)"),
    ("selinux_avc", "Blocking SELinux AVC denial(s)"),
    ("vintf_compat", "VINTF compatibility failure (sepolicy / VNDK version)"),
    ("super_mount", "super / logical partition mount failure"),
    ("zygote_framework", "Zygote / SystemServer / framework failure"),
    ("no_usable_log", "No usable log captured"),
]

ACTIONS = {
    "netbpfload_compat":
        "Capture pstore/logcat and check whether bpfloader exits 38/6 or stays on "
        "wait_for_prop bpf.progs_loaded=1. If NetBpfLoad requires kernel >=5.4/5.10 or the "
        "BPF verifier/BTF/libbpf fails on 4.19, the v2 wrapper did not hold; no v3 without "
        "a measured log; do not change images.",
    "teegris_wait_for_prop":
        "The TEEGRIS wait_for_prop has no timeout: read tzdaemon/tzts_daemon, TEEGRIS, "
        "ACSD_DRV, /dev/tzdev and AVC lines in pstore/logcat. Do not fake Ready: "
        "Keymaster/StrongBox/keystore2 and keystore.module_hash.sent still block. Capture "
        "full logs before any change.",
    "keymaster_keystore_teegris":
        "Keymaster/keystore2/TEEGRIS failure: inspect tzdaemon, tzts_daemon, KEYMST, "
        "No TEE KeyMint implementation found, keystore.module_hash.sent and init_user0. "
        "Keymaster 4.0 compat needs a live TEE session and keystore2 is critical "
        "(window=0). No safe bypass; capture full pstore/logcat and report.",
    "fbe_data_crypto":
        "Check /data and /metadata mounts, ro.crypto.state, init_user0, vold/fscrypt and "
        "Keymaster/keystore2 logs. If Keymaster/TEE fails, FBE/init_user0 follows. Format "
        "Data in TWRP erases /data and needs a charger; do not change images before reading logs.",
    "selinux_avc":
        "Extract the exact avc: denied lines (scontext/tcontext/tclass). Blocking denials "
        "on property set, keystore2/keymaster/TEEGRIS, vold, zygote/system_server or /data "
        "must be fixed in policy/vendor; do not set permissive for normal tests; report lines "
        "before changes.",
    "vintf_compat":
        "v1/v2 do not apply hw/vintf/fix-vintf-check.sh: sepolicy 30.0 / vendor-ndk 30 VINTF "
        "messages are known and cosmetic (non-blocking dialog) in v2. If boot stops here "
        "with no other cause, capture the full log and apply fix-vintf-check.sh only in a "
        "later build; do not change the current zip.",
    "super_mount":
        "Check super/libLP metadata, dm-linear mapping and first-stage mounts (/system, "
        "/vendor, /product, /system_ext, /odm, /my_*) plus recovery.log readback. If "
        "flash/readback mismatch, verify zip SHA-256 and reinstall v2 only after logs; do "
        "not change images.",
    "zygote_framework":
        "Read the first FATAL EXCEPTION / linker error and zygote/system_server/SurfaceFlinger "
        "crash in logcat; missing ColorOS 17 AIDL HALs, VNDK/linker or keystore2 can crash the "
        "framework. Capture full logcat and tombstones; do not change images before the first "
        "fatal block.",
    "no_usable_log":
        "No usable failed-boot log captured. Capture /sys/fs/pstore first (before any "
        "reboot), /proc/last_kmsg, /tmp/recovery.log, and (if adb is up in Android) dmesg + "
        "logcat -b all -d + getprop. TWRP dmesg/getprop/logcat are context only. Do not "
        "change images or reflash without logs.",
}

ERR = re.compile(r"(?i)(error|fail|fatal|denied|crash|died|exited|timeout|timed out|unable|could not|abort|not found|refused|can't|cannot|not permitted|invalid argument|no such|not supported|not ready|stopped|blocking|terminat)")
AVC_RE = re.compile(r"\bavc:\s+denied\b")

BPF_STRONG = re.compile(
    r"(?i)(Android\s+2[0-9]Q[0-9]\s+requires\s+kernel"
    r"|CRITICAL FAILURE LOADING BPF PROGRAMS"
    r"|reboot_on_failure\s+reboot,.*bpfloader"
    r"|Service '?(bpfloader|netbpfload_compat)'?\s+exited with status"
    r"|NetBpfLoad[^\n]*(requires kernel|CRITICAL|Unsupported kernel|DO NOT EXPECT|fail|error)"
    r"|start_waiting_for_property\(\"?bpf\.progs_loaded|wait_for_prop\s+bpf\.progs_loaded"
    r"|(BPF_PROG_LOAD|BPF_BTF_LOAD|libbpf)[^\n]*(fail|error|denied|invalid|unsupported|not permitted)"
    r"|(fail|error|cannot|unable)[^\n]*(BPF_PROG_LOAD|BPF_BTF_LOAD|libbpf))"
)
BPF_WEAK = re.compile(
    r"(?i)(?=.*(netbpfload|NetBpfLoad|bpfloader|bpf\.progs_loaded|BPF_PROG_LOAD|BPF_BTF_LOAD|libbpf|BTF|verifier))"
    r"(?=.*(wait|hang|stuck|timeout|fail|error|reject|denied|missing|unsupported|not permitted|not ready|0\b))"
)

TEEGRIS_WAIT_STRONG = re.compile(
    r"(?i)((start_waiting_for_property|wait_for_prop)\b[^\n]*(vendor\.tzdaemon|vendor\.tzts_daemon)"
    r"|Waiting for property ['\"]?(vendor\.tzdaemon|vendor\.tzts_daemon)"
    r"|(vendor\.tzdaemon|vendor\.tzts_daemon)[^\n]*\b(waiting|wait_for_prop|start_waiting_for_property|not ready|never set|blocking|stuck)\b)"
)
TEEGRIS_WAIT_WEAK = re.compile(
    r"(?i)(vendor\.tzdaemon|vendor\.tzts_daemon)[^\n]*\b(wait|waiting|hang|stuck|block|blocked|not set|empty|timeout|never)\b"
    r"|\b(wait|waiting|hang|stuck|block|blocked|empty|timeout)\b[^\n]*(vendor\.tzdaemon|vendor\.tzts_daemon)"
)

KEYMASTER_STRONG = re.compile(
    r"(?i)(No TEE KeyMint implementation found"
    r"|Terminating due to failure to set keystore\.module_hash\.sent"
    r"|keystore\.module_hash\.sent[^\n]*(fail|error|not set|blocking|wait|timeout|false)"
    r"|(failed|error|unable|timeout)[^\n]*keystore\.module_hash\.sent"
    r"|(keystore2|keymaster[^ ]*|keymint[^ ]*|strongbox)[^\n]*(died|exited|crash|terminat|fatal|blocking|unable to|failed to start|cannot start|not found)"
    r"|(died|exited|crash|terminat|fatal)[^\n]*(keystore2|keymaster|keymint|strongbox)"
    r"|Service '?(vendor\.)?(android\.hardware\.keymaster|keymaster|keystore2)[^']*'?\s+exited"
    r"|libkeymaster_helper[^\n]*(fail|error|cannot|unable|timeout|block)"
    r"|nwd_tz_open[^\n]*(fail|error|cannot|unable|timeout)"
    r"|TEEC_OpenSession[^\n]*(fail|error)"
    r"|InitializeContext( ACSD_DRV)? failed"
    r"|Failed to open libteecl"
    r"|(tzdaemon|tzts_daemon|TEEGRIS|ACSD_DRV|TEECS_GetSessionId|/dev/tzdev|TZDEV)[^\n]*(fail|error|cannot|unable|timeout|not ready|no such|refused))"
)
KEYMASTER_WEAK = re.compile(
    r"(?i)(?=.*(keystore2|keymaster|keymint|StrongBox|TEEGRIS|tzdaemon|tzts_daemon|ACSD_DRV|KEYMST|libkeymaster_helper|nwd_tz_open|TEEC_OpenSession|libteecl|/dev/tzdev))"
    r"(?=.*(error|fail|fatal|denied|crash|died|exited|timeout|unable|could not|abort|not found|refused|can't|cannot|not permitted|not ready|stopped|blocking|terminat|false))"
)

FBE_STRONG = re.compile(
    r"(?i)((failed to mount|could not mount|unable to mount|failed to encrypt|failed to decrypt|mount failed)[^\n]*(/data|/metadata|userdata)"
    r"|(/data|/metadata|userdata)[^\n]*(failed to mount|could not mount|mount fail|failed to decrypt|decrypt fail)"
    r"|(failed to decrypt|decrypt[^\n]*fail|FBE[^\n]*(fail|error)|fileencryption[^\n]*(fail|error)|metadata_encryption[^\n]*(fail|error)|fscrypt[^\n]*(fail|error))"
    r"|init_user0[^\n]*(fail|error|timeout|unable)"
    r"|(fail|error|timeout|unable)[^\n]*init_user0"
    r"|vold[^\n]*(fail|error|unable|could not|timeout)[^\n]*(data|crypt|key|mount)"
    r"|(fail|error|unable|could not)[^\n]*vold[^\n]*(data|crypt|key|mount))"
)
FBE_WEAK = re.compile(
    r"(?i)(?=.*(/data|/metadata|userdata|fscrypt|FBE|fileencryption|metadata_encryption|ro\.crypto\.state))"
    r"(?=.*(error|fail|fatal|timeout|unable|could not|not found|denied|invalid|corrupt))"
)

POLICY_RE = re.compile(
    r"(?i)(Unable to open SELinux policy|Failed to load SELinux policy"
    r"|SELinux[^\n]*(failed|error)|could not load[^\n]*policy|policy[^\n]*load failed"
    r"|sepolicy[^\n]*(failed|error)|secilc[^\n]*(failed|error|refused|invalid))"
)
BLOCKING_AVC_RE = re.compile(
    r"(?i)(vendor_init|keystore2?|keymaster|keymint|tzdaemon|tztsd|tzts_daemon|teegris"
    r"|vold|zygote|system_server|surfaceflinger|\binit\b|secilc|selinux|property|_prop\b"
    r"|/data\b|/metadata\b|block_device|super\b|apex|binder|hal_[a-z0-9_]+)"
)

VINTF_RE = re.compile(
    r"(?i)(Vendor interface is incompatible|verifyBuildAtBoot|VintfObject"
    r"|VINTF[^\n]*(fail|error|incompatible)|checkCompatibility[^\n]*(fail|error)"
    r"|checkvintf[^\n]*(fail|error)|Sepolicy version[^\n]*(doesn't|does not)\s+satis"
    r"|Vndk version[^\n]*is not supported|compatibility matrix[^\n]*(fail|error|incompatible)"
    r"|framework compatibility matrix[^\n]*(fail|error)|unmatched[^\n]*HAL|HAL[^\n]*unmatched"
    r"|vendor-ndk[^\n]*(not supported|unsupported)|system-sdk[^\n]*(not supported|unsupported))"
)

SUPER_STRONG = re.compile(
    r"(?i)(Could not read logical partition metadata|Could not locate logical partition tables"
    r"|Could not create logical partition|Could not map partition"
    r"|device '[^']+' not found after polling timeout|Failed to mount required partitions early"
    r"|Unable to move mount at"
    r"|(Failed to mount|Could not mount|failed to mount)[^\n]*(?<![A-Za-z0-9_])/(system|system_ext|product|vendor|odm|my_[a-z_]+)\b"
    r"|(?<![A-Za-z0-9_])/(system|system_ext|product|vendor|odm|my_[a-z_]+)[^\n]*(mount[^\n]*fail|fail[^\n]*mount|No such file)"
    r"|liblp[^\n]*(fail|error|invalid|corrupt)|lp_metadata[^\n]*(fail|error|invalid|corrupt)"
    r"|super[^\n]*(partition|metadata)[^\n]*(fail|error|not found|missing|invalid))"
)
SUPER_WEAK = re.compile(
    r"(?i)((super|logical partition|liblp|dm-linear|first_stage_mount|system_ext|/system\b|/product\b|/odm\b|my_[a-z_]+)[^\n]*(fail|error|invalid|corrupt|not found|missing|unable|could not|timeout)"
    r"|(fail|error|invalid|corrupt|not found|missing|unable|could not|timeout)[^\n]*(super|logical partition|liblp|dm-linear|first_stage_mount|system_ext|/system\b|/product\b|/odm\b|my_[a-z_]+))"
)
INSTALL_ERR_RE = re.compile(
    r"(?i)(readback[^\n]*(mismatch|differ|fail|error)|(mismatch|differ)[^\n]*(sha|readback|digest|hash)"
    r"|\bREFUSED\b|check-super[^\n]*(fail|error|refused)"
    r"|super[^\n]*(write|flash|readback)[^\n]*(fail|error)"
    r"|ERROR:[^\n]*(super|readback|logical partition|install))"
)
MOUNT_ANY_RE = re.compile(
    r"__mount\([^)]*target=(/(?:system|system_ext|product|vendor|odm|my_[a-z_]+|data|metadata|userdata))[^)]*\)=(-?\d+)"
)

ZYGOTE_STRONG = re.compile(
    r"(?i)((Service '?(zygote|zygote_secondary|zygote64|system_server|surfaceflinger)[^']*'?|zygote64?|system_server|surfaceflinger)[^\n]*(exited|died|crash|crashing|failed to start|can't start|cannot start|restarting|timeout)"
    r"|(exited|died|crash|crashing|failed to start|can't start|cannot start)[^\n]*(zygote|system_server|surfaceflinger)"
    r"|FATAL EXCEPTION IN SYSTEM PROCESS|Fatal signal [0-9]+ \((SIGSEGV|SIGABRT|SIGILL|SIGFPE)\)"
    r"|dlopen failed: cannot locate symbol|cannot locate symbol[^\n]*referenced by"
    r"|AndroidRuntime: FATAL EXCEPTION|E AndroidRuntime: Process: )"
)
ZYGOTE_WEAK = re.compile(
    r"(?i)(?=.*(zygote|system_server|surfaceflinger|AndroidRuntime|bootanim))"
    r"(?=.*(error|fail|fatal|crash|died|exited|timeout|unable|cannot))"
)

OOPS_RE = re.compile(
    r"(?i)(Kernel panic|Attempted to kill init|Oops\s*:|Internal error:\s*Oops"
    r"|Unable to handle kernel|BUG: unable to handle|watchdog[^\n]*(bite|timeout|reset)"
    r"|soft lockup|hard lockup)"
)

def read_text(p):
    try:
        d = p.read_bytes()
    except OSError:
        return None
    n = p.name.lower()
    try:
        if n.endswith(".enc.z"):
            d = zlib.decompressobj(-15).decompress(d)
        elif n.endswith(".gz"):
            d = gzip.decompress(d)
    except Exception:
        pass
    return d.decode("utf-8", "replace")


def classify(rel):
    low, n = rel.lower(), Path(rel.lower()).name
    if n.endswith(".absent"):
        return "absent"
    if n == "empty.txt":
        return "marker"
    if n == "pstore-list.txt":
        return "context"
    parts = low.split("/")
    if "pstore" in parts or n.startswith("last_kmsg"):
        return "boot"
    if n.startswith("twrp-dmesg"):
        return "context"
    if n.startswith("dmesg"):
        return "dmesg"
    if n.startswith("logcat"):
        return "logcat"
    if n in ("props-key.txt", "getprop.txt", "props.txt") or n.startswith("props-") or n.startswith("getprop"):
        return "props"
    if n.startswith("netd_shared_mainline_done"):
        return "mainline"
    if n == "recovery.log" or ("recovery" in n and n.endswith(".log")):
        return "recovery"
    return "context"


def triage(root):
    raw = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        kind = classify(rel)
        t = "" if kind == "absent" else (read_text(p) or "")
        raw.append((rel, kind, t))

    props = {}
    props_files = []
    for rel, kind, t in raw:
        if kind != "props":
            continue
        props_files.append(rel)
        for line in t.splitlines():
            s = line.strip()
            m = re.match(r"^\[([^\]]+)\]:\s*\[(.*)\]$", s) or re.match(r"^([A-Za-z0-9_.-]+)\s*=\s*(.*)$", s)
            if m:
                k, v = m.group(1).strip(), m.group(2).strip()
                if v or k not in props:
                    props[k] = v
    props_captured = bool(props_files)
    ctx_rec = props_captured and (
        props.get("ro.twrp.boot") == "1"
        or props.get("ro.boot.mode", "").lower() == "recovery"
        or "twrp" in props.get("ro.build.fingerprint", "").lower()
        or "ro.twrp.version" in props
    )
    if ctx_rec:
        ctx = "recovery/TWRP (getprop, dmesg and logcat describe TWRP, not the failed ColorOS boot)"
        props_source = "recovery/TWRP"
    elif props_captured:
        ctx = "Android userspace capture"
        props_source = "Android userspace"
    else:
        ctx = "unknown (no property snapshot; pstore/last_kmsg only)"
        props_source = "not captured"
    prop_reliable = props_captured and not ctx_rec

    cats = {k: [] for k in ("boot", "logcat", "props", "mainline", "recovery", "context", "absent", "marker")}
    for rel, kind, t in raw:
        if kind in ("absent", "marker"):
            cats[kind].append((rel, t))
            continue
        if kind == "dmesg":
            kind = "context" if ctx_rec else "boot"
        elif kind == "logcat":
            kind = "context" if ctx_rec else "logcat"
        cats[kind].append((rel, t))

    boot_lines = [(r, l.strip()) for r, t in cats["boot"] for l in t.splitlines() if l.strip()]
    log_lines = [(r, l.strip()) for r, t in cats["logcat"] for l in t.splitlines() if l.strip()]
    user_lines = boot_lines + log_lines
    rec_lines = [(r, l.strip()) for r, t in cats["recovery"] for l in t.splitlines() if l.strip()]

    md_present, md_content = None, ""
    for rel, t in cats["mainline"]:
        md_present = True
        s = t.strip()
        if "not present" in s.lower():
            md_present = False
            continue
        if "== content" in t:
            md_content = t.split("== content", 1)[1].strip()
        else:
            md_content = s
        if "exists but not readable" in s.lower():
            md_content = ""
    for rel, _ in cats["absent"]:
        if "netd_shared_mainline_done" in rel.lower():
            md_present = False
            md_content = ""

    prop_values = {k: (props.get(k) if props_captured else None) for k in KEY_PROPS}
    score = {slug: 0 for slug, _ in CAUSES}
    ev = {slug: [] for slug, _ in CAUSES}

    def add(slug, w, txt=None):
        if w > 0:
            score[slug] += w
        if txt and txt not in ev[slug]:
            ev[slug].append(txt)

    def match_lines(lines, strong_re, weak_re=None, skip_re=None):
        strong, weak = [], []
        for r, l in lines:
            if AVC_RE.search(l):
                continue
            if skip_re and skip_re.search(l):
                continue
            v = f"{r}: {l}"
            if strong_re and strong_re.search(l):
                if v not in strong:
                    strong.append(v)
            elif weak_re and weak_re.search(l):
                if v not in weak:
                    weak.append(v)
        return strong, weak

    def apply_lines(slug, strong, weak, strong_first=8, strong_extra=2, weak_first=3, weak_extra=1):
        for i, v in enumerate(strong[:5]):
            add(slug, strong_first if i == 0 else strong_extra, v)
        for i, v in enumerate(weak[:3]):
            add(slug, weak_first if i == 0 else weak_extra, v)

    part_mounts = {}
    failed_mount_super, failed_mount_data = [], []
    for r, l in user_lines:
        m = MOUNT_ANY_RE.search(l)
        if not m:
            continue
        part, rc = m.group(1).rstrip("/"), int(m.group(2))
        part_mounts[part] = "mounted" if rc == 0 else "failed"
        if rc != 0:
            v = f"{r}: {l}"
            if part in ("/data", "/metadata", "/userdata"):
                failed_mount_data.append(v)
            else:
                failed_mount_super.append(v)

    # 1. netbpfload_compat / bpf.progs_loaded
    s, w = match_lines(user_lines, BPF_STRONG, BPF_WEAK)
    apply_lines("netbpfload_compat", s, w)
    if prop_reliable:
        bv = props.get("bpf.progs_loaded")
        if bv is not None and bv != "1":
            add("netbpfload_compat", 3, f"props: bpf.progs_loaded=[{bv}] (not 1)")
            if md_present is False:
                add("netbpfload_compat", 1, "mainline_done: not present on phone")

    # 2. TEEGRIS wait_for_prop without timeout
    s, w = match_lines(user_lines, TEEGRIS_WAIT_STRONG, TEEGRIS_WAIT_WEAK)
    apply_lines("teegris_wait_for_prop", s, w)
    if prop_reliable:
        for key in ("vendor.tzdaemon", "vendor.tzts_daemon"):
            val = props.get(key)
            if val is not None and val != "Ready":
                add("teegris_wait_for_prop", 3, f"props: {key}=[{val}] (not Ready)")
        for key in ("init.svc.tz_service", "init.svc.tzts_service"):
            val = props.get(key)
            if val is not None and val != "running":
                add("teegris_wait_for_prop", 2, f"props: {key}=[{val}] (not running)")

    # 3. Keymaster / keystore2 / TEEGRIS
    s, w = match_lines(user_lines, KEYMASTER_STRONG, KEYMASTER_WEAK, skip_re=VINTF_RE)
    apply_lines("keymaster_keystore_teegris", s, w)
    if prop_reliable:
        val = props.get("init.svc.keystore2")
        if val is not None and val != "running":
            add("keymaster_keystore_teegris", 2, f"props: init.svc.keystore2=[{val}] (not running)")
        val = props.get("keystore.module_hash.sent")
        if val is not None and val not in ("true", "1"):
            add("keymaster_keystore_teegris", 1, f"props: keystore.module_hash.sent=[{val}] (not true)")
        val = props.get("init.svc.vendor.keymaster-4-0")
        if val is not None and val != "running":
            add("keymaster_keystore_teegris", 1, f"props: init.svc.vendor.keymaster-4-0=[{val}] (not running)")
        val = props.get("init.svc.vendor.keymaster-4-0_strongbox")
        if val is not None and val != "running":
            add("keymaster_keystore_teegris", 1, f"props: init.svc.vendor.keymaster-4-0_strongbox=[{val}] (not running)")

    # 4. Data encryption / FBE / ro.crypto.state
    s, w = match_lines(user_lines, FBE_STRONG, FBE_WEAK, skip_re=VINTF_RE)
    for v in failed_mount_data:
        if v not in s:
            s.append(v)
    apply_lines("fbe_data_crypto", s, w)
    if prop_reliable:
        cs = props.get("ro.crypto.state")
        if cs is not None:
            if score["fbe_data_crypto"] > 0:
                add("fbe_data_crypto", 2, f"props: ro.crypto.state=[{cs}] with /data or crypto errors")
            elif cs.lower() not in ("", "unencrypted"):
                add("fbe_data_crypto", 1, f"props: ro.crypto.state=[{cs}]")

    # 5. SELinux AVC (blocking vs non-blocking)
    policy_lines, _ = match_lines(user_lines, POLICY_RE, None)
    for i, v in enumerate(policy_lines[:5]):
        add("selinux_avc", 9 if i == 0 else 2, v)
    blocking_avcs, nonblocking_avcs = [], []
    for r, l in user_lines:
        if not AVC_RE.search(l):
            continue
        v = f"{r}: {l}"
        if BLOCKING_AVC_RE.search(l):
            if v not in blocking_avcs:
                blocking_avcs.append(v)
        elif v not in nonblocking_avcs:
            nonblocking_avcs.append(v)
    for i, v in enumerate(blocking_avcs[:4]):
        add("selinux_avc", 7 if i == 0 else 1, v)
    for i, v in enumerate(nonblocking_avcs[:3]):
        add("selinux_avc", 1 if i == 0 else 0, v)

    # 6. VINTF sepolicy/VNDK version (known cosmetic in v2 unless isolated)
    vintf_lines, _ = match_lines(user_lines, VINTF_RE, None)
    if vintf_lines:
        add("vintf_compat", 4, vintf_lines[0])
        if len(vintf_lines) >= 2:
            add("vintf_compat", 1, vintf_lines[1])
        for v in vintf_lines[2:6]:
            add("vintf_compat", 0, v)

    # 7. super / logical partitions / installer readback
    s, w = match_lines(user_lines, SUPER_STRONG, SUPER_WEAK, skip_re=VINTF_RE)
    for v in failed_mount_super:
        if v not in s:
            s.insert(0, v)
    apply_lines("super_mount", s, w)
    ierr = []
    for r, l in rec_lines:
        if INSTALL_ERR_RE.search(l):
            v = f"{r}: {l}"
            if v not in ierr:
                ierr.append(v)
    for i, v in enumerate(ierr[:4]):
        add("super_mount", 4 if i == 0 else 1, v)

    # 8. Zygote / SystemServer / framework
    s, w = match_lines(user_lines, ZYGOTE_STRONG, ZYGOTE_WEAK, skip_re=VINTF_RE)
    apply_lines("zygote_framework", s, w)
    if prop_reliable:
        val = props.get("init.svc.zygote")
        if val is not None and val != "running":
            add("zygote_framework", 2, f"props: init.svc.zygote=[{val}] (not running)")
        val = props.get("init.svc.surfaceflinger")
        if val is not None and val != "running":
            add("zygote_framework", 1, f"props: init.svc.surfaceflinger=[{val}] (not running)")

    oops = []
    for r, l in user_lines:
        if OOPS_RE.search(l):
            v = f"{r}: {l}"
            if v not in oops:
                oops.append(v)

    evidence = {
        "pstore_boot_logs": [r for r, _ in cats["boot"] if "pstore" in r.lower().split("/")],
        "last_kmsg": any("last_kmsg" in r.lower() for r, _ in cats["boot"]),
        "dmesg_boot_logs": [r for r, _ in cats["boot"] if r.lower().split("/")[-1].startswith("dmesg")],
        "logcat": [r for r, _ in cats["logcat"]],
        "context_only_files": [r for r, _ in cats["context"]],
        "recovery_log": [r for r, _ in cats["recovery"]],
        "props_captured": props_captured,
        "props_source": props_source,
        "props_context_only": ctx_rec,
        "props_files": props_files,
        "mainline_done_file": [r for r, _ in cats["mainline"]],
        "pstore_empty_marker": any("pstore/empty.txt" in r.lower() for r, _ in cats["marker"]),
        "absent_files": [r for r, _ in cats["absent"]],
        "boot_lines_count": len(boot_lines),
        "logcat_lines_count": len(log_lines),
    }
    facts = {
        "capture_context": ctx,
        "evidence": evidence,
        "props": prop_values,
        "bpf_progs_loaded": prop_values["bpf.progs_loaded"],
        "ro_crypto_state": prop_values["ro.crypto.state"],
        "sys_boot_completed": prop_values["sys.boot_completed"],
        "mainline_done": {"present": md_present, "content": md_content[:200] if md_content else None},
        "partition_mounts": part_mounts,
        "avc_lines": blocking_avcs + [v for v in nonblocking_avcs if v not in blocking_avcs],
        "avc_blocking_count": len(blocking_avcs),
        "avc_nonblocking_count": len(nonblocking_avcs),
        "policy_lines": policy_lines,
        "netbpfload_lines": ev["netbpfload_compat"],
        "teegris_wait_lines": ev["teegris_wait_for_prop"],
        "keymaster_keystore_lines": ev["keymaster_keystore_teegris"],
        "fbe_lines": ev["fbe_data_crypto"],
        "vintf_lines": ev["vintf_compat"],
        "mount_lines": ev["super_mount"],
        "zygote_framework_lines": ev["zygote_framework"],
        "oops_panic_lines": oops,
        "installer_errors": ierr,
    }

    order = {slug: i for i, (slug, _) in enumerate(CAUSES)}
    titles = dict(CAUSES)
    matches = []
    for slug, title in CAUSES:
        if slug == "no_usable_log":
            continue
        if score[slug] <= 0 and not ev[slug]:
            continue
        cert = "high" if score[slug] >= 7 else ("medium" if score[slug] >= 4 else "low")
        matches.append({
            "id": slug,
            "title": title,
            "certainty": cert,
            "score": score[slug],
            "evidence": ev[slug],
            "action": ACTIONS[slug],
        })
    matches.sort(key=lambda m: (-m["score"], order[m["id"]]))

    bootc = prop_values["sys.boot_completed"] if prop_reliable else None
    usable = bool(boot_lines or log_lines or ierr)
    primary = None
    if bootc == "1":
        status = "boot_completed"
        nxt = ("sys.boot_completed=1: Android reports boot complete. Keep the logs and verify "
               "hardware/radio functions; no failure cause selected.")
    elif not usable:
        status = "no_usable_log"
        nue = []
        if not boot_lines:
            nue.append("no usable pstore/last_kmsg/dmesg boot lines")
        if not log_lines:
            nue.append("no Android logcat lines")
        if ctx_rec:
            nue.append("TWRP context files excluded (getprop, dmesg, logcat, recovery.log describe TWRP)")
        for rel, t in cats["marker"]:
            lines = [x for x in t.splitlines() if x.strip()]
            nue.append(f"{rel}: {lines[0].strip() if lines else 'marker'}")
        for rel, _ in cats["absent"]:
            nue.append(f"{rel}: not present")
        if not nue:
            nue.append("no boot trace, logcat or installer error available")
        primary = {
            "id": "no_usable_log",
            "title": titles["no_usable_log"],
            "certainty": "high",
            "score": 10,
            "evidence": nue[:12],
            "action": ACTIONS["no_usable_log"],
        }
        matches = [primary]
        nxt = primary["action"]
    elif matches and matches[0]["score"] >= 4:
        status = "probable_cause"
        primary = matches[0]
        nxt = primary["action"]
    else:
        status = "undetermined"
        nxt = ("Logs are present but no listed cause is strongly supported. Capture full "
               "pstore/last_kmsg, Android logcat and complete getprop; do not change images.")
    return {
        "input": str(root),
        "status": status,
        "facts": facts,
        "primary_cause": primary,
        "matches": matches,
        "next_action": nxt,
    }


def show(res):
    f = res["facts"]
    e = f["evidence"]
    print(f"Boot log triage — {res['input']}")
    print(f"Capture context: {f['capture_context']}")
    print(f"Evidence: pstore={len(e['pstore_boot_logs'])} last_kmsg={int(e['last_kmsg'])} "
          f"dmesg_boot={len(e['dmesg_boot_logs'])} logcat={len(e['logcat'])} "
          f"props={int(e['props_captured'])} recovery={len(e['recovery_log'])}")
    print("\n== (a) FACTS READ ==")
    if e["props_captured"]:
        note = " (context only, not the failed boot)" if e["props_context_only"] else ""
        print(f"Properties: captured — {e['props_source']}{note}")
        for k in KEY_PROPS:
            v = f["props"].get(k)
            if v is not None:
                print(f"  {k} = {v!r}")
    else:
        print("Properties: not captured")
    md = f["mainline_done"]
    if md["present"] is None:
        md_txt = "not captured"
    elif md["present"]:
        md_txt = "present" + (f" (content: {md['content']!r})" if md.get("content") else "")
    else:
        md_txt = "absent"
    print("mainline_done: " + md_txt)
    pm = f["partition_mounts"]
    print("Partition mount results: " + (", ".join(f"{k}={v}" for k, v in sorted(pm.items())) if pm else "none parsed"))
    for label, key in (
        ("AVC denials", "avc_lines"),
        ("SELinux policy failures", "policy_lines"),
        ("NetBpfLoad/bpfloader lines", "netbpfload_lines"),
        ("TEEGRIS wait lines", "teegris_wait_lines"),
        ("Keymaster/keystore2/TEEGRIS lines", "keymaster_keystore_lines"),
        ("Data/FBE lines", "fbe_lines"),
        ("VINTF lines", "vintf_lines"),
        ("super/partition mount lines", "mount_lines"),
        ("Zygote/framework lines", "zygote_framework_lines"),
        ("Kernel oops/panic lines", "oops_panic_lines"),
        ("Recovery/installer errors", "installer_errors"),
    ):
        xs = f[key]
        extra = f" (blocking={f['avc_blocking_count']}, non-blocking={f['avc_nonblocking_count']})" if key == "avc_lines" and xs else ""
        print(f"{label}: {len(xs)}{extra}")
        for x in xs[:8]:
            print("  " + x)
        if len(xs) > 8:
            print(f"  ... (+{len(xs) - 8} more)")
    bc = f["sys_boot_completed"]
    bc_txt = "not captured" if bc is None else bc
    if e["props_context_only"] and bc is not None:
        bc_txt += " (source: recovery/TWRP — context only)"
    print("sys.boot_completed: " + bc_txt)
    print("\n== (b) PROBABLE CAUSE ==")
    p = res["primary_cause"]
    if p:
        print(f"# {p['id']} — {p['title']} [certainty: {p['certainty']}; score {p['score']}]")
        print("Evidence:")
        for x in p["evidence"]:
            print("  - " + x)
    else:
        print(f"No probable cause selected (status: {res['status']}).")
    others = [m for m in res["matches"] if (not p or m["id"] != p["id"]) and m["certainty"] in ("high", "medium")]
    if others:
        print("Other compatible causes:")
        for m in others:
            print(f"  - {m['id']} {m['title']} [{m['certainty']}; score {m['score']}]")
    print("\n== (c) NEXT ACTION ==\n" + res["next_action"])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("log_dir")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.log_dir)
    if not root.is_dir():
        print(f"Error: not a directory: {root}", file=sys.stderr)
        return 2
    res = triage(root)
    print(json.dumps(res, indent=2, ensure_ascii=False)) if a.json else show(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
