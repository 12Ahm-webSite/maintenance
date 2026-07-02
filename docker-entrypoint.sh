#!/bin/bash
set -e

if [ ! -f "/etc/odoo/odoo.conf" ]; then
    echo "Missing /etc/odoo/odoo.conf"
    exit 1
fi

exec "$@"
