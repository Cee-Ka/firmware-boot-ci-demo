FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install --no-install-recommends -y \
        binutils-arm-none-eabi \
        gcc-arm-none-eabi \
        make \
        python3 \
        qemu-system-arm \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
