/* ============================================================
   Maintenance Tracker — Frontend JS
   Handles: theme toggle, form validation, loading states,
   entrance animations, alerts auto-dismiss, UX enhancements
   ============================================================ */

(function () {
  'use strict';

  /* -------------------------------------------------------
     1. CONSTANTS
     ------------------------------------------------------- */
  var THEME_KEY = 'maintenance_theme';
  var ALERT_DISMISS_MS = 8000; // auto-hide alerts after 8s

  /* -------------------------------------------------------
     2. THEME MANAGER
     ------------------------------------------------------- */
  var ThemeManager = {
    init: function () {
      var saved = localStorage.getItem(THEME_KEY);
      var prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;

      // Apply theme based on saved preference or system
      if (saved === 'dark' || (!saved && prefersDark)) {
        document.documentElement.classList.add('dark-mode');
      }

      // Listen for system changes (only if no manual preference)
      var self = this;
      window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function (e) {
        if (!localStorage.getItem(THEME_KEY)) {
          document.documentElement.classList.toggle('dark-mode', e.matches);
          self._syncUI();
        }
      });

      // Wait for DOM to init toggle buttons
      if (document.readyState !== 'loading') {
        this._syncUI();
      } else {
        document.addEventListener('DOMContentLoaded', this._syncUI.bind(this));
      }
    },

    toggle: function () {
      var html = document.documentElement;
      var isDark = html.classList.toggle('dark-mode');
      localStorage.setItem(THEME_KEY, isDark ? 'dark' : 'light');
      this._syncUI();
    },

    _syncUI: function () {
      var isDark = document.documentElement.classList.contains('dark-mode');
      var icons = document.querySelectorAll('.theme-toggle-btn i');
      var labels = document.querySelectorAll('.theme-toggle-label');
      var btns = document.querySelectorAll('.theme-toggle-btn');

      icons.forEach(function (el) {
        el.className = isDark ? 'fa fa-sun' : 'fa fa-moon';
      });
      labels.forEach(function (el) {
        el.textContent = isDark ? 'الوضع النهاري' : 'الوضع الليلي';
      });
      btns.forEach(function (btn) {
        btn.style.background = isDark
          ? 'linear-gradient(135deg, #f59e0b, #f97316)'
          : 'linear-gradient(135deg, #4e7df0, #6c5ce7)';
      });
    },
  };

  /* -------------------------------------------------------
     3. FORM ENHANCER
     ------------------------------------------------------- */
  var FormEnhancer = {
    init: function () {
      var forms = document.querySelectorAll('.maintenance-hero form');
      forms.forEach(function (form) {
        FormEnhancer._enhanceForm(form);
      });
    },

    _enhanceForm: function (form) {
      var submitBtn = form.querySelector('button[type="submit"]');
      var inputs = form.querySelectorAll('input, textarea, select');

      // --- Real-time validation feedback on blur ---
      inputs.forEach(function (input) {
        input.addEventListener('blur', function () {
          FormEnhancer._validateField(input);
        });
        input.addEventListener('input', function () {
          if (input.classList.contains('is-invalid')) {
            FormEnhancer._validateField(input);
          }
        });
      });

      // --- Loading state on submit ---
      if (submitBtn) {
        form.addEventListener('submit', function () {
          // Only show loading if form is valid
          if (form.checkValidity()) {
            FormEnhancer._setLoading(submitBtn, true);
          }
        });
      }
    },

    _validateField: function (input) {
      if (!input.hasAttribute('required') && !input.value.trim()) {
        input.classList.remove('is-invalid', 'is-valid');
        return;
      }
      if (input.checkValidity()) {
        input.classList.remove('is-invalid');
        input.classList.add('is-valid');
        // Remove success style after 3s
        setTimeout(function () {
          input.classList.remove('is-valid');
        }, 3000);
      } else {
        input.classList.remove('is-valid');
        input.classList.add('is-invalid');
      }
    },

    _setLoading: function (btn, loading) {
      if (loading) {
        btn.disabled = true;
        var originalHTML = btn.innerHTML;
        btn.setAttribute('data-original-html', originalHTML);
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span> جاري الإرسال…';
      } else {
        btn.disabled = false;
        btn.innerHTML = btn.getAttribute('data-original-html') || btn.innerHTML;
      }
    },
  };

  /* -------------------------------------------------------
     4. ALERT DISMISSER
     ------------------------------------------------------- */
  var AlertDismisser = {
    init: function () {
      var alerts = document.querySelectorAll('.alert-dismissible-custom');
      alerts.forEach(function (alert) {
        AlertDismisser._scheduleDismiss(alert);
      });
    },

    _scheduleDismiss: function (alertEl) {
      // Add close button if not present
      if (!alertEl.querySelector('.btn-close')) {
        var closeBtn = document.createElement('button');
        closeBtn.type = 'button';
        closeBtn.className = 'btn-close';
        closeBtn.setAttribute('aria-label', 'إغلاق');
        closeBtn.addEventListener('click', function () {
          AlertDismisser._fadeOut(alertEl);
        });
        alertEl.appendChild(closeBtn);
        alertEl.classList.add('alert-dismissible');
      }

      // Auto-dismiss after timeout
      setTimeout(function () {
        AlertDismisser._fadeOut(alertEl);
      }, ALERT_DISMISS_MS);
    },

    _fadeOut: function (el) {
      if (!el || el.classList.contains('alert-fading')) return;
      el.classList.add('alert-fading');
      setTimeout(function () {
        if (el.parentNode) {
          el.parentNode.removeChild(el);
        }
      }, 400);
    },
  };

  /* -------------------------------------------------------
     5. ENTRANCE ANIMATOR
     ------------------------------------------------------- */
  var EntranceAnimator = {
    init: function () {
      if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', this._animate.bind(this));
      } else {
        this._animate();
      }
    },

    _animate: function () {
      var cards = document.querySelectorAll('.maintenance-card');
      cards.forEach(function (card, index) {
        // Add animation class with stagger
        card.style.opacity = '0';
        card.style.transform = 'translateY(30px)';
        setTimeout(function () {
          card.style.transition = 'opacity 0.6s cubic-bezier(0.4, 0, 0.2, 1), transform 0.6s cubic-bezier(0.4, 0, 0.2, 1)';
          card.style.opacity = '1';
          card.style.transform = 'translateY(0)';
        }, 150 + index * 150);
      });
    },
  };

  /* -------------------------------------------------------
     6. SEARCH INPUT ENHANCER
     ------------------------------------------------------- */
  var SearchEnhancer = {
    init: function () {
      var searchInput = document.querySelector('.search-input-group input[name="track_number"]');
      if (!searchInput) return;

      // Auto-uppercase tracking codes
      searchInput.addEventListener('input', function () {
        var start = this.selectionStart;
        var end = this.selectionEnd;
        this.value = this.value.toUpperCase();
        this.setSelectionRange(start, end);
      });

      // Real-time countdown of remaining attempts (from hidden data)
      var errorAlert = document.querySelector('.alert-danger');
      if (errorAlert && errorAlert.textContent.indexOf('محاولة') > -1) {
        // just shake the input on error
        searchInput.classList.add('shake-input');
        setTimeout(function () {
          searchInput.classList.remove('shake-input');
        }, 600);
      }
    },
  };

  /* -------------------------------------------------------
     7. INIT ON LOAD
     ------------------------------------------------------- */
  function init() {
    ThemeManager.init();
    EntranceAnimator.init();
    SearchEnhancer.init();

    // Defer non-critical enhancements
    if (document.readyState !== 'loading') {
      FormEnhancer.init();
      AlertDismisser.init();
    } else {
      document.addEventListener('DOMContentLoaded', function () {
        FormEnhancer.init();
        AlertDismisser.init();
      });
    }
  }

  // Expose toggle globally for inline onclick
  window.toggleMaintenanceTheme = function () {
    ThemeManager.toggle();
  };

  // Bootstrap
  if (document.readyState === 'complete' || document.readyState === 'interactive') {
    init();
  } else {
    document.addEventListener('DOMContentLoaded', init);
  }
})();
