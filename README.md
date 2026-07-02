# Maintenance Tracker - Odoo 17

موديول `maintenance_tracker` هو MVP لتتبع طلبات الصيانة على Odoo 17 مع دعم واجهة Backend وإمكانية تتبع الحالة من صفحة Website عامة.

## نظرة عامة

الموديول يوفر:
- نموذج إدارة طلبات الصيانة (`maintenance.ticket`)
- صفحة تتبع عامة للعميل عبر رقم التتبع
- واجهة Backend لإدارة الطلبات والحالات
- تصميم Frontend محسّن باستخدام Bootstrap

## الميزات الحالية

- رقم تتبع فريد لكل طلب
- بيانات العميل الأساسية
- نوع الجهاز ووصف المشكلة
- حالة الطلب مع مراحل منطقية
- واجهة بحث ومتابعة للجمهور العام
- تجربة ويب عامة جديدة مع:
  - توجيه الصفحة الرئيسية حسب حالة المستخدم
  - صفحة تسجيل دخول موحدة باستخدام مصادقة Odoo
  - صفحة تواصل معنا
  - زر تسجيل الخروج وسير عمل واضح للزوار
- بيانات تجريبية جاهزة لبدء الاختبار فورًا
- تحسينات على الأمان وسجل التدقيق للحركات
- إشعارات بريدية عند تغيير حالة الطلب للعميل

## بنية المشروع

- `addons/maintenance_tracker/models/maintenance_ticket.py` - نموذج بيانات طلب الصيانة.
- `addons/maintenance_tracker/controllers/main.py` - صفحة التتبع العامة.
- `addons/maintenance_tracker/views/backend_views.xml` - واجهة إدارة الطلبات داخل Odoo.
- `addons/maintenance_tracker/views/frontend_templates.xml` - واجهة التتبع العامة.
- `addons/maintenance_tracker/__manifest__.py` - تعريف الموديول واعتماده.
- `addons/maintenance_tracker/security/ir.model.access.csv` - صلاحيات الوصول.
- `addons/maintenance_tracker/docs/` - وثائق وتخطيط تطوير.

## تشغيل المشروع

### المتطلبات

- Odoo 17
- Docker و Docker Compose

### خطوات التشغيل

1. انتقل إلى مجلد المشروع:
   ```powershell
   cd C:\Users\PC\Desktop\odooL\maintenance
   ```
2. شغل الحاويات:
   ```powershell
   docker-compose up -d
   ```
3. انتظر حتى يتم تشغيل Odoo ثم افتح المتصفح على:
   ```text
   http://localhost:8069
   ```
4. فعل الموديول من داخل Odoo عبر Apps بعد تحديث التطبيقات.

## تطوير الموديول

يمكنك تعديل الملفات في `addons/maintenance_tracker/` ثم إعادة تشغيل الحاوية أو تحديث الموديول داخل Odoo.

## خطة التطوير المستقبلية

تمت إضافة وثائق خطة التطوير في:
- `addons/maintenance_tracker/docs/solution_architecture_and_roadmap.md`
- `addons/maintenance_tracker/docs/technical_implementation_plan.md`

## Git

يشمل المشروع ملف `.gitignore` للحفاظ على ملفات البيئة المحلية والسجلات خارج المستودع.

## ملاحظات

هذا المشروع مهيأ كنقطة بداية قوية لتطوير نظام صيانة أوسع باستخدام Odoo، ويمكن توسيعه لاحقًا ليتضمن:
- ربط بـ `res.partner` و CRM
- تكامل مع `account.invoicing`
- رفع صور قبل وبعد الصيانة
- إشعارات بريد و WhatsApp
- لوحة تحكم وتحليلات إدارية
- تحسينات إضافية على تجربة المستخدم العامة مثل القوالب المتقدمة والانتقالات البصرية
