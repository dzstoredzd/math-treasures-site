/*
  كنوز الرياضيات — mobile navigation toggle only.
  No network requests, no storage, no cookies, no tracking.
  The site is fully usable without this file: the navigation list is
  visible by default and only collapses once this script has run.
*/
(function () {
  'use strict';

  var button = document.querySelector('[data-nav-toggle]');
  var nav = document.getElementById('site-nav');
  if (!button || !nav) {
    return;
  }

  document.documentElement.classList.add('js');
  button.hidden = false;

  function setOpen(open) {
    nav.classList.toggle('is-open', open);
    button.setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  button.addEventListener('click', function () {
    setOpen(!nav.classList.contains('is-open'));
  });

  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && nav.classList.contains('is-open')) {
      setOpen(false);
      button.focus();
    }
  });
})();
