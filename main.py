"""Start CryptoLab.

    python main.py              open the graphical application
    python main.py --selftest   run the quick self-test in the terminal
"""

import sys

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        from cryptolab import selftest

        results = selftest.run()
        for name, passed, detail in results:
            print(f"[{'PASS' if passed else 'FAIL'}] {name} {detail}")
        print(f"{sum(p for _, p, _ in results)}/{len(results)} checks passed")
        sys.exit(0 if all(p for _, p, _ in results) else 1)

    from cryptolab.gui.app import main

    main()
