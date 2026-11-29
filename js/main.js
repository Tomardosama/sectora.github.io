(function () {
  'use strict';

  var root = document.documentElement;
  root.classList.add('js');

  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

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

  /* Foco de luz que sigue al cursor en tarjetas y pasos */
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

  /* Formulario de contacto (demostración, sin envío real todavía) */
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
    /* TODO: conectar con un servicio de envío (por ejemplo Formspree) o con tu backend. */
    msg.textContent = 'Gracias, hemos recibido tu mensaje.';
    form.reset();
  });

  /* Año del pie */
  var year = document.getElementById('year');
  if (year) { year.textContent = new Date().getFullYear(); }
})();
