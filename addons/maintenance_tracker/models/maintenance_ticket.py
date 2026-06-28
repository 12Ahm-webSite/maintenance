from odoo import models, fields, api
from odoo.exceptions import ValidationError


class MaintenanceTicket(models.Model):
    _name = 'maintenance.ticket'
    _description = 'Maintenance Ticket'
    _order = 'id desc'

    name = fields.Char(
        string='رقم التتبع',
        required=True,
        copy=False,
        index=True,
        default=lambda self: self._default_name(),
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
        ],
        string='حالة الطلب',
        default='draft',
        required=True,
    )

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'رقم التتبع يجب أن يكون فريداً! هذا الرقم مستخدم بالفعل.'),
    ]

    @api.constrains('expected_date')
    def _check_expected_date(self):
        for rec in self:
            if rec.expected_date:
                min_date = fields.Date.context_today(rec)
                if rec.expected_date < min_date:
                    raise ValidationError('تاريخ التسليم المتوقع يجب أن يكون اليوم أو بعده.')

    @api.model
    def _default_name(self):
        return self.env['ir.sequence'].next_by_code('maintenance.ticket') or 'New'

    @api.model
    def create(self, vals):
        if not vals.get('name') or vals.get('name') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('maintenance.ticket') or 'New'
        return super(MaintenanceTicket, self).create(vals)