FROM odoo:17.0

USER root

RUN mkdir -p /mnt/extra-addons /etc/odoo

COPY addons /mnt/extra-addons
COPY config/odoo.conf /etc/odoo/odoo.conf
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh

RUN chmod +x /usr/local/bin/docker-entrypoint.sh \
    && chown -R odoo:odoo /mnt/extra-addons /etc/odoo /usr/local/bin/docker-entrypoint.sh

USER odoo
ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
CMD ["odoo", "-c", "/etc/odoo/odoo.conf"]
