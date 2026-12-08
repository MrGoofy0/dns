#!/usr/bin/env bash
set -e
sudo systemctl start custom-dns
sudo systemctl status custom-dns --no-pager
