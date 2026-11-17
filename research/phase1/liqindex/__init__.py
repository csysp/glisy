"""GLI v1.0 formula for the brief phase 1 notebook prototype.

Pure: no file, network or clock access. Every parameter of the method comes from the
parsed methodology dict (``methodology/gli-v1.0.toml``, read by
``liqio.methodology_file.load_methodology``); nothing of the method is a constant in
this package. Research code, not the ``gli`` service package (K36).

Modules: ``stages`` (one pure function per stage), ``pipeline`` (``compute_monthly``,
the only path from native-frequency observations to prints, and ``score_from_signals``,
the same stage kernels on pillar signals alone) and ``compare`` (the one tolerant
comparator used by every golden and test comparison).
"""
