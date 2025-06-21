#!/bin/zsh
# Generate self-signed SSL cert for local development
CERT_DIR="$(pwd)/certs"
mkdir -p "$CERT_DIR"
openssl req -x509 -newkey rsa:4096 -keyout "$CERT_DIR/key.pem" -out "$CERT_DIR/cert.pem" -days 365 -nodes -subj "/CN=localhost"
echo "Self-signed certificate generated at $CERT_DIR/cert.pem and $CERT_DIR/key.pem"
