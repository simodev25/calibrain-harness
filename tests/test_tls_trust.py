"""Outbound TLS must trust a real CA bundle, not a broken/empty default store."""
import ssl
import shutil
import subprocess
from threading import Thread
import socket

import pytest


def test_tls_context_uses_a_populated_ca_bundle():
    from ctb.engine import tls_context
    ctx = tls_context()
    assert isinstance(ctx, ssl.SSLContext)
    # A working store has many CA roots; the broken framework store has none.
    assert ctx.cert_store_stats()["x509_ca"] > 10


@pytest.mark.parametrize("trusted,hostname", [(True, "localhost"), (True, "wrong.local"), (False, "localhost")])
def test_tls_from_local_certificate(tmp_path, monkeypatch, trusted, hostname):
    from ctb.engine import tls_context

    openssl = shutil.which("openssl")
    if not openssl:
        pytest.skip("OpenSSL CLI required to generate local test certificates")
    cert, key = tmp_path / "cert.pem", tmp_path / "key.pem"
    subprocess.run([openssl, "req", "-x509", "-nodes", "-newkey", "rsa:2048", "-days", "1",
                    "-subj", "/CN=localhost", "-keyout", str(key), "-out", str(cert)],
                   capture_output=True, check=True)
    if trusted:
        monkeypatch.setenv("SSL_CERT_FILE", str(cert))
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(cert, key)
    cli, peer = socket.socketpair()
    cli.settimeout(4)
    peer.settimeout(4)

    def handshake():
        with peer:
            try:
                with server.wrap_socket(peer, server_side=True):
                    pass
            except ssl.SSLError:
                pass  # Client rejected the certificate; the assertion is on the client.

    worker = Thread(target=handshake)
    worker.start()
    try:
        with cli:
            if trusted and hostname == "localhost":
                with tls_context().wrap_socket(cli, server_hostname=hostname) as conn:
                    assert conn.getpeercert()
            else:
                with pytest.raises(ssl.SSLCertVerificationError):
                    tls_context().wrap_socket(cli, server_hostname=hostname)
    finally:
        worker.join()
