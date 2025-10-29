FROM rust:1.75-slim as builder

WORKDIR /app

RUN apt-get update && \
    apt-get install -y \
    pkg-config \
    libssl-dev \
    && apt-get clean && \
    rm -rf /var/lib/apt/lists/*

COPY Cargo.toml ./

COPY src ./src
COPY examples ./examples
COPY tests ./tests

RUN cargo build --release --bin griffin-gateway

FROM debian:bookworm-slim

WORKDIR /app

RUN apt-get update && \
    apt-get install -y \
    ca-certificates \
    libssl3 \
    && apt-get clean && \
    rm -rf /var/lib/apt/lists/*

COPY --from=builder /app/target/release/griffin-gateway /app/griffin-gateway

RUN mkdir -p logs

ENV RUST_LOG=info

EXPOSE 3000

CMD ["./griffin-gateway"]
