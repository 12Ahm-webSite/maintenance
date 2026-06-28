from odoo import http, fields
from odoo.http import request


class MaintenanceTrackerController(http.Controller):

    @http.route('/maintenance/track', type='http', auth='public', website=True, methods=['GET', 'POST'], csrf=True)
    def maintenance_track(self, **kwargs):
        ticket = None
        error_message = None
        track_number = kwargs.get('track_number', '').strip() if kwargs.get('track_number') else None

        if track_number:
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

    @http.route('/maintenance/request', type='http', auth='public', website=True, methods=['GET', 'POST'], csrf=True)
    def maintenance_request(self, **kwargs):
        error_message = None
        success_message = None
        ticket = None
        values = {
            'customer_name': kwargs.get('customer_name', ''),
            'customer_phone': kwargs.get('customer_phone', ''),
            'customer_email': kwargs.get('customer_email', ''),
            'device_name': kwargs.get('device_name', ''),
            'description': kwargs.get('description', ''),
            'cost': kwargs.get('cost', ''),
        }

        if request.httprequest.method == 'POST':
            name = (kwargs.get('customer_name') or '').strip()
            phone = (kwargs.get('customer_phone') or '').strip()
            email = (kwargs.get('customer_email') or '').strip()
            device_name = (kwargs.get('device_name') or '').strip()
            description = (kwargs.get('description') or '').strip()
            cost = (kwargs.get('cost') or '').strip()
            expected_date = (kwargs.get('expected_date') or '').strip()

            if not name or not phone or not device_name or not description:
                error_message = 'يرجى ملء جميع الحقول الإلزامية.'
            else:
                if expected_date:
                    try:
                        expected_date_val = fields.Date.from_string(expected_date)
                    except Exception:
                        error_message = 'يرجى إدخال تاريخ صالح.'
                        expected_date_val = False
                    else:
                        if expected_date_val < fields.Date.context_today(request.env['maintenance.ticket']):
                            error_message = 'تاريخ التسليم المتوقع يجب أن يكون اليوم أو بعده.'
                else:
                    expected_date_val = False

                if not error_message:
                    try:
                        cost_value = float(cost) if cost else 0.0
                    except ValueError:
                        cost_value = 0.0

                    vals = {
                        'customer_name': name,
                        'customer_phone': phone,
                        'customer_email': email,
                        'device_name': device_name,
                        'description': description,
                        'cost': cost_value,
                        'expected_date': expected_date_val,
                        'request_origin': 'website',
                    }
                    ticket = request.env['maintenance.ticket'].sudo().create(vals)
                    success_message = 'تم إنشاء الطلب بنجاح. رقم التتبع: %s' % ticket.name
                    values = {
                        'customer_name': '',
                        'customer_phone': '',
                        'customer_email': '',
                        'device_name': '',
                        'description': '',
                        'cost': '',
                        'expected_date': '',
                    }

        status_labels = {
            'draft': 'استلمنا الجهاز',
            'under_review': 'تحت الفحص',
            'repairing': 'جاري الإصلاح',
            'ready': 'جاهز للتسليم',
            'delivered': 'تم التسليم',
        }
        ticket_status = status_labels.get(ticket.stage) if ticket else None

        return request.render('maintenance_tracker.maintenance_request_page', {
            'error_message': error_message,
            'success_message': success_message,
            'ticket': ticket,
            'ticket_status': ticket_status,
            'values': values,
        })