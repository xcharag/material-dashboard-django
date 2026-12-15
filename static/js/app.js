(function () {
  'use strict';

  var body = document.body;
  var sidenav = document.getElementById('sidenav-main');
  var openBtn = document.getElementById('sidenavOpen');
  var closeBtn = document.getElementById('sidenavClose');
  var backdrop = document.getElementById('sidenavBackdrop');
  var PINNED = 'g-sidenav-pinned';

  function setOpen(open) {
    body.classList.toggle(PINNED, open);
    if (openBtn) openBtn.setAttribute('aria-expanded', String(open));
    if (open && closeBtn) closeBtn.focus();
  }

  if (sidenav && openBtn) {
    openBtn.setAttribute('aria-expanded', 'false');
    openBtn.addEventListener('click', function () { setOpen(true); });
    if (closeBtn) closeBtn.addEventListener('click', function () { setOpen(false); openBtn.focus(); });
    if (backdrop) backdrop.addEventListener('click', function () { setOpen(false); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && body.classList.contains(PINNED)) { setOpen(false); openBtn.focus(); }
    });
    window.matchMedia('(min-width: 1200px)').addEventListener('change', function (mq) {
      if (mq.matches) setOpen(false);
    });
  }

  // Material Dashboard floats labels with .is-filled / .is-focused on the
  // wrapping .input-group-outline; keep that state in sync for every page.
  function syncOutline(input) {
    var group = input.closest('.input-group-outline, .input-group-static');
    if (!group) return;
    group.classList.toggle('is-filled', input.value !== '');
  }
  document.querySelectorAll('.input-group-outline input, .input-group-outline textarea, .input-group-outline select').forEach(function (input) {
    syncOutline(input);
    input.addEventListener('focus', function () { input.closest('.input-group-outline').classList.add('is-focused'); });
    input.addEventListener('blur', function () { input.closest('.input-group-outline').classList.remove('is-focused'); syncOutline(input); });
    input.addEventListener('input', function () { syncOutline(input); });
  });

  // Any table that is not already wrapped gets a horizontal scroll container,
  // so wide tables never push the whole page sideways on small screens.
  document.querySelectorAll('main table.table').forEach(function (table) {
    if (table.closest('.table-responsive, .no-responsive-wrap')) return;
    var wrap = document.createElement('div');
    wrap.className = 'table-responsive';
    table.parentNode.insertBefore(wrap, table);
    wrap.appendChild(table);
  });
})();
