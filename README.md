# SQLite query plans

Run `python sql_repro.py` with Python 3.10 or later. It needs only the standard library and runs against an in-memory database of 120,000 generated claim records. Use `--output receipt.json` to save the result.

The script runs the same parameterised aggregate three times: before indexing, after creating a covering index inside a transaction, and after rolling back that transaction. It checks that the results agree and that the original scan plan returns after rollback. The JSON includes SQLite's plan text and median local timings. Exact timings depend on the interpreter, SQLite version and machine.

Run `python -m unittest -v` to check the reproduction.

