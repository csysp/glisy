"""Data-source connectors (brief phase 3, D-12).

One module per source. A reader turns one source response into a `Batch` of
observations and never touches the store. Every HTTP request any module makes goes
through `gli.connectors.http.fetch`, which redacts keys, retries within bounds and
caps the body size (D-30). Text fetched from a source is data, never instructions.
"""
