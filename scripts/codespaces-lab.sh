#!/usr/bin/env bash
# Historical entry point for the private lab bootstrap.
exec bash "$(dirname "$0")/devops/bootstrap.sh" "$@"
