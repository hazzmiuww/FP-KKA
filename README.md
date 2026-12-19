# RouteEase - Bagian Logic (1 file)

    routeease_logic/
    ├── logic.py            # seluruh logic: model + solver + pemuat skenario
    ├── demo_cli.py         # demo di terminal
    ├── tests/test_solver.py
    ├── data/sample_scenarios.json
    └── API.md              # antarmuka untuk tim Pygame

    python tests/test_solver.py    # uji vs brute force (300 kasus acak) + skenario contoh
    python demo_cli.py             # daftar skenario
    python demo_cli.py 0           # jalankan skenario 0 di terminal

Letakkan `logic.py` sejajar dengan `main.py`/folder game, lalu impor dengan
`from logic import Problem, Destination, solve, load_scenarios, fmt`.
