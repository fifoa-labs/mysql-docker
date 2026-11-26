# Preserve the official mysql entrypoint, data layout and initialization behavior.
ARG BASE_IMAGE=mysql:9.7.4-oraclelinux9@sha256:1f2ca53a9e94ff9f1f313099fa7dc7fb2f72e180ca5b2ef83574031e451bbbf1
FROM ${BASE_IMAGE}
USER root
RUN microdnf install -y python3 && microdnf clean all
RUN mkdir -p /backups
ARG REVISION=development
ARG MYSQL_PATCH
LABEL org.opencontainers.image.revision="$REVISION" org.opencontainers.image.version="$MYSQL_PATCH"
LABEL org.opencontainers.image.source="https://github.com/fifoa-labs/mysql-docker"
COPY mysql/insights/ /usr/local/share/insights/
COPY mysql/maintenance/ /usr/local/bin/maintenance/
RUN chmod 0755 /usr/local/bin/maintenance/backup \
    /usr/local/bin/maintenance/backups \
    /usr/local/bin/maintenance/restore \
    /usr/local/bin/maintenance/remove-old-backups \
    /usr/local/bin/maintenance/insights-grant-readonly \
    /usr/local/bin/maintenance/smoke-test \
    && mv /usr/local/bin/maintenance/* /usr/local/bin/ \
    && rmdir /usr/local/bin/maintenance
# Inherited entrypoint and default image user are intentionally unchanged.
