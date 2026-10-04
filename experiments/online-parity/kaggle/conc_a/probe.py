# Concurrency probe (jev M7h lane K): holds one GPU session for 4 minutes, prints GPU info, does nothing else.
import subprocess, time
print(subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout, flush=True)
for i in range(8):
    print(f"alive {time.strftime('%H:%M:%S')}", flush=True); time.sleep(30)
