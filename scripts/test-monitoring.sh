#!/usr/bin/env bash
# CI / isolated Linux lab only. Dependencies: nginx, openssl, curl, Python venv.
set -euo pipefail
umask 077
lab=$(mktemp -d)
mkdir -p "$lab"/{certs,runtime,logs}
cp infrastructure/monitoring.conf "$lab/nginx.conf"
for service in edge cloud; do
  openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
    -keyout "$lab/certs/$service-key.pem" -out "$lab/certs/$service-cert.pem" \
    -subj '/CN=localhost' -addext 'subjectAltName=IP:127.0.0.1,DNS:localhost' 2>"$lab/keygen.log"
done
python -m cloud --lab "$lab" init
nginx -t -p "$lab/" -c nginx.conf
pids=()
finish() {
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
  wait || true
  rm -rf -- "${lab:?}"
}
trap finish EXIT
python -m edge --lab "$lab" serve &
pids+=("$!")
python -m cloud --lab "$lab" serve &
pids+=("$!")
nginx -p "$lab/" -c nginx.conf -g 'daemon off;' &
pids+=("$!")
for service in edge cloud; do
  port=8443
  if [[ "$service" == cloud ]]; then port=9443; fi
  curl --noproxy '*' --retry 10 --retry-connrefused --retry-delay 1 --max-time 5 \
    --silent --show-error --cacert "$lab/certs/$service-cert.pem" \
    "https://127.0.0.1:$port/" -o /dev/null
done
PYTHONPATH=. python tests/cloud_https.py "$lab"
