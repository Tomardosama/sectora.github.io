(function () {
  'use strict';

  var config = window.SECTORA_CONFIG || {};
  var phone = String(config.whatsapp || '59891093747').replace(/[^0-9]/g, '');
  var menuToggle = document.querySelector('.menuToggle');
  var menu = document.getElementById('menu');
  var header = document.getElementById('header');

  function whatsappUrl(message) {
    return 'https://wa.me/' + phone + '?text=' + encodeURIComponent(message || 'Hola Sectora, quiero más información.');
  }

  document.querySelectorAll('[data-wa]').forEach(function (link) {
    link.href = whatsappUrl(link.getAttribute('data-wa'));
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
  });

  function closeMenu() {
    document.body.classList.remove('is-menu-visible');
    if (menuToggle) menuToggle.setAttribute('aria-expanded', 'false');
  }

  function openMenu() {
    document.body.classList.add('is-menu-visible');
    if (menuToggle) menuToggle.setAttribute('aria-expanded', 'true');
  }

  if (menu && menuToggle) {
    document.body.appendChild(menu);
    var close = document.createElement('a');
    close.href = '#menu';
    close.className = 'close';
    close.setAttribute('aria-label', 'Cerrar menú');
    menu.appendChild(close);

    menuToggle.addEventListener('click', function (event) {
      event.preventDefault();
      if (document.body.classList.contains('is-menu-visible')) closeMenu();
      else openMenu();
    });

    menu.addEventListener('click', function (event) {
      if (event.target.closest('a') && !event.target.classList.contains('close')) closeMenu();
    });

    close.addEventListener('click', function (event) {
      event.preventDefault();
      closeMenu();
    });

    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') closeMenu();
    });
  }

  document.querySelectorAll('a.scrolly[href^="#"]').forEach(function (link) {
    link.addEventListener('click', function (event) {
      var target = document.querySelector(link.getAttribute('href'));
      if (!target) return;
      event.preventDefault();
      closeMenu();
      target.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    });
  });

  function updateHeader() {
    if (!header) return;
    header.classList.toggle('alt', window.scrollY < 80);
  }
  updateHeader();
  window.addEventListener('scroll', updateHeader, { passive: true });

  var form = document.getElementById('contact-form');
  var formMessage = document.getElementById('form-message');
  if (form) {
    form.addEventListener('submit', function (event) {
      event.preventDefault();
      if (!form.checkValidity()) {
        form.classList.add('was-validated');
        if (formMessage) {
          formMessage.textContent = 'Revisa tu nombre, email y mensaje antes de continuar.';
          formMessage.classList.add('error');
        }
        form.reportValidity();
        return;
      }

      var fields = form.elements;
      var name = fields.nombre.value.trim();
      var company = fields.empresa.value.trim();
      var message = 'Hola Sectora, soy ' + name + (company ? ' de ' + company : '') + '.\n\n' +
        fields.mensaje.value.trim() + '\n\nMi email: ' + fields.email.value.trim();

      if (formMessage) {
        formMessage.textContent = 'Abriendo WhatsApp con tu mensaje preparado...';
        formMessage.classList.remove('error');
      }
      window.open(whatsappUrl(message), '_blank', 'noopener,noreferrer');
      form.reset();
    });
  }

  var bookingUrl = String(config.bookingUrl || '').trim();
  var booking = document.getElementById('agenda');
  if (booking && bookingUrl) {
    try {
      var parsed = new URL(bookingUrl);
      if (parsed.protocol === 'https:') {
        var frameBox = booking.querySelector('.booking-frame');
        var fallback = booking.querySelector('.booking-fallback');
        var frame = document.createElement('iframe');
        frame.src = parsed.toString();
        frame.title = 'Agenda una llamada con Sectora';
        frame.loading = 'lazy';
        frame.referrerPolicy = 'strict-origin-when-cross-origin';
        frameBox.appendChild(frame);
        frameBox.hidden = false;
        if (fallback) fallback.hidden = true;
      }
    } catch (error) {
      // Si el enlace no es válido, se conserva la alternativa por WhatsApp.
    }
  }

  var year = document.getElementById('year');
  if (year) year.textContent = new Date().getFullYear();

  window.addEventListener('load', function () {
    window.setTimeout(function () {
      document.body.classList.remove('is-preload');
    }, 120);
  });
})();