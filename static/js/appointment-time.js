/**
 * Start/end time pickers for an appointment, with a live duration and price.
 *
 * The server (available_slots_api) returns the professional's free ranges for
 * the day and their price per 30 minutes. Start options are every grid step
 * where at least the minimum length fits; end options run from start + step to
 * the end of the free range that contains the start (capped at max_duration).
 *
 *   var picker = initAppointmentTime({
 *     slotsUrl, date, start, end, summary,      // elements (summary is optional)
 *     professionalId: function () { return '' }, // admin picks one; '' = current user
 *     excludeId: function () { return '' },      // id of the appointment being edited
 *   });
 *   picker.refresh('10:00', '11:15');            // reload and preselect
 */
(function () {
  'use strict';

  var DEFAULT_LENGTH = 60;

  function toMin(hhmm) { var p = hhmm.split(':'); return +p[0] * 60 + +p[1]; }
  function toHHMM(min) { return String(Math.floor(min / 60)).padStart(2, '0') + ':' + String(min % 60).padStart(2, '0'); }

  function lengthLabel(min) {
    var h = Math.floor(min / 60), m = min % 60;
    if (!h) return m + ' min';
    return h + (h === 1 ? ' hora' : ' horas') + (m ? ' ' + m + ' min' : '');
  }

  function money(value, currency) {
    var n = Number(value);
    var text = n.toLocaleString('es-BO', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return (currency === 'BOB' ? 'Bs' : currency) + ' ' + text;
  }

  function option(value, text) {
    var o = document.createElement('option');
    o.value = value; o.textContent = text;
    return o;
  }

  window.initAppointmentTime = function (cfg) {
    var state = null;  // last API response
    var requestId = 0;

    function placeholder(sel, text) { sel.innerHTML = ''; sel.appendChild(option('', text)); }

    function renderSummary() {
      if (!cfg.summary) return;
      var s = cfg.start.value, e = cfg.end.value;
      if (!state || !s || !e) {
        cfg.summary.hidden = !state;
        if (state) {
          cfg.summary.innerHTML = '<span class="text-secondary">Tarifa: <strong>' + money(state.rate, state.currency) +
            '</strong> por 30 min. Elige inicio y fin para ver el costo.</span>';
        }
        return;
      }
      var minutes = toMin(e) - toMin(s);
      var price = Number(state.rate) * minutes / 30;
      cfg.summary.hidden = false;
      cfg.summary.innerHTML =
        '<div class="d-flex justify-content-between align-items-center gap-2 flex-wrap">' +
          '<span><span class="text-secondary">Duración</span> <strong>' + lengthLabel(minutes) + '</strong></span>' +
          '<span><span class="text-secondary">Costo</span> <strong class="appt-price">' + money(price, state.currency) + '</strong></span>' +
        '</div>' +
        '<div class="text-xs text-secondary mt-1">' + money(state.rate, state.currency) + ' por cada 30 minutos</div>';
    }

    function rangeEndFor(startMin) {
      for (var i = 0; i < state.free_ranges.length; i++) {
        var r = state.free_ranges[i];
        if (toMin(r[0]) <= startMin && startMin < toMin(r[1])) return toMin(r[1]);
      }
      return null;
    }

    function fillEnds(preferredEnd) {
      var s = cfg.start.value;
      if (!state || !s) { placeholder(cfg.end, 'Elige la hora de inicio'); renderSummary(); return; }
      var startMin = toMin(s);
      var limit = rangeEndFor(startMin);
      if (limit === null) limit = startMin + state.min_duration;  // keeps the current time selectable when editing
      limit = Math.min(limit, startMin + state.max_duration);
      var previous = preferredEnd || cfg.end.value;
      cfg.end.innerHTML = '';
      for (var m = startMin + state.step; m <= limit; m += state.step) {
        cfg.end.appendChild(option(toHHMM(m), toHHMM(m) + '  (' + lengthLabel(m - startMin) + ')'));
      }
      var wanted = previous && cfg.end.querySelector('option[value="' + previous + '"]') ? previous : null;
      if (!wanted) {
        var def = toHHMM(Math.min(startMin + DEFAULT_LENGTH, limit));
        wanted = cfg.end.querySelector('option[value="' + def + '"]') ? def : cfg.end.options[0] && cfg.end.options[0].value;
      }
      if (wanted) cfg.end.value = wanted;
      renderSummary();
    }

    function refresh(preStart, preEnd) {
      var date = cfg.date.value;
      var prof = cfg.professionalId ? cfg.professionalId() : '';
      state = null;
      if (cfg.professionalId && cfg.requireProfessional && !prof) {
        placeholder(cfg.start, 'Seleccione un profesional primero');
        placeholder(cfg.end, 'Elige la hora de inicio');
        renderSummary();
        return Promise.resolve();
      }
      if (!date) {
        placeholder(cfg.start, 'Seleccione una fecha primero');
        placeholder(cfg.end, 'Elige la hora de inicio');
        renderSummary();
        return Promise.resolve();
      }
      var params = new URLSearchParams({ date: date, duration: '15', step: '15' });
      if (prof) params.set('professional_id', prof);
      var exclude = cfg.excludeId ? cfg.excludeId() : '';
      if (exclude) params.set('exclude', exclude);

      var mine = ++requestId;
      placeholder(cfg.start, 'Cargando horarios…');
      return fetch(cfg.slotsUrl + '?' + params.toString(), { credentials: 'same-origin' })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          if (mine !== requestId) return;  // a newer request superseded this one
          state = data;
          cfg.start.innerHTML = '';
          if (!data.slots || !data.slots.length) {
            placeholder(cfg.start, 'No hay horarios disponibles');
            placeholder(cfg.end, '—');
            renderSummary();
            return;
          }
          cfg.start.appendChild(option('', 'Hora de inicio'));
          data.slots.forEach(function (s) { cfg.start.appendChild(option(s, s)); });
          if (preStart && !cfg.start.querySelector('option[value="' + preStart + '"]')) {
            cfg.start.appendChild(option(preStart, preStart + ' (actual)'));
          }
          if (preStart) cfg.start.value = preStart;
          fillEnds(preEnd);
        })
        .catch(function () {
          if (mine !== requestId) return;
          placeholder(cfg.start, 'Error al cargar horarios');
          placeholder(cfg.end, '—');
        });
    }

    cfg.start.addEventListener('change', function () { fillEnds(null); });
    cfg.end.addEventListener('change', renderSummary);
    cfg.date.addEventListener('change', function () { refresh(); });

    placeholder(cfg.start, 'Seleccione una fecha primero');
    placeholder(cfg.end, 'Elige la hora de inicio');
    if (cfg.summary) cfg.summary.hidden = true;

    return {
      refresh: refresh,
      reset: function () {
        state = null;
        placeholder(cfg.start, 'Seleccione una fecha primero');
        placeholder(cfg.end, 'Elige la hora de inicio');
        if (cfg.summary) cfg.summary.hidden = true;
      },
    };
  };
})();
