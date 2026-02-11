# PIGen 

PIGen is a professional-grade Python GUI that generates digits of π with three selectable algorithms and real-time telemetry. It features a smooth "Digit Streamer" animation and a Turbo Mode for extreme precisions.

## Features

- Triple-engine selection:
  - Chudnovsky (Speedster)
  - Nilakantha (Visualizer)
  - Machin-like (Classic)
- Real-time CPU/RAM gauges
- Digit Streamer with batching at ~60fps
- Turbo Mode for precisions > 100,000,000 (writes to file, then replay)
- Multiprocessing worker to keep the UI responsive

## Requirements

- Python 3.10+
- Optional: `psutil` for telemetry gauges

Install optional dependency:

```bash
pip install psutil
```

## Run

```bash
python main.py
```

Use the dropdown to select the algorithm, enter the desired precision, and click Start. For Turbo Mode, choose an output file to save the digits (`.txt` or `.bin`) before starting.

## Notes

- For very large precisions, animation is disabled to prioritize raw compute and stability.
- Classes use `__slots__` to minimize memory overhead.

