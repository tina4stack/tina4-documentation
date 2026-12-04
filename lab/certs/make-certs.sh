#!/bin/sh
# Copyright (c) 2026 Code Infinity
# SPDX-License-Identifier: MPL-2.0
#
# The throwaway CA + server certificate the lab's TLS listeners present
# (Mosquitto 8883, GreenMail SMTPS/IMAPS, Mailpit STARTTLS, Dovecot STARTTLS).
# Same recipe as tests/mqtt-infra.sh and tests/mail-infra.sh in each repo:
#   - the CA carries basicConstraints AND keyUsage, or OpenSSL 3 will not treat
#     it as a CA ("CA cert does not include key usage extension");
#   - the server certificate covers DNS:localhost AND IP:127.0.0.1, because
#     identity is checked against whatever host the client dialled.
# Runs inside alpine (compose service certs-init), so the host needs no openssl
# and Git Bash never rewrites "/CN=..." into a Windows path. Idempotent: existing
# certificates are kept, so a running suite never sees its CA change under it.
set -e
DIR="${1:-/certs}"
cd "$DIR"
if [ -s ca.crt ] && [ -s server.crt ] && [ -s greenmail.p12 ] && [ -s mailpit-auth ]; then
  echo "certs present in $DIR, kept"
  exit 0
fi
apk add --no-cache openssl >/dev/null
cat > ca.cnf <<'CNF'
[req]
distinguished_name=dn
x509_extensions=v3_ca
prompt=no
[dn]
CN=tina4-lab-test-ca
[v3_ca]
basicConstraints=critical,CA:TRUE
keyUsage=critical,keyCertSign,cRLSign
subjectKeyIdentifier=hash
CNF
cat > srv.ext <<'CNF'
basicConstraints=CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:localhost,IP:127.0.0.1
CNF
openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt -days 825 -config ca.cnf
openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj "/CN=localhost"
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
  -out server.crt -days 825 -extfile srv.ext
# GreenMail reads PKCS#12. Java 11+ reads OpenSSL 3's default (AES) format.
openssl pkcs12 -export -in server.crt -inkey server.key -name greenmail \
  -out greenmail.p12 -passout pass:changeit
printf '%s:%s\n' tina4 mail-secret > mailpit-auth
chmod 644 ./*
echo "certs generated in $DIR"
