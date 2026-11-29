(function () {
  'use strict';

  var cfg = window.SECTORA_CONFIG || {};
  var PHONE = String(cfg.whatsapp || '59891093747').replace(/[^0-9]/g, '');
  var root = document.documentElement;
  root.classList.add('js');
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* WhatsApp: construye el enlace con el mensaje autogenerado */
  function waUrl(text) {
    return 'https://wa.me/' + PHONE + '?text=' + encodeURIComponent(text);
  }
  function openWa(text) {
    var w = window.open(waUrl(text), '_blank');
    if (w) { w.opener = null; } else { window.location.href = waUrl(text); }
  }
  document.querySelectorAll('[data-wa]').forEach(function (el) {
    el.setAttribute('href', waUrl(el.getAttribute('data-wa')));
    el.setAttribute('target', '_blank');
    el.setAttribute('rel', 'noopener');
  });

  /* Cabecera con efecto cristal al hacer scroll */
  var header = document.querySelector('.site-header');
  function onScroll() {
    header.classList.toggle('scrolled', window.scrollY > 24);
  }
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  /* Menú móvil */
  var toggle = document.querySelector('.nav-toggle');
  var menu = document.getElementById('menu');
  toggle.addEventListener('click', function () {
    var open = menu.classList.toggle('open');
    toggle.setAttribute('aria-expanded', String(open));
  });
  menu.addEventListener('click', function (e) {
    if (e.target.tagName === 'A') {
      menu.classList.remove('open');
      toggle.setAttribute('aria-expanded', 'false');
    }
  });

  /* Escalonado y aparición al hacer scroll */
  document.querySelectorAll('.stagger').forEach(function (group) {
    group.querySelectorAll('.reveal').forEach(function (el, i) {
      el.style.setProperty('--d', (i * 0.08) + 's');
    });
  });
  var items = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('in');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.15 });
    items.forEach(function (el) { io.observe(el); });
  } else {
    items.forEach(function (el) { el.classList.add('in'); });
  }

  /* Foco de luz que sigue al cursor en las tarjetas */
  document.querySelectorAll('.card').forEach(function (card) {
    card.addEventListener('mousemove', function (e) {
      var r = card.getBoundingClientRect();
      card.style.setProperty('--mx', (e.clientX - r.left) + 'px');
      card.style.setProperty('--my', (e.clientY - r.top) + 'px');
    });
  });

  /* Inclinación 3D suave del panel del hero */
  var panel = document.querySelector('[data-tilt]');
  if (panel && !reduceMotion) {
    var wrap = panel.parentElement;
    wrap.addEventListener('mousemove', function (e) {
      var r = wrap.getBoundingClientRect();
      var x = (e.clientX - r.left) / r.width - 0.5;
      var y = (e.clientY - r.top) / r.height - 0.5;
      panel.style.transform = 'rotateY(' + (x * 10) + 'deg) rotateX(' + (-y * 10) + 'deg)';
    });
    wrap.addEventListener('mouseleave', function () {
      panel.style.transform = '';
    });
  }

  /* Panel del hero: elegir formato y generar mensaje de WhatsApp */
  var chips = document.querySelectorAll('.chips b');
  function selectChip(chip) {
    chips.forEach(function (c) {
      var on = c === chip;
      c.classList.toggle('on', on);
      c.setAttribute('aria-pressed', String(on));
    });
  }
  chips.forEach(function (chip) {
    chip.addEventListener('click', function () { selectChip(chip); });
    chip.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        selectChip(chip);
      }
    });
  });
  var generate = document.querySelector('[data-wa-format]');
  if (generate) {
    generate.addEventListener('click', function () {
      var active = document.querySelector('.chips b.on');
      var format = active ? active.textContent.trim().toLowerCase() : 'contenido';
      openWa('Hola Sectora, me interesa crear contenido en formato ' + format + ' para mi empresa. ¿Podemos hablar?');
    });
  }

  /* Formulario: abre WhatsApp con los datos ya escritos */
  var form = document.getElementById('contact-form');
  var msg = form.querySelector('.form-msg');
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var ok = form.checkValidity();
    msg.classList.toggle('error', !ok);
    if (!ok) {
      msg.textContent = 'Completa tu nombre, un email válido y tu mensaje.';
      return;
    }
    var f = form.elements;
    var nombre = f.nombre.value.trim();
    var empresa = f.empresa.value.trim();
    var text = 'Hola Sectora, soy ' + nombre + (empresa ? ' de ' + empresa : '') + '.\n\n' +
      f.mensaje.value.trim() + '\n\nMi email: ' + f.email.value.trim();
    msg.textContent = 'Abriendo WhatsApp con tu mensaje listo para enviar...';
    openWa(text);
    form.reset();
  });

  /* Agendamiento: incrusta Calendly o Google Calendar si hay enlace configurado */
  var booking = document.getElementById('agenda');
  if (booking) {
    var frameBox = booking.querySelector('.booking-frame');
    var fallback = booking.querySelector('.booking-fallback');
    var bookingUrl = String(cfg.bookingUrl || '').trim();
    if (bookingUrl) {
      try {
        var u = new URL(bookingUrl);
        if (u.hostname.indexOf('calendly.com') !== -1) {
          u.searchParams.set('embed_domain', window.location.hostname || 'localhost');
          u.searchParams.set('embed_type', 'Inline');
          u.searchParams.set('hide_gdpr_banner', '1');
          u.searchParams.set('primary_color', '1B7F79');
        }
        var frame = document.createElement('iframe');
        frame.src = u.toString();
        frame.title = 'Agenda una llamada con Sectora';
        frame.loading = 'lazy';
        frameBox.appendChild(frame);
        frameBox.hidden = false;
        fallback.hidden = true;
      } catch (err) {
        /* URL inválida: se mantiene la opción por WhatsApp */
      }
    }
  }

  /* Año del pie */
  var year = document.getElementById('year');
  if (year) { year.textContent = new Date().getFullYear(); }
})();
