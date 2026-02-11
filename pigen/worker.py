import os
from multiprocessing import Queue as MPQueue, Event
from engines import chudnovsky_digits, nilakantha_digits, machin_digits


def worker_entry(engine_name: str, digits: int, batch: int, out_path: str, out_q: MPQueue, ctl_evt: Event):
    try:
        if engine_name.startswith("Chudnovsky"):
            gen = chudnovsky_digits(digits, batch)
        elif engine_name.startswith("Nilakantha"):
            gen = nilakantha_digits(digits, batch)
        else:
            gen = machin_digits(digits, batch)

        if out_path:
            with open(out_path, "wb") as f:
                for chunk in gen:
                    f.write(chunk.encode("ascii"))
                    if ctl_evt.is_set():
                        break
                f.flush()
            out_q.put({"status": f"Saved to {os.path.basename(out_path)}", "done": True})
        else:
            for chunk in gen:
                out_q.put(chunk)
                if ctl_evt.is_set():
                    break
            out_q.put({"status": "Done", "done": True})
    except Exception as e:
        out_q.put({"status": f"Error: {e}", "done": True})
