# builds both static binaries on one machine: rust's own linker, no emulation
FROM rust:1.90-slim-bookworm AS b
RUN rustup target add x86_64-unknown-linux-musl aarch64-unknown-linux-musl
WORKDIR /src
COPY Cargo.toml Cargo.lock ./
COPY src ./src
ENV RUSTFLAGS="-C linker=rust-lld -C link-self-contained=yes -C strip=symbols"
RUN cargo build --release --locked --target x86_64-unknown-linux-musl --target aarch64-unknown-linux-musl
FROM scratch
COPY --from=b /src/target/x86_64-unknown-linux-musl/release/rigcore /rigcore-amd64
COPY --from=b /src/target/aarch64-unknown-linux-musl/release/rigcore /rigcore-arm64
