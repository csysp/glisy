"""GLI v1.0 core: the one implementation of the formula, ported from the research prototype (D-01, D-31).

``stages``, ``pipeline`` and ``compare`` are byte-identical copies of ``research/phase1/liqindex``;
``modes`` differs only by the ``NotComputable(ValueError)`` signal at the "not computable now" sites.
The package is pure except ``methodology`` (reads one file and its hash sidecar) and ``calendar``
(time zones, added by plan 04-08).
"""
