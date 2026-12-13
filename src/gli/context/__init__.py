"""Context series for the chart page (decisions K175 and K176).

This package holds third-party index levels (three FRED daily closes: the S&P 500, the Nasdaq
Composite and the Nasdaq US 500 Large Cap Equal Weight index; and two Yahoo monthly closes: the
S&P 500 Equal Weight index and the RSP ETF) in a store of their own, beside the main store, so the chart page can
overlay them on the GLI. Nothing here is read by the formula, the prints, ``inputs_hash``
or ``gli verify``, and the main store is never opened from this package. The series are not
connectors of the index run: they are outside ``gli.connectors.KNOWN`` and
``gli.connectors.PRIMARY_ORDER``.
"""
