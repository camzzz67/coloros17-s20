#!/usr/bin/env python3
"""Offline tests for triage-boot.py using synthetic log folders only."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).with_name("triage-boot.py")
COLLECT = Path(__file__).with_name("collect-boot-logs.sh")


def run_triage(files):
    with tempfile.TemporaryDirectory(prefix="triage-test-") as tmp:
        root = Path(tmp)
        for rel, content in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                p.write_bytes(content)
            else:
                p.write_text(content, encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(TOOL), str(root), "--json"],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"triage-boot.py exit {proc.returncode}: {proc.stderr}\n{proc.stdout}")
        return json.loads(proc.stdout)


class TriageTests(unittest.TestCase):
    def assertPrimary(self, res, cid, certainty="high"):
        self.assertEqual(res["status"], "probable_cause")
        self.assertIsNotNone(res["primary_cause"], res)
        self.assertEqual(res["primary_cause"]["id"], cid, res["primary_cause"])
        self.assertEqual(res["primary_cause"]["certainty"], certainty, res["primary_cause"])
        self.assertTrue(res["next_action"])
        self.assertTrue(res["primary_cause"]["evidence"])

    def test_netbpfload_kernel_gate_and_reboot(self):
        res = run_triage({
            "pstore/console-ramoops-0": (
                "init: starting service 'bpfloader'...\n"
                "NetBpfLoad: Android 25Q2 requires kernel 5.4.\n"
                "init: Service 'bpfloader' exited with status 6\n"
                "init: reboot_on_failure reboot,bpfloader-failed\n"
            ),
            "getprop.txt": "[ro.twrp.boot]: [1]\n[sys.boot_completed]: [0]\n",
            "props-key.txt": "[bpf.progs_loaded]: []\n[sys.boot_completed]: [0]\n",
            "netd_shared_mainline_done.absent": "not present on phone: /sys/fs/bpf/netd_shared/mainline_done\n",
        })
        f = res["facts"]
        self.assertEqual(f["capture_context"][:11], "recovery/TW")
        self.assertTrue(f["evidence"]["props_context_only"])
        self.assertGreaterEqual(len(f["netbpfload_lines"]), 1)
        self.assertIn("requires kernel 5.4", " ".join(res["primary_cause"]["evidence"]))
        self.assertPrimary(res, "netbpfload_compat")
        self.assertIn("bpfloader", res["next_action"])

    def test_netbpfload_wait_bpf_progs_loaded_and_mainline_done(self):
        res = run_triage({
            "pstore/pmsg-ramoops-0": "init: start_waiting_for_property(\"bpf.progs_loaded\", \"1\")\n",
            "getprop.txt": "[ro.build.version.sdk]: [37]\n[bpf.progs_loaded]: [0]\n[sys.boot_completed]: []\n",
            "props-key.txt": "[bpf.progs_loaded]: [0]\n[sys.boot_completed]: []\n",
            "netd_shared_mainline_done.absent": "not present on phone: /sys/fs/bpf/netd_shared/mainline_done\n",
        })
        f = res["facts"]
        self.assertEqual(f["capture_context"], "Android userspace capture")
        self.assertEqual(f["bpf_progs_loaded"], "0")
        self.assertIs(f["mainline_done"]["present"], False)
        self.assertIn("start_waiting_for_property", " ".join(res["primary_cause"]["evidence"]))
        self.assertPrimary(res, "netbpfload_compat")

    def test_teegris_wait_for_prop_no_timeout(self):
        res = run_triage({
            "pstore/pmsg-ramoops-0": (
                "init: start_waiting_for_property(\"vendor.tzdaemon\", \"Ready\")\n"
                "tzdaemon: Failed to open libteecl. error: 2\n"
                "init: start_waiting_for_property(\"vendor.tzts_daemon\", \"Ready\")\n"
            ),
            "getprop.txt": "[ro.twrp.boot]: [1]\n[vendor.tzdaemon]: []\n[vendor.tzts_daemon]: []\n",
            "props-key.txt": (
                "[vendor.tzdaemon]: []\n[vendor.tzts_daemon]: []\n"
                "[init.svc.tz_service]: []\n[init.svc.tzts_service]: []\n"
            ),
        })
        f = res["facts"]
        self.assertTrue(f["evidence"]["props_context_only"])
        self.assertIn("vendor.tzdaemon", " ".join(f["teegris_wait_lines"]))
        self.assertIn("vendor.tzdaemon", " ".join(res["primary_cause"]["evidence"]))
        self.assertPrimary(res, "teegris_wait_for_prop")
        self.assertIn("fake Ready", res["next_action"])

    def test_keymaster_keystore2_teegris_failure(self):
        res = run_triage({
            "pstore/console-ramoops-0": (
                "keystore2: No TEE KeyMint implementation found!\n"
                "keystore2: Terminating due to failure to set keystore.module_hash.sent property, blocking boot:\n"
                "tzts_daemon: InitializeContext ACSD_DRV failed: 0xffffffff\n"
            ),
            "getprop.txt": "[ro.build.version.sdk]: [37]\n[sys.boot_completed]: []\n",
            "props-key.txt": (
                "[vendor.tzdaemon]: [Ready]\n[vendor.tzts_daemon]: [Ready]\n"
                "[init.svc.tz_service]: [running]\n[init.svc.tzts_service]: [running]\n"
                "[init.svc.keystore2]: [stopped]\n[keystore.module_hash.sent]: []\n"
                "[init.svc.vendor.keymaster-4-0]: [running]\n"
                "[init.svc.vendor.keymaster-4-0_strongbox]: [stopped]\n[sys.boot_completed]: []\n"
            ),
        })
        f = res["facts"]
        self.assertIn("No TEE KeyMint implementation found!", " ".join(f["keymaster_keystore_lines"]))
        self.assertEqual(f["props"]["init.svc.keystore2"], "stopped")
        self.assertPrimary(res, "keymaster_keystore_teegris")
        self.assertIn("module_hash", res["next_action"])

    def test_fbe_data_crypto_with_ro_crypto_state(self):
        res = run_triage({
            "pstore/console-ramoops-0": (
                "init: Failed to mount /data: Invalid argument\n"
                "init: init_user0 failed: Operation not permitted\n"
            ),
            "logcat.txt": "E vold: Failed to mount /data: Invalid argument\n",
            "getprop.txt": "[ro.build.version.sdk]: [37]\n[ro.crypto.state]: [encrypted]\n[sys.boot_completed]: []\n",
            "props-key.txt": (
                "[vendor.tzdaemon]: [Ready]\n[vendor.tzts_daemon]: [Ready]\n"
                "[init.svc.tz_service]: [running]\n[init.svc.tzts_service]: [running]\n"
                "[ro.crypto.state]: [encrypted]\n[sys.boot_completed]: []\n"
            ),
        })
        f = res["facts"]
        self.assertEqual(f["ro_crypto_state"], "encrypted")
        self.assertIn("/data", " ".join(res["primary_cause"]["evidence"]))
        self.assertIn("ro.crypto.state", " ".join(res["primary_cause"]["evidence"]))
        self.assertPrimary(res, "fbe_data_crypto")
        self.assertIn("Format Data", res["next_action"])

    def test_selinux_blocking_avc_property_set(self):
        res = run_triage({
            "pstore/console-ramoops-0": (
                "init: avc: denied { set } for property=vendor.tzdaemon pid=1 comm=\"init\" "
                "scontext=u:r:vendor_init:s0 tcontext=u:object_r:vendor_tzdaemon_prop:s0 tclass=property_service\n"
                "init: Unable to set property 'vendor.tzdaemon' to 'Ready'\n"
            ),
            "getprop.txt": "[ro.twrp.boot]: [1]\n",
        })
        f = res["facts"]
        self.assertGreaterEqual(f["avc_blocking_count"], 1)
        self.assertGreaterEqual(len(f["avc_lines"]), 1)
        self.assertIn("avc: denied", " ".join(res["primary_cause"]["evidence"]))
        self.assertPrimary(res, "selinux_avc")
        self.assertIn("scontext", res["next_action"])

    def test_vintf_sepolicy_vndk_version(self):
        res = run_triage({
            "logcat.txt": (
                "E Build: Vendor interface is incompatible, error=1\n"
                "W Build: Sepolicy version 30.0 doesn't satisify the requirements.\n"
                "W Build: Vndk version 30 is not supported. Supported versions in framework manifest are: []\n"
            ),
            "getprop.txt": "[ro.build.version.sdk]: [37]\n[sys.boot_completed]: []\n",
            "props-key.txt": "[sys.boot_completed]: []\n",
        })
        f = res["facts"]
        self.assertGreaterEqual(len(f["vintf_lines"]), 3)
        self.assertPrimary(res, "vintf_compat", "medium")
        self.assertIn("fix-vintf-check.sh", res["next_action"])
        self.assertIn("cosmetic", res["next_action"])

    def test_super_partitions_mount_failure(self):
        res = run_triage({
            "pstore/console-ramoops-0": (
                "init: Could not read logical partition metadata from /dev/block/by-name/super\n"
                "init: [libfs_mgr]__mount(source=/dev/block/dm-0,target=/vendor,type=erofs)=-1: Invalid argument\n"
                "init: Failed to mount /system: Invalid argument\n"
                "init: Failed to mount required partitions early ...\n"
            ),
        })
        f = res["facts"]
        self.assertEqual(f["partition_mounts"].get("/vendor"), "failed")
        self.assertGreaterEqual(len(f["mount_lines"]), 3)
        self.assertIn("/vendor", " ".join(res["primary_cause"]["evidence"]))
        self.assertPrimary(res, "super_mount")
        self.assertIn("super", res["next_action"])

    def test_zygote_framework_crash(self):
        res = run_triage({
            "logcat.txt": (
                "E init: Service 'zygote' exited with status 1\n"
                "F DEBUG: FATAL EXCEPTION IN SYSTEM PROCESS: main\n"
                "F linker: dlopen failed: cannot locate symbol \"_ZN7android5FenceD1Ev\" referenced by libfoo.so\n"
            ),
            "getprop.txt": (
                "[ro.build.version.sdk]: [37]\n[sys.boot_completed]: []\n"
                "[init.svc.zygote]: [restarting]\n[init.svc.surfaceflinger]: [running]\n"
            ),
            "props-key.txt": "[sys.boot_completed]: []\n[init.svc.zygote]: [restarting]\n[init.svc.surfaceflinger]: [running]\n",
        })
        f = res["facts"]
        self.assertEqual(f["capture_context"], "Android userspace capture")
        self.assertGreaterEqual(len(f["zygote_framework_lines"]), 3)
        self.assertIn("zygote", " ".join(res["primary_cause"]["evidence"]))
        self.assertPrimary(res, "zygote_framework")
        self.assertIn("FATAL EXCEPTION", res["next_action"])

    def test_no_usable_log_only_markers_and_twrp_context(self):
        res = run_triage({
            "pstore/EMPTY.txt": "no files in /sys/fs/pstore\n",
            "last_kmsg.absent": "not present on phone: /proc/last_kmsg\n",
            "logcat.absent": "not present on phone: logcat command\n",
            "getprop.txt": "[ro.twrp.boot]: [1]\n[sys.boot_completed]: [0]\n",
            "props-key.txt": "[vendor.tzdaemon]: []\n[sys.boot_completed]: [0]\n",
            "dmesg.txt": "Linux version 4.19.325 (TWRP kernel)\n",
            "recovery.log": "I:install: done\n",
        })
        f = res["facts"]
        self.assertTrue(f["evidence"]["pstore_empty_marker"])
        self.assertTrue(f["evidence"]["props_context_only"])
        self.assertEqual(res["status"], "no_usable_log")
        self.assertEqual(res["primary_cause"]["id"], "no_usable_log")
        self.assertEqual(res["primary_cause"]["certainty"], "high")
        self.assertIn("pstore", res["next_action"])

    def test_twrp_context_files_are_not_boot_evidence(self):
        res = run_triage({
            "getprop.txt": (
                "[ro.twrp.boot]: [1]\n[ro.boot.mode]: [recovery]\n"
                "[ro.crypto.state]: [unencrypted]\n[sys.boot_completed]: [1]\n[vendor.tzdaemon]: []\n"
            ),
            "props-key.txt": (
                "[ro.crypto.state]: [unencrypted]\n[sys.boot_completed]: [1]\n"
                "[vendor.tzdaemon]: []\n"
            ),
            "dmesg.txt": (
                "init: Failed to mount /data: No such file or directory\n"
                "init: avc: denied { read } for comm=\"recovery\" scontext=u:r:recovery:s0 "
                "tcontext=u:object_r:system_file:s0 tclass=file\n"
                "NetBpfLoad: Android 25Q2 requires kernel 5.4.\n"
            ),
            "logcat.txt": (
                "E init: avc: denied { set } for scontext=u:r:vendor_init:s0 "
                "tcontext=u:object_r:vendor_tzdaemon_prop:s0 tclass=property_service\n"
            ),
            "pstore/EMPTY.txt": "no files in /sys/fs/pstore\n",
            "recovery.log": "TWRP normal line\n",
        })
        f = res["facts"]
        self.assertIn("TWRP", f["capture_context"])
        self.assertTrue(f["evidence"]["props_context_only"])
        self.assertEqual(f["avc_lines"], [])
        self.assertEqual(f["netbpfload_lines"], [])
        self.assertEqual(f["fbe_lines"], [])
        self.assertEqual(f["sys_boot_completed"], "1")
        self.assertEqual(res["status"], "no_usable_log")
        self.assertEqual(res["primary_cause"]["id"], "no_usable_log")

    def test_boot_completed_android_props_no_failure_cause(self):
        res = run_triage({
            "pstore/EMPTY.txt": "no files in /sys/fs/pstore\n",
            "getprop.txt": (
                "[ro.build.version.sdk]: [37]\n[sys.boot_completed]: [1]\n"
                "[init.svc.zygote]: [running]\n"
            ),
            "logcat.txt": "I ActivityManager: Boot completed\n",
        })
        self.assertEqual(res["status"], "boot_completed")
        self.assertIsNone(res["primary_cause"])
        self.assertEqual(res["facts"]["sys_boot_completed"], "1")
        self.assertIn("boot complete", res["next_action"])

    def test_teegris_wait_from_android_props_only(self):
        props = (
            "[vendor.tzdaemon]: []\n[vendor.tzts_daemon]: []\n"
            "[init.svc.tz_service]: [stopped]\n[init.svc.tzts_service]: [stopped]\n"
        )
        res = run_triage({
            "getprop.txt": (
                "[ro.build.version.sdk]: [37]\n[sys.boot_completed]: []\n" + props
            ),
            "props-key.txt": props + "[sys.boot_completed]: []\n",
            "pstore/pmsg-ramoops-0": "init: processing action (post-fs)\n",
        })
        f = res["facts"]
        self.assertFalse(f["evidence"]["props_context_only"])
        self.assertIn("vendor.tzdaemon", " ".join(res["primary_cause"]["evidence"]))
        self.assertPrimary(res, "teegris_wait_for_prop")

    def test_recovery_log_readback_error_classified_super(self):
        res = run_triage({
            "recovery.log": "ERROR: readback digest differs from images.sha256 for super\nREFUSED\n",
            "pstore/EMPTY.txt": "no files in /sys/fs/pstore\n",
            "getprop.txt": "[ro.twrp.boot]: [1]\n",
        })
        f = res["facts"]
        self.assertGreaterEqual(len(f["installer_errors"]), 1)
        self.assertIn("readback", " ".join(res["primary_cause"]["evidence"]))
        self.assertPrimary(res, "super_mount", "medium")


class CollectScriptTests(unittest.TestCase):
    def test_script_is_read_only_and_covers_required_items(self):
        script = COLLECT.read_text(encoding="utf-8")
        required = [
            "/sdcard/ColorOS17-logs", "/tmp/recovery.log", "/sys/fs/pstore",
            "/proc/last_kmsg", "dmesg >", "logcat -b all -d",
            "/sys/fs/bpf/netd_shared/mainline_done",
            "vendor.tzdaemon", "vendor.tzts_daemon", "vendor.TEEGRIS.loaded",
            "init.svc.tz_service", "init.svc.tzts_service", "init.svc.keystore2",
            "keystore.module_hash.sent", "bpf.progs_loaded", "sys.boot_completed",
            "init.svc.zygote", "ro.crypto.state",
        ]
        for needle in required:
            self.assertIn(needle, script)
        for forbidden in ("dd if=", "dd of=", "mount -o", "setprop ", "mkfs", "wipe", "fastboot", "reboot -"):
            self.assertNotIn(forbidden, script)
        self.assertIn("OUT=/sdcard/ColorOS17-logs", script)
        self.assertIn("> \"$OUT/", script)

    def test_script_has_posix_shell_syntax(self):
        proc = subprocess.run(["/bin/sh", "-n", str(COLLECT)], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
