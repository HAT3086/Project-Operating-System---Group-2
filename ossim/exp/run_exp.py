import re
import subprocess
from pathlib import Path

OSSIM = Path(__file__).resolve().parent.parent / "ossim"


def run_once(workload, flags):
    """Run ossim once and return its summary metrics as a dictionary.

    flags is a list of strings, e.g. ["--sched", "rr", "--quantum", "4"].
    The run is incomplete if result["finished"] < result["total"]. If no
    process finished, ossim prints no averages, so the avg_turnaround,
    avg_waiting and avg_response keys are missing.
    """
    cmd = [str(OSSIM), str(workload), *flags]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"ossim failed (exit code {proc.returncode}): {' '.join(cmd)}\n{proc.stderr}"
        )

    # Match the whole line, as a workload's name could contain "summary".
    _, found, text = proc.stdout.partition("\nsummary\n")
    if not found:
        raise RuntimeError(f"no summary in ossim output: {' '.join(cmd)}")

    result = {
        key: float(value) if "." in value else int(value)
        for key, value in re.findall(r"(\w+)=([\d.]+)", text)
    }

    # The pattern above reads only the 1 of "finished=1/2"; get both numbers.
    finished, total = re.search(r"finished=(\d+)/(\d+)", text).groups()
    result["finished"] = int(finished)
    result["total"] = int(total)
    return result
