FROM golang:1.21-alpine AS builder

WORKDIR /app

RUN apk add --no-cache git ca-certificates tzdata

COPY go.mod go.sum ./
RUN go mod download

COPY . .

RUN CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -ldflags="-w -s" -o zeus-iam .

FROM alpine:3.19

WORKDIR /app

RUN apk add --no-cache ca-certificates tzdata

COPY --from=builder /app/zeus-iam /app/zeus-iam
COPY --from=builder /app/config.yaml /app/config.yaml

RUN addgroup -g 1000 zeus && adduser -u 1000 -G zeus -s /bin/sh -D zeus
RUN chown -R zeus:zeus /app

USER zeus

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost:8080/api/v1/health || exit 1

CMD ["/app/zeus-iam"]
