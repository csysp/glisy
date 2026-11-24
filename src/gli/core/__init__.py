"""GLI v1.0 formula, implemented once (D-06, RI-1): pure, no file, network or clock access.

Ported from the frozen research copy ``research/phase1/liqindex`` (the research copy and
``tests/oracle`` stay as the independent checks). Modules:

    stages        one pure function per stage of the formula
    pipeline      compute_monthly, score_from_signals, is_complete, last_complete_month
    compare       the one tolerant comparator (REL_TOL, ABS_TOL, BOUNDARY_TOL)
    modes         compute_print for official, flash and nowcast prints, inputs hash
    methodology   structural validation of the parsed methodology and its byte digest
    manifest      consumed series ids and per-series digests of the canonical inputs

Purity rule: this package imports only pandas, numpy and the standard-library modules
math, decimal, dataclasses, typing, collections, itertools, functools, datetime, hashlib,
json, re. Reading the methodology file (``tomllib``, paths) lives in ``gli.methodology_io``;
the AST test ``tests/service/test_svc_core_port.py`` enforces this.
"""
