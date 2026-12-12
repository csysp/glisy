"""Context series for the chart page (decisions K175 and K176).

This package holds third-party index levels (the S&P 500 and the Nasdaq Composite daily
closes from FRED) in a store of their own, beside the main store, so the chart page can
overlay them on the GLI. Nothing here is read by the formula, the prints, ``inputs_hash``
or ``gli verify``, and the main store is never opened from this package. The series are not
connectors of the index run: they are outside ``gli.connectors.KNOWN`` and
``gli.connectors.PRIMARY_ORDER``.
"""
