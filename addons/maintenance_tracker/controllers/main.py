from odoo import http
from odoo.http import request


class MaintenanceTrackerController(http.Controller):

    @http.route('/maintenance/track', type='http', auth='public', website=True, methods=['GET', 'POST'], csrf=True)
    def maintenance_track(self, **kwargs):
        ticket = None
        error_message = None
        track_number = kwargs.get('track_number', '').strip() if kwargs.get('track_number') else None

        if request.httprequest.method == 'POST' and track_number:
            ticket = request.env['maintenance.ticket'].sudo().search(
                [('name', '=', track_number)], limit=1
            )
            if not ticket:
                error_message = "رقم الطلب غير صحيح"
                ticket = None

        return request.render('maintenance_tracker.maintenance_track_page', {
            'ticket': ticket,
            'error_message': error_message,
            'track_number': track_number or '',
        })