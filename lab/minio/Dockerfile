# Copyright (c) 2026 Code Infinity
# SPDX-License-Identifier: MPL-2.0
#
# MinIO from the pinned official source, byte-for-byte the recipe in the four
# repos' .github/workflows/test.yml ("Build and start MinIO from pinned official
# source"). MinIO stopped publishing images, so CI builds it; the lab does too.
FROM golang:1.24.13-bookworm@sha256:1a6d4452c65dea36aac2e2d606b01b4a029ec90cc1ae53890540ce6173ea77ac AS build
WORKDIR /src
RUN git init . && git remote add origin https://github.com/minio/minio.git && git fetch --depth=1 origin 7aac2a2c5b7c882e68c1ce017d8256be2feea27f && git checkout --detach FETCH_HEAD && test "$(git rev-parse HEAD)" = 7aac2a2c5b7c882e68c1ce017d8256be2feea27f
RUN --mount=type=cache,target=/go/pkg/mod --mount=type=cache,target=/root/.cache/go-build CGO_ENABLED=0 GOMEMLIMIT=1GiB go build -p 2 -trimpath -o /minio .

FROM scratch
COPY --from=build /minio /minio
COPY --from=build /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/ca-certificates.crt
COPY --from=build /src/LICENSE /licenses/minio-LICENSE
EXPOSE 9000
ENTRYPOINT ["/minio"]
CMD ["server", "/data"]
