FROM debian:bookworm-slim

WORKDIR /app

RUN apt-get update && \
    apt-get install -y \
    ca-certificates \
    tor \
    && apt-get clean && \
    rm -rf /var/lib/apt/lists/*

COPY services/griffin_gateway/release/griffin-gateway /app/griffin-gateway

RUN chmod +x /app/griffin-gateway

RUN mkdir -p logs

ENV RUST_LOG=info

RUN echo "SocksPort 9050" >> /etc/tor/torrc && \
    echo "ControlPort 9051" >> /etc/tor/torrc && \
    echo "CookieAuthentication 1" >> /etc/tor/torrc

EXPOSE 3000

CMD ["sh", "-c", "service tor start && sleep 5 && ./griffin-gateway --port 3000 --ip 0.0.0.0"]
