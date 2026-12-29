"""Create the private CA once. Reissue only the server certificate when Wi-Fi changes."""

import ipaddress
import os
import socket
import subprocess
from datetime import UTC, datetime, timedelta
from functools import cache
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

BASE = Path(__file__).resolve().parents[1] / ".local" / "itime-home"


@cache
def local_address():
    if os.name == "nt":
        command = (
            "Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and "
            "$_.NetAdapter.Status -eq 'Up' -and $_.NetAdapter.HardwareInterface } | "
            "ForEach-Object { $_.IPv4Address.IPAddress }"
        )
        try:
            shell = Path(os.environ.get("SystemRoot", "C:/Windows")) / (
                "System32/WindowsPowerShell/v1.0/powershell.exe"
            )
            result = subprocess.run(
                [str(shell), "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True, text=True, timeout=15, check=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            for address in result.stdout.splitlines():
                ip = ipaddress.ip_address(address.strip())
                if ip.version == 4 and ip.is_private and not ip.is_loopback:
                    return str(ip)
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 9))
            ip = sock.getsockname()[0]
            if any(ipaddress.ip_address(ip) in ipaddress.ip_network(network)
                   for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
                return ip
    except OSError:
        pass
    return "127.0.0.1"


def certificate(address):
    pub = BASE / "res/raw/itime_home_ca.pem"
    private = BASE / "ca.key"
    pub.parent.mkdir(exist_ok=True, parents=True)
    now = datetime.now(UTC)

    def make_key(path):
        key = ec.generate_private_key(ec.SECP256R1())
        path.write_bytes(key.private_bytes(serialization.Encoding.PEM,
                         serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        return key

    def name(label):
        return x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, label)])

    def builder(key, label, issuer, days):
        return (x509.CertificateBuilder().subject_name(name(label)).issuer_name(issuer)
                .public_key(key.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(now - timedelta(days=1))
                .not_valid_after(now + timedelta(days=days)))

    if not private.exists() and not pub.exists():
        make_key(private)
    key = serialization.load_pem_private_key(private.read_bytes(), password=None)
    if not pub.exists() or not any(
        e.oid == x509.ExtensionOID.SUBJECT_KEY_IDENTIFIER
        for e in x509.load_pem_x509_certificate(pub.read_bytes()).extensions
    ):
        ca = (builder(key, "iTime Home CA", name("iTime Home CA"), 3650)
              .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), False)
              .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
              .add_extension(x509.KeyUsage(False, False, False, False, False, True, True,
                                          False, False), critical=True)
              .sign(key, hashes.SHA256()))
        pub.write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    ca = x509.load_pem_x509_certificate(pub.read_bytes())
    server = make_key(BASE / "server.key")
    names = [x509.IPAddress(ipaddress.ip_address(ip))
             for ip in sorted({address, "127.0.0.1", "10.0.2.2"})]
    cert = (builder(server, "iTime Home", ca.subject, 360)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(key.public_key()),
                           critical=False)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(server.public_key()), False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.SubjectAlternativeName(names), critical=False)
            .add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH]),
                           critical=False)
            .sign(key, hashes.SHA256()))
    (BASE / "server.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))


if __name__ == "__main__":
    ip = local_address()
    certificate(ip)
    print(f"https://{ip}:18766/")
