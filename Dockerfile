FROM ghcr.io/prefix-dev/pixi:0.54.1

RUN apt-get update && \
    apt-get install -y \
    libpq-dev \
    build-essential \
    libxml2-dev \
    libxslt1-dev \
    zlib1g-dev

WORKDIR /app
COPY pixi.toml pixi.lock ./
RUN pixi install -e prod
COPY .env .env

COPY ./app ./app

EXPOSE 8080
CMD ["pixi", "r", "-e", "prod", "serve"]
