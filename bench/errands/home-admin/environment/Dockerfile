FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash coreutils curl git ca-certificates python3 \
    && rm -rf /var/lib/apt/lists/*

# Downloads, mail, a lease, bank exports, router and disk logs and notes, all from seed.py's fixed text and
# seeded generator.
COPY seed.py /tmp/seed.py
RUN python3 /tmp/seed.py /root && rm /tmp/seed.py

WORKDIR /root
