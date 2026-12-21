FROM debian:bookworm-slim AS payload
# TopSAP bundles a Makeself archive. Extract only its CLI, without running
# the desktop installer, changing crontab or importing certificates.
COPY cli.deb /tmp/client.deb
RUN echo "23ce7da1529aee7dd518866fceed21d1b617185836ee3c5de461ec9d7ed8fb21  /tmp/client.deb" | sha256sum -c - && \
    dpkg-deb -x /tmp/client.deb /tmp/vendor && \
    sh /tmp/vendor/opt/TopSAP/*.bin --noexec --target /tmp/unpacked && \
    cd /tmp/unpacked/common && mkdir /client && \
    cp topvpn sv_websrv libvpn_client.so version /client/ && chmod 755 /client/*

FROM debian:bookworm-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    iproute2 iptables net-tools procps psmisc ca-certificates sudo expect tinyproxy-bin curl && \
    apt-get clean && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/TopSAP
COPY --from=payload /client/ ./
ENV LANG=C.UTF-8
COPY login.exp start.sh tinyproxy.conf hosts.allow /opt/heu/
CMD ["sh", "/opt/heu/start.sh"]
