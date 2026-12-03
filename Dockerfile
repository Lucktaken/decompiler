FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    binutils ca-certificates curl fontconfig gcc libc6-dev libncurses-dev libsqlite3-dev \
    make python3 python3-venv unzip xz-utils \
    && rm -rf /var/lib/apt/lists/*

# These are the Linux x86-64 tool artifacts used for the Voyager run.
RUN set -eux; mkdir -p /opt/toolchain/retdec; cd /tmp; \
    curl -fsSL --retry 3 'https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.2_build/ghidra_12.2_PUBLIC_20261016.zip' -o ghidra.zip; \
    curl -fsSL --retry 3 'https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.1%2B8/OpenJDK25U-jdk_x64_linux_hotspot_25.0.1_8.tar.gz' -o jdk.tar.gz; \
    curl -fsSL --retry 3 'https://github.com/avast/retdec/releases/download/v5.0/RetDec-v5.0-Linux-Release.tar.xz' -o retdec.tar.xz; \
    echo '2c2cd776db3c1f6a097ba418922378ac3649cadd5e844a6f5f088ae628a7be67  ghidra.zip' | sha256sum -c -; \
    echo '8daf77d1aacffe38c9889689bc224a13557de77559d9a5bb91991e6a298baa0d  jdk.tar.gz' | sha256sum -c -; \
    echo 'e5a7dd82987ff52b8c714892277d0b1d0190ab778c03036d01eb69c7658ab1a5  retdec.tar.xz' | sha256sum -c -; \
    unzip -q ghidra.zip -d /opt/toolchain; \
    tar -xzf jdk.tar.gz -C /opt/toolchain; \
    tar -xJf retdec.tar.xz -C /opt/toolchain/retdec; \
    rm ghidra.zip jdk.tar.gz retdec.tar.xz

ENV JAVA_HOME=/opt/toolchain/jdk-25.0.1+8 \
    GHIDRA_HOME=/opt/toolchain/ghidra_12.2_PUBLIC \
    RETDEC_HOME=/opt/toolchain/retdec \
    PATH=/opt/si670/bin:/opt/toolchain/jdk-25.0.1+8/bin:$PATH

COPY requirements.txt /tmp/requirements.txt
RUN python3 -m venv /opt/si670 && pip install --no-cache-dir -r /tmp/requirements.txt \
    && useradd --create-home --uid 1000 research
USER research
WORKDIR /work
CMD ["make", "results"]
