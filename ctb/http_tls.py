"""Verified outbound HTTPS for the live engine and backtest provider."""
import ssl

import certifi


def tls_context() -> ssl.SSLContext:
    # Keep configured/platform roots (including private CAs), then add public
    # roots for Python installs whose default CA store is missing.
    context = ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())
    return context
