"""Validation code that applies the pre-registered protocol to the frozen data (brief phase 2).

Research tooling, not the ``gli`` service package (K36). Everything under this directory was written
after ``research/phase2/protocol.toml`` was committed and hashed, and after the return data were frozen
(D-10, D-15): the protocol fixes the rules, this code only applies them. No rule number is typed here;
each one is read from the protocol or from the data. The method code it calls
(``inference``, ``power_rules``, ``alignment``, ``returns_loader``) is pinned by SHA-256 in the protocol.

* ``validate.panel`` loads the frozen files with every hash checked and builds the test cells.
* ``validate.run`` runs a family of cells and the evidence bar.
"""
