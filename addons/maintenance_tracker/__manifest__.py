{
    'name': 'Maintenance Tracker',
    'version': '17.0.1.0.0',
    'category': 'Services/Maintenance',
    'summary': 'منصة تتبع طلبات الصيانة عبر الموقع',
    'description': """
Maintenance Tracker
====================
موديول لإدارة طلبات الصيانة من الخلفية، مع صفحة عامة على الموقع
تتيح للعملاء تتبع حالة طلباتهم باستخدام رقم التتبع.
""",
    'author': 'Your Company',
    'website': 'https://www.example.com',
    'depends': ['base', 'mail', 'website'],
    'data': [
        'security/ir.model.access.csv',
        'data/maintenance_sequence.xml',
        # Demo Data
        'data/maintenance_demo_data.xml',
        'views/backend_views.xml',
        'views/frontend_templates.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}