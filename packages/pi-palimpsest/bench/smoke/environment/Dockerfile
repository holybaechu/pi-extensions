FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash coreutils curl git ca-certificates python3 \
    && rm -rf /var/lib/apt/lists/*

# 2000 lines of about 105 bytes; every 97th is an ERROR, 20 in all.
RUN for i in $(seq 1 2000); do \
      level=INFO; cache=hit; \
      [ $((i % 97)) -eq 0 ] && level=ERROR; \
      [ $((i % 5)) -eq 0 ] && cache=miss; \
      printf '2026-12-01T%02d:%02d:%02dZ %-5s worker-%02d request %06d handled in %3d ms; queue depth %2d; cache %s\n' \
        $((i / 3600)) $((i / 60 % 60)) $((i % 60)) "$level" $((i % 16)) $((i * 7919 % 1000000)) \
        $((i * 37 % 900 + 5)) $((i % 23)) "$cache"; \
    done > /root/app.log

WORKDIR /root
