FROM mcr.microsoft.com/devcontainers/python:1-3.11-bookworm

USER root
# The lab uses Python and Docker. Disable the unused Yarn APT repository so its
# key rotation cannot prevent the Docker feature from installing signed packages.
RUN for source in /etc/apt/sources.list.d/yarn.*; do rm -f "$source"; done
