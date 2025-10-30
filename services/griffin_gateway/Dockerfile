FROM rust:nightly-slim as builder

WORKDIR /app

RUN apt-get update && \
    apt-get install -y \
    pkg-config \
    libssl-dev \
    && apt-get clean && \
    rm -rf /var/lib/apt/lists/*

COPY . .

WORKDIR /app/services/griffin_gateway

RUN cargo build --release --bin griffin-gateway

FROM debian:bookworm-slim

WORKDIR /app

RUN apt-get update && \
    apt-get install -y \
    ca-certificates \
    libssl3 \
    tor \
    && apt-get clean && \
    rm -rf /var/lib/apt/lists/*

COPY --from=builder /app/services/griffin_gateway/target/release/griffin-gateway /app/griffin-gateway

RUN mkdir -p logs

ENV RUST_LOG=info

RUN echo "SocksPort 9050" >> /etc/tor/torrc && \
    echo "ControlPort 9051" >> /etc/tor/torrc && \
    echo "CookieAuthentication 1" >> /etc/tor/torrc

EXPOSE 8080

CMD ["sh", "-c", "service tor start && sleep 5 && ./griffin-gateway"]
