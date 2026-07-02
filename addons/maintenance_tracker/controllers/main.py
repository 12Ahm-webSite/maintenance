import logging
import random
import time

from odoo import http, fields
from odoo.http import request

_logger = logging.getLogger(__name__)

# === Security constants ===
RATE_LIMIT_MAX_REQUESTS = 10       # Max requests per window
RATE_LIMIT_WINDOW_SECONDS = 60     # Time window in seconds
MAX_FAILED_ATTEMPTS = 3             # Failed attempts before CAPTCHA
MAX_FAILED_ATTEMPTS_BEFORE_BLOCK = 6  # Failed attempts before temporary block
BLOCK_DURATION_SECONDS = 300       # Block duration (5 minutes)

STAGE_LABELS = {
    'draft': 'استلمنا الجهاز',
    'under_review': 'تحت الفحص',
    'repairing': 'جاري الإصلاح',
    'ready': 'جاهز للتسليم',
    'delivered': 'تم التسليم',
    'suspended': 'معلق',
    'rejected': 'مرفوض',
}

STAGE_DETAILS = {
    'draft': {
        'label': STAGE_LABELS['draft'],
        'description': 'تم تسجيل طلبك واستلام الجهاز لدى فريق الصيانة.',
        'icon': 'fa fa-box',
        'badge_class': 'status-draft',
    },
    'under_review': {
        'label': STAGE_LABELS['under_review'],
        'description': 'الفريق يفحص الجهاز حالياً لتحديد سبب المشكلة.',
        'icon': 'fa fa-search',
        'badge_class': 'status-review',
    },
    'repairing': {
        'label': STAGE_LABELS['repairing'],
        'description': 'بدأ الفني العمل على الإصلاح ومتابعة القطع المطلوبة.',
        'icon': 'fa fa-cogs',
        'badge_class': 'status-repairing',
    },
    'ready': {
        'label': STAGE_LABELS['ready'],
        'description': 'جهازك جاهز للاستلام. يمكنك التواصل معنا لتأكيد الموعد.',
        'icon': 'fa fa-box-open',
        'badge_class': 'status-ready',
    },
    'delivered': {
        'label': STAGE_LABELS['delivered'],
        'description': 'تم تسليم الجهاز وإغلاق طلب الصيانة.',
        'icon': 'fa fa-check-circle',
        'badge_class': 'status-delivered',
    },
    'suspended': {
        'label': STAGE_LABELS['suspended'],
        'description': 'الطلب متوقف مؤقتاً بانتظار معلومة أو موافقة إضافية.',
        'icon': 'fa fa-pause-circle',
        'badge_class': 'status-suspended',
    },
    'rejected': {
        'label': STAGE_LABELS['rejected'],
        'description': 'تم رفض الطلب أو تعذر إكمال الصيانة حسب تقييم الفريق.',
        'icon': 'fa fa-times-circle',
        'badge_class': 'status-rejected',
    },
}

TRACKING_STAGES = ['draft', 'under_review', 'repairing', 'ready', 'delivered']


class MaintenanceTrackerController(http.Controller):

    # =====================================================================
    # Helper methods
    # =====================================================================

    def _get_client_ip(self):
        """Extract the real client IP from request headers."""
        forwarded = request.httprequest.headers.get('X-Forwarded-For')
        if forwarded:
            return forwarded.split(',')[0].strip()
        return request.httprequest.remote_addr or 'unknown'

    def _get_session_key(self):
        """Rate limiting key: combination of session and IP."""
        ip = self._get_client_ip()
        session_id = request.session.sid or 'anonymous'
        return f'{ip}:{session_id}'

    def _check_rate_limit(self):
        """Check if the current session/IP has exceeded the rate limit.
        Returns (is_blocked: bool, error_msg: str | None).
        """
        now = time.time()
        key = self._get_session_key()
        session = request.session

        # Retrieve stored data
        rate_data = session.get('maintenance_rate_data', {})
        window_start = rate_data.get('window_start', now)
        request_count = rate_data.get('request_count', 0)

        # Reset window if expired
        if now - window_start > RATE_LIMIT_WINDOW_SECONDS:
            window_start = now
            request_count = 0

        request_count += 1

        # Store updated data
        session['maintenance_rate_data'] = {
            'window_start': window_start,
            'request_count': request_count,
        }

        if request_count > RATE_LIMIT_MAX_REQUESTS:
            retry_after = int(RATE_LIMIT_WINDOW_SECONDS - (now - window_start))
            _logger.warning(
                "Rate limit exceeded for %s: %d requests in window",
                key, request_count
            )
            return (
                True,
                f'لقد تجاوزت الحد المسموح من المحاولات. الرجاء الانتظار {retry_after} ثانية.'
            )

        return (False, None)

    def _check_attempt_limit(self):
        """Check failed-attempt limits. Returns (is_blocked: bool, needs_captcha: bool, error_msg: str | None)."""
        now = time.time()
        session = request.session

        attempt_data = session.get('maintenance_attempt_data', {})
        failed_count = attempt_data.get('failed_count', 0)
        block_until = attempt_data.get('block_until', 0)

        # Check if currently blocked
        if block_until > now:
            remaining_seconds = int(block_until - now)
            return (
                True,
                False,
                f'تم حظر المحاولات مؤقتاً. الرجاء الانتظار {remaining_seconds} ثانية.'
            )

        # Clear expired block
        if block_until and block_until <= now:
            session['maintenance_attempt_data'] = {}
            failed_count = 0

        needs_captcha = failed_count >= MAX_FAILED_ATTEMPTS

        return (False, needs_captcha, None)

    def _record_failed_attempt(self):
        """Increment failed attempt counter."""
        session = request.session
        attempt_data = session.get('maintenance_attempt_data', {})
        failed_count = attempt_data.get('failed_count', 0) + 1

        if failed_count >= MAX_FAILED_ATTEMPTS_BEFORE_BLOCK:
            attempt_data['block_until'] = time.time() + BLOCK_DURATION_SECONDS
            _logger.warning(
                "Client %s blocked for %d seconds after %d failed attempts",
                self._get_client_ip(), BLOCK_DURATION_SECONDS, failed_count
            )

        attempt_data['failed_count'] = failed_count
        session['maintenance_attempt_data'] = attempt_data

    def _reset_attempt_counter(self):
        """Reset failed attempt counter on successful search."""
        request.session['maintenance_attempt_data'] = {}

    def _generate_captcha(self):
        """Generate a simple math CAPTCHA challenge.
        Returns (question: str, session_answer_key: str).
        """
        a = random.randint(3, 15)
        b = random.randint(1, 10)
        op = random.choice(['+', '-'])

        if op == '+':
            answer = a + b
            question = f'{a} + {b} = ؟'
        else:
            # Ensure non-negative result
            if a < b:
                a, b = b, a
            answer = a - b
            question = f'{a} - {b} = ؟'

        session_key = f'maintenance_captcha_{request.session.sid}'
        request.session[session_key] = answer
        return question, session_key

    def _verify_captcha(self, session_key, user_answer):
        """Verify the user's CAPTCHA answer."""
        if not session_key or user_answer is None:
            return False
        session_key = str(session_key)
        correct_answer = request.session.pop(session_key, None)
        if correct_answer is None:
            return False
        try:
            return int(user_answer) == correct_answer
        except (ValueError, TypeError):
            return False

    def _log_audit_search(self, ticket_id, tracking_code, success):
        """Log a search attempt in the audit log."""
        try:
            ip = self._get_client_ip()
            audit_vals = {
                'ticket_id': ticket_id if ticket_id else None,
                'action_type': 'search',
                'old_value': tracking_code,
                'new_value': 'نجاح' if success else 'فشل',
                'user_info': f'IP: {ip}',
            }
            request.env['maintenance.ticket.audit'].sudo().create(audit_vals)
        except Exception as e:
            _logger.warning("Failed to log audit search: %s", e)

    def _is_admin_user(self):
        """Return True when the current user is an admin-like user."""
        user = request.env.user
        if not user:
            return False
        try:
            return user._is_admin()
        except Exception:
            return user.has_group('base.group_system') or user.has_group('base.group_erp_manager')

    def _home_redirect(self):
        """Redirect an authenticated user to the proper landing page."""
        if request.session.uid:
            return '/web' if self._is_admin_user() else '/maintenance/track'
        return '/login'

    def _get_user_context(self):
        return {
            'is_logged_in': bool(request.session.uid),
            'current_user_name': request.env.user.name if request.session.uid else '',
        }

    def _get_tracking_context(self, ticket, stage_history):
        """Prepare display-only tracking data for the public customer page."""
        if not ticket:
            return {}

        current_stage = ticket.stage or 'draft'
        current_index = (
            TRACKING_STAGES.index(current_stage)
            if current_stage in TRACKING_STAGES
            else -1
        )
        last_change = stage_history[:1] if stage_history else None
        last_update = last_change.create_date if last_change else ticket.write_date
        website = getattr(request, 'website', None)
        company = website.company_id if website else request.env.company
        support_phone = company.phone or company.mobile or ''

        status_steps = []
        for index, stage_key in enumerate(TRACKING_STAGES):
            meta = STAGE_DETAILS[stage_key]
            if current_stage not in TRACKING_STAGES:
                step_state = 'muted'
            elif index < current_index:
                step_state = 'done'
            elif index == current_index:
                step_state = 'current'
            else:
                step_state = 'pending'

            status_steps.append({
                'key': stage_key,
                'label': meta['label'],
                'icon': meta['icon'],
                'state': step_state,
            })

        return {
            'current_status': STAGE_DETAILS.get(current_stage, STAGE_DETAILS['draft']),
            'status_steps': status_steps,
            'is_exception_stage': current_stage not in TRACKING_STAGES,
            'last_update': last_update,
            'support_phone': support_phone,
            'support_phone_link': ''.join(ch for ch in support_phone if ch.isdigit() or ch == '00967770923337'),
            'support_whatsapp_link': ''.join(ch for ch in support_phone if ch.isdigit()),
        }

    # =====================================================================
    # Public auth and routing
    # =====================================================================

    @http.route('/', type='http', auth='public', website=True, methods=['GET'])
    def maintenance_home(self, **kwargs):
        return request.redirect(self._home_redirect())

    @http.route('/login', type='http', auth='public', website=True, methods=['GET', 'POST'], csrf=True)
    def maintenance_login(self, **kwargs):
        error_message = None
        if request.session.uid:
            return request.redirect(self._home_redirect())

        if request.httprequest.method == 'POST':
            login = (kwargs.get('login') or '').strip()
            password = kwargs.get('password') or ''
            db_name = kwargs.get('db') or request.session.db or request.env.cr.dbname
            if login and password:
                try:
                    uid = request.session.authenticate(db_name, login, password)
                except Exception:
                    error_message = 'اسم المستخدم أو كلمة المرور غير صحيحة.'
                else:
                    if uid:
                        return request.redirect('/web' if self._is_admin_user() else '/maintenance/track')
            else:
                error_message = 'يرجى إدخال اسم المستخدم وكلمة المرور.'

        return request.render('maintenance_tracker.login_page', {
            'error_message': error_message,
            **self._get_user_context(),
        })

    @http.route('/logout', type='http', auth='public', website=True, methods=['GET'])
    def maintenance_logout(self, **kwargs):
        request.session.logout(keep_db=True)
        return request.redirect('/login')

    @http.route('/contactus', type='http', auth='public', website=True, methods=['GET', 'POST'], csrf=True)
    def maintenance_contactus(self, **kwargs):
        error_message = None
        success_message = None
        values = {
            'name': kwargs.get('name', ''),
            'email': kwargs.get('email', ''),
            'phone': kwargs.get('phone', ''),
            'message': kwargs.get('message', ''),
        }

        if request.httprequest.method == 'POST':
            name = (kwargs.get('name') or '').strip()
            email = (kwargs.get('email') or '').strip()
            phone = (kwargs.get('phone') or '').strip()
            message = (kwargs.get('message') or '').strip()
            if not name or not email or not message:
                error_message = 'يرجى تعبئة الاسم والبريد والرسالة.'
            else:
                success_message = 'تم استلام رسالتك بنجاح. سنعود إليك قريباً.'
                values = {'name': '', 'email': '', 'phone': '', 'message': ''}

        return request.render('maintenance_tracker.contactus_page', {
            'error_message': error_message,
            'success_message': success_message,
            'values': values,
            **self._get_user_context(),
        })

    # =====================================================================
    # Route: Track maintenance ticket
    # =====================================================================

    @http.route('/maintenance/track', type='http', auth='public', website=True, methods=['GET', 'POST'], csrf=True)
    def maintenance_track(self, **kwargs):
        ticket = None
        error_message = None
        track_number = kwargs.get('track_number', '').strip() if kwargs.get('track_number') else None
        captcha_question = None
        captcha_session_key = None
        needs_captcha = False

        # --- Rate limiting check ---
        is_rate_blocked, rate_error = self._check_rate_limit()
        if is_rate_blocked:
            return request.render('maintenance_tracker.maintenance_track_page', {
                'ticket': None,
                'error_message': rate_error,
                'track_number': track_number or '',
                'captcha_question': None,
                'captcha_session_key': None,
                'needs_captcha': False,
            })

        # --- Attempt limit check ---
        is_attempt_blocked, needs_captcha, attempt_error = self._check_attempt_limit()
        if is_attempt_blocked:
            return request.render('maintenance_tracker.maintenance_track_page', {
                'ticket': None,
                'error_message': attempt_error,
                'track_number': track_number or '',
                'captcha_question': None,
                'captcha_session_key': None,
                'needs_captcha': False,
            })

        if request.httprequest.method == 'POST' and track_number:
            # If CAPTCHA is required, verify it
            if needs_captcha:
                captcha_session_key = kwargs.get('captcha_session_key', '')
                user_captcha = kwargs.get('captcha_answer', '').strip()
                if not self._verify_captcha(captcha_session_key, user_captcha):
                    self._record_failed_attempt()
                    error_message = 'إجابة التحقق غير صحيحة. يرجى المحاولة مرة أخرى.'
                    # Generate new CAPTCHA
                    captcha_question, captcha_session_key = self._generate_captcha()
                    return request.render('maintenance_tracker.maintenance_track_page', {
                        'ticket': None,
                        'error_message': error_message,
                        'track_number': track_number,
                        'captcha_question': captcha_question,
                        'captcha_session_key': captcha_session_key,
                        'needs_captcha': True,
                    })

            # Search by tracking_code (not sequential name)
            ticket = request.env['maintenance.ticket'].sudo().search(
                [('tracking_code', '=', track_number)], limit=1
            )

            if ticket:
                self._reset_attempt_counter()
                self._log_audit_search(ticket.id, track_number, success=True)
                error_message = None
            else:
                self._record_failed_attempt()
                self._log_audit_search(None, track_number, success=False)
                error_message = 'رمز التتبع غير صحيح. يرجى التحقق من الرقم والمحاولة مرة أخرى.'

        # Generate CAPTCHA if needed (for GET or after failed search)
        if needs_captcha or (request.httprequest.method == 'POST' and not ticket and error_message):
            is_attempt_blocked, needs_captcha, attempt_error = self._check_attempt_limit()
            if is_attempt_blocked:
                return request.render('maintenance_tracker.maintenance_track_page', {
                    'ticket': None,
                    'error_message': attempt_error,
                    'track_number': track_number or '',
                    'captcha_question': None,
                    'captcha_session_key': None,
                    'needs_captcha': False,
                })
            if needs_captcha and not captcha_question:
                captcha_question, captcha_session_key = self._generate_captcha()

        # Load stage history for display
        stage_history = []
        tracking_context = {}
        if ticket:
            stage_history = ticket.stage_history_ids.sudo().filtered(
                lambda h: h.action_type == 'status_change'
            )
            tracking_context = self._get_tracking_context(ticket, stage_history)

        return request.render('maintenance_tracker.maintenance_track_page', {
            'ticket': ticket,
            'error_message': error_message,
            'track_number': track_number or '',
            'captcha_question': captcha_question,
            'captcha_session_key': captcha_session_key,
            'needs_captcha': needs_captcha,
            'stage_history': stage_history,
            **tracking_context,
        })

    # =====================================================================
    # Route: Submit maintenance request
    # =====================================================================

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
                    success_message = 'تم إنشاء الطلب بنجاح. رمز التتبع: %s' % ticket.tracking_code
                    values = {
                        'customer_name': '',
                        'customer_phone': '',
                        'customer_email': '',
                        'device_name': '',
                        'description': '',
                        'cost': '',
                        'expected_date': '',
                    }

        ticket_status = STAGE_LABELS.get(ticket.stage) if ticket else None

        return request.render('maintenance_tracker.maintenance_request_page', {
            'error_message': error_message,
            'success_message': success_message,
            'ticket': ticket,
            'ticket_status': ticket_status,
            'values': values,
        })
