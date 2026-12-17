#!/system/bin/sh
# Read-only boot-log collection for ColorOS 17 v2 on Galaxy S20 (x1s).
# Run in TWRP (Terminal, or: adb push ... /tmp/ && adb shell sh /tmp/collect-boot-logs.sh).
# Reads logs and properties only; writes only under /sdcard/ColorOS17-logs/.
# Never writes, mounts or formats a partition.
set -u

OUT=/sdcard/ColorOS17-logs

if ! mkdir -p "$OUT/pstore" 2>/dev/null; then
  echo "ERROR: cannot create $OUT (is /sdcard mounted?)" >&2
  exit 1
fi

put_absent() {
  printf 'not present on phone: %s\n' "$1" > "$2"
}

echo "Collecting ColorOS 17 logs into $OUT ..."

# 1. pstore first: another boot can overwrite it.
ls -l /sys/fs/pstore > "$OUT/pstore-list.txt" 2>&1
pstore_n=0
for f in /sys/fs/pstore/*; do
  [ -f "$f" ] || continue
  b=${f##*/}
  if cat "$f" > "$OUT/pstore/$b" 2>/dev/null; then
    pstore_n=$((pstore_n + 1))
  else
    put_absent "$f (unreadable)" "$OUT/pstore/$b.absent"
  fi
done
if [ "$pstore_n" -eq 0 ]; then
  printf 'no files in /sys/fs/pstore\n' > "$OUT/pstore/EMPTY.txt"
fi

# 2. Failed-boot kernel/init log and last TWRP/installer log.
if [ -r /proc/last_kmsg ]; then
  cat /proc/last_kmsg > "$OUT/last_kmsg.txt" 2>&1
else
  put_absent /proc/last_kmsg "$OUT/last_kmsg.absent"
fi

if [ -r /tmp/recovery.log ]; then
  cat /tmp/recovery.log > "$OUT/recovery.log" 2>&1
else
  put_absent /tmp/recovery.log "$OUT/recovery.log.absent"
fi

# 3. dmesg and logcat: in TWRP these describe the TWRP kernel and TWRP
# userspace, not the failed ColorOS boot. They are kept as context only;
# pstore and last_kmsg hold the failed-boot trace.
dmesg > "$OUT/dmesg.txt" 2>&1 || true

if command -v logcat >/dev/null 2>&1; then
  logcat -b all -d > "$OUT/logcat.txt" 2>&1 || true
else
  put_absent 'logcat command' "$OUT/logcat.absent"
fi

# 4. Properties: full snapshot plus the keys from reports/VERIF-TEEGRIS.md
# section 5.3 (TWRP values, context only; not the failed Android boot).
getprop > "$OUT/getprop.txt" 2>&1 || true
{
  for p in \
    vendor.tzdaemon \
    vendor.tzts_daemon \
    vendor.TEEGRIS.loaded \
    init.svc.tz_service \
    init.svc.tzts_service \
    init.svc.tz_msg_recv \
    init.svc.vendor.keymaster-4-0 \
    init.svc.vendor.keymaster-4-0_strongbox \
    init.svc.keystore2 \
    keystore.module_hash.sent \
    bpf.progs_loaded \
    sys.boot_completed \
    init.svc.zygote \
    init.svc.surfaceflinger \
    ro.crypto.state; do
    v=$(getprop "$p" 2>/dev/null)
    printf '[%s]: [%s]\n' "$p" "$v"
  done
} > "$OUT/props-key.txt" 2>&1

# 5. netd_shared/mainline_done BPF node (read-only; often absent in TWRP).
BPF_NODE=/sys/fs/bpf/netd_shared/mainline_done
if [ -e "$BPF_NODE" ]; then
  {
    ls -l "$BPF_NODE" 2>&1
    echo "== content"
    if cat "$BPF_NODE" 2>&1; then
      echo
    fi
  } > "$OUT/netd_shared_mainline_done.txt" 2>&1
else
  put_absent "$BPF_NODE" "$OUT/netd_shared_mainline_done.absent"
fi

sync
echo "Done. Files are in: $OUT"
ls -lR "$OUT"
