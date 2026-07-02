import logging
import secrets
import string

from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.http import request

_logger = logging.getLogger(__name__)


class MaintenanceTicket(models.Model):
    _name = 'maintenance.ticket'
    _description = 'Maintenance Ticket'
    _order = 'id desc'

    name = fields.Char(
        string='رقم التتبع الداخلي',
        required=True,
        copy=False,
        index=True,
        default=lambda self: self._default_name(),
    )
    tracking_code = fields.Char(
        string='رمز التتبع العام',
        required=True,
        copy=False,
        index=True,
        readonly=True,
        default=lambda self: self._generate_tracking_code(),
    )
    customer_id = fields.Many2one(
        'res.partner',
        string='العميل',
        domain=[('customer_rank', '>', 0)],
        index=True,
        ondelete='set null',
        tracking=True,
    )
    customer_name = fields.Char(string='اسم العميل', required=True)
    customer_phone = fields.Char(string='رقم الهاتف')
    customer_email = fields.Char(string='البريد الإلكتروني')
    device_name = fields.Char(string='نوع الجهاز', required=True)
    description = fields.Text(string='وصف المشكلة')
    cost = fields.Float(string='تكلفة الصيانة')
    priority = fields.Selection(
        selection=[
            ('low', 'منخفض'),
            ('medium', 'متوسط'),
            ('high', 'عالي'),
        ],
        string='أولوية الطلب',
        default='medium',
        required=True,
    )
    expected_date = fields.Date(string='تاريخ التسليم المتوقع')
    technician_id = fields.Many2one('res.users', string='الفني المسؤول')
    internal_notes = fields.Text(string='ملاحظات داخلية')
    request_origin = fields.Selection(
        selection=[
            ('backend', 'تم الإنشاء من النظام'),
            ('website', 'تم الإنشاء من الموقع'),
        ],
        string='مصدر الطلب',
        default='backend',
        required=True,
    )
    stage = fields.Selection(
        selection=[
            ('draft', 'استلمنا الجهاز'),
            ('under_review', 'تحت الفحص'),
            ('repairing', 'جاري الإصلاح'),
            ('ready', 'جاهز للتسليم'),
            ('delivered', 'تم التسليم'),
            ('suspended', 'معلق'),
            ('rejected', 'مرفوض'),
        ],
        string='حالة الطلب',
        default='draft',
        required=True,
    )
    attachment_ids = fields.Many2many(
        'ir.attachment',
        string='المرفقات',
        help='المرفقات قبل/بعد الصيانة',
    )
    stage_history_ids = fields.One2many(
        'maintenance.ticket.audit',
        'ticket_id',
        string='سجل تغييرات الحالة',
        readonly=True,
    )

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'رقم التتبع الداخلي يجب أن يكون فريداً! هذا الرقم مستخدم بالفعل.'),
        ('tracking_code_uniq', 'unique(tracking_code)', 'رمز التتبع العام يجب أن يكون فريداً!'),
    ]

    @api.onchange('customer_id')
    def _onchange_customer_id(self):
        if self.customer_id:
            self.customer_name = self.customer_id.name or self.customer_name
            self.customer_phone = self.customer_id.phone or self.customer_id.mobile or self.customer_phone
            self.customer_email = self.customer_id.email or self.customer_email

    @api.constrains('expected_date')
    def _check_expected_date(self):
        for rec in self:
            if rec.expected_date:
                min_date = fields.Date.context_today(rec)
                if rec.expected_date < min_date:
                    raise ValidationError('تاريخ التسليم المتوقع يجب أن يكون اليوم أو بعده.')

    @api.model
    def _generate_tracking_code(self):
        """Generate a cryptographically secure random tracking code."""
        alphabet = string.ascii_uppercase + string.digits
        while True:
            random_part = ''.join(secrets.choice(alphabet) for _ in range(8))
            code = 'MT-' + random_part
            # Ensure uniqueness
            existing = self.sudo().search([('tracking_code', '=', code)], limit=1)
            if not existing:
                return code

    @api.model
    def _default_name(self):
        return self.env['ir.sequence'].next_by_code('maintenance.ticket') or 'New'

    def _get_stage_label(self, stage):
        stage_labels = {
            'draft': 'استلمنا الجهاز',
            'under_review': 'تحت الفحص',
            'repairing': 'جاري الإصلاح',
            'ready': 'جاهز للتسليم',
            'delivered': 'تم التسليم',
            'suspended': 'معلق',
            'rejected': 'مرفوض',
        }
        return stage_labels.get(stage, stage or 'غير محدد')

    def _send_stage_change_email(self, new_stage):
        """Send email notification to the customer when a ticket status changes."""
        if not self.customer_email:
            return
        if not new_stage:
            return

        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url', 'http://localhost:8069')
        tracking_url = f"{base_url}/maintenance/track?track_number={self.tracking_code}"
        stage_label = self._get_stage_label(new_stage)
        subject = f"تحديث حالة طلب الصيانة #{self.tracking_code}"
        body_html = f"""
            <div style="font-family:Arial,sans-serif;direction:rtl;text-align:right;">
                <h3>تحديث حالة طلب الصيانة</h3>
                <p>مرحبًا {self.customer_name or 'العميل'}،</p>
                <p>تم تحديث حالة طلب الصيانة رقم <strong>{self.tracking_code}</strong> إلى <strong>{stage_label}</strong>.</p>
                <p>يمكنك متابعة الحالة عبر الرابط التالي:</p>
                <p><a href="{tracking_url}">{tracking_url}</a></p>
                <p>شكرًا لاستخدام خدماتنا.</p>
            </div>
        """

        try:
            mail = self.env['mail.mail'].sudo().create({
                'subject': subject,
                'body_html': body_html,
                'email_to': self.customer_email,
                'email_from': self.env.company.email or 'noreply@example.com',
                'auto_delete': True,
            })
            mail.send()
        except Exception as e:
            _logger.warning("Failed to send maintenance stage email for ticket %s: %s", self.id, e)

    @api.model
    def create(self, vals):
        if not vals.get('name') or vals.get('name') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('maintenance.ticket') or 'New'
        if not vals.get('tracking_code'):
            vals['tracking_code'] = self._generate_tracking_code()
        ticket = super(MaintenanceTicket, self).create(vals)
        # Log creation in audit
        self._log_audit(ticket, 'create', None, None)
        return ticket

    def write(self, vals):
        old_stages = {rec.id: rec.stage for rec in self} if 'stage' in vals else {}
        result = super(MaintenanceTicket, self).write(vals)
        if 'stage' in vals:
            for rec in self:
                self._log_audit(rec, 'status_change', old_stages.get(rec.id), rec.stage)
                if old_stages.get(rec.id) != rec.stage:
                    rec._send_stage_change_email(rec.stage)
        return result

    @api.model
    def _log_audit(self, ticket, action_type, old_value, new_value, user_info=None):
        """Create an audit log entry."""
        if not user_info:
            try:
                if request:
                    user_info = request.httprequest.remote_addr if request.httprequest else None
            except Exception:
                user_info = None
        audit_vals = {
            'ticket_id': ticket.id,
            'action_type': action_type,
            'old_value': old_value,
            'new_value': new_value,
            'user_info': user_info or 'system',
        }
        try:
            self.env['maintenance.ticket.audit'].sudo().create(audit_vals)
        except Exception as e:
            _logger.warning("Failed to create audit log: %s", e)


class MaintenanceTicketAudit(models.Model):
    _name = 'maintenance.ticket.audit'
    _description = 'Maintenance Ticket Audit Log'
    _order = 'create_date desc'
    _rec_name = 'ticket_id'

    ticket_id = fields.Many2one(
        'maintenance.ticket',
        string='طلب الصيانة',
        required=False,
        ondelete='cascade',
        index=True,
    )
    action_type = fields.Selection(
        selection=[
            ('create', 'إنشاء'),
            ('status_change', 'تغيير حالة'),
            ('search', 'بحث'),
            ('update', 'تحديث'),
        ],
        string='نوع العملية',
        required=True,
    )
    old_value = fields.Char(string='القيمة القديمة')
    new_value = fields.Char(string='القيمة الجديدة')
    user_info = fields.Char(string='مصدر العملية', help='عنوان IP أو اسم المستخدم')
    create_date = fields.Datetime(
        string='تاريخ العملية',
        default=lambda self: fields.Datetime.now(),
        readonly=True,
    )