"""One module per CLI verb (D-16).

Each module in this package is one `gli` verb and exposes `register(subparsers)`,
which adds exactly one subparser and sets `func` on it to a callable
`(args) -> int` returning the process exit code. `gli.cli.main` discovers the
modules by name, so adding a verb means adding one file here and never editing
`cli.py`.
"""
