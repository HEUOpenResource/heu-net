#!/bin/sh
set -eu

# Remember the bridge address before TopSAP changes the container's routes.
gateway=$(ip -4 route show default | awk 'NR == 1 {print $3}')
case "$gateway" in ""|*[!0-9.]*) exit 1 ;; esac
cp /opt/heu/tinyproxy.conf /tmp/proxy.conf
printf '\nAllow %s\n' "$gateway" >> /tmp/proxy.conf

./sv_websrv >/dev/null 2>&1 &
service_pid=$!
sleep 1
kill -0 "$service_pid"
touch /tmp/ready
# The launcher owns the only writer. If it dies, EOF also ends the session.
cat >/dev/null
if ip link show tun0 >/dev/null 2>&1; then
    timeout 5 ./topvpn logout >/dev/null 2>&1 || true
fi
