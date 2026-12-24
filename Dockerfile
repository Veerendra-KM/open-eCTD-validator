# CLI-focused container image for the offline eCTD inspection toolkit.
# The desktop UI remains available in normal Python installations; this image
# provides a reproducible headless CLI runtime.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    QT_QPA_PLATFORM=offscreen

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       libdbus-1-3 \
       libegl1 \
       libfontconfig1 \
       libgl1 \
       libglib2.0-0 \
       libx11-xcb1 \
       libxcb-cursor0 \
       libxcb-icccm4 \
       libxcb-keysyms1 \
       libxcb-randr0 \
       libxcb-render-util0 \
       libxcb-shape0 \
       libxcb-xfixes0 \
       libxcb-xinerama0 \
       libxcb-xkb1 \
       libxkbcommon0 \
       libxkbcommon-x11-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/open-ectd-validator

COPY pyproject.toml README.md setup.py ./
COPY src/ ./src/
COPY profiles/ ./profiles/

RUN python -m pip install --no-cache-dir . \
    && open-ectd-validator-cli --help >/dev/null

LABEL org.opencontainers.image.title="Open eCTD Validator" \
      org.opencontainers.image.description="Offline-first, profile-driven eCTD inspection CLI" \
      org.opencontainers.image.source="https://github.com/Veerendra-KM/open-eCTD-validator" \
      org.opencontainers.image.licenses="MIT"

ENTRYPOINT ["open-ectd-validator-cli"]
CMD ["--help"]
