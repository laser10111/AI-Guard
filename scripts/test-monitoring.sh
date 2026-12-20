#!/usr/bin/env bash
# Disposable Linux lab only. No installation or change to system trust.
set -euo pipefail
umask 077
lab=$(mktemp -d)
pids=()
finish() {
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
  wait || true
  rm -rf -- "${lab:?}"
}
trap finish EXIT
mkdir -p "$lab"/{certs,runtime,logs}
cp infrastructure/monitoring.conf "$lab/nginx.conf"
for service in edge web cloud collector gateway; do
  use=serverAuth
  if [[ "$service" == gateway ]]; then use=clientAuth; fi
  openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
    -keyout "$lab/certs/$service-key.pem" -out "$lab/certs/$service-cert.pem" \
    -subj "/CN=$service" -addext 'subjectAltName=IP:127.0.0.1,DNS:localhost' \
    -addext 'basicConstraints=critical,CA:FALSE' -addext "extendedKeyUsage=$use" 2>"$lab/keygen.log"
done
python -m cloud --lab "$lab" init
nginx -t -p "$lab/" -c nginx.conf
python -m edge --lab "$lab" serve --proxy-ca "$lab/certs/gateway-cert.pem" &
pids+=("$!")
python -m cloud --lab "$lab" serve &
pids+=("$!")
for service in edge collector; do
  port=8443
  if [[ "$service" == collector ]]; then port=9445; fi
  curl --noproxy '*' --retry 10 --retry-connrefused --retry-delay 1 --max-time 5 \
    --silent --show-error --cacert "$lab/certs/$service-cert.pem" \
    --cert "$lab/certs/gateway-cert.pem" --key "$lab/certs/gateway-key.pem" \
    "https://127.0.0.1:$port/" -o /dev/null
done
nginx -p "$lab/" -c nginx.conf -g 'daemon off;' &
pids+=("$!")
curl --noproxy '*' --retry 10 --retry-connrefused --retry-delay 1 --max-time 5 \
  --silent --fail --show-error --cacert "$lab/certs/web-cert.pem" \
  "https://127.0.0.1:8444/login" -o /dev/null
PYTHONPATH=. python tests/cloud_https.py "$lab"

# Read the events just exported by the isolated Nginx lab through the separate panel.
openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
  -keyout "$lab/certs/panel-key.pem" -out "$lab/certs/panel-cert.pem" \
  -subj '/CN=panel' -addext 'subjectAltName=IP:127.0.0.2' \
  -addext 'basicConstraints=critical,CA:FALSE' -addext 'extendedKeyUsage=serverAuth' 2>"$lab/panel.log"
python -c 'from cloud.panel import PanelStore; import sys; PanelStore(sys.argv[1])' \
  "$lab/runtime/panel/identity.sqlite3"
python -m cloud.panel --lab "$lab" serve --shadow &
pids+=("$!")
curl --noproxy '*' --retry 10 --retry-connrefused --retry-delay 1 --max-time 5 \
  --silent --fail --show-error --cacert "$lab/certs/panel-cert.pem" \
  "https://127.0.0.2:9446/login" -o /dev/null
PYTHONPATH=. python tests/panel_https.py "$lab"
