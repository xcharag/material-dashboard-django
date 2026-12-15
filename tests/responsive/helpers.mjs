import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const tmp = path.join(here, '.tmp');

export const fixtures = () => JSON.parse(readFileSync(path.join(tmp, 'fixtures.json'), 'utf-8'));
export const statePath = (role) => path.join(tmp, `${role}.json`);

/**
 * Pages to audit, per role. Each URL is a function of the seeded fixtures,
 * because the fixture file only exists once the web server has started.
 */
export function pagesFor(role) {
  const common = [
    ['dashboard', (fx) => '/'],
    ['patients', (fx) => '/patients/'],
    ['consult', (fx) => '/consult/'],
    ['calendar', (fx) => '/config/consultorios/calendario/'],
    ['eeg-stats', (fx) => '/report/eeg/'],
    ['profile', (fx) => '/profile/'],
  ];
  if (role === 'admin') {
    return [
      ...common,
      ['professionals', (fx) => '/professionals/'],
      ['professional-view', (fx) => `/professionals/${fx.professional_id}/view/`],
      ['professional-edit', (fx) => `/professionals/${fx.professional_id}/edit/`],
      ['parameters', (fx) => '/parameters/'],
      ['consultorios', (fx) => '/config/consultorios/'],
      ['patient-edit', (fx) => `/patients/${fx.patient_id}/edit/`],
      ['finance', (fx) => '/finance/'],
      ['finance-requests', (fx) => '/finance/requests/'],
      ['finance-request', (fx) => `/finance/requests/${fx.payment_request_id}/`],
      ['finance-payments', (fx) => '/finance/payments/'],
    ];
  }
  if (role === 'secretary') {
    return [...common, ['finance', (fx) => '/finance/'], ['finance-requests', (fx) => '/finance/requests/'],
      ['finance-payments', (fx) => '/finance/payments/']];
  }
  return [
    ...common,
    ['my-patients', (fx) => '/mis-pacientes/'],
    ['patient-history', (fx) => `/mis-pacientes/${fx.patient_id}/`],
    ['history-manager', (fx) => `/patients/${fx.patient_id}/history-manager/`],
    ['patient-edit', (fx) => `/patients/${fx.patient_id}/edit/`],
    ['session', (fx) => `/start-session/${fx.consultation_id}/`],
    ['ai-report', (fx) => '/report/sessions/'],
    ['ai-report-patient', (fx) => `/report/sessions/?patient=${fx.patient_id}`],
  ];
}

/**
 * Returns the page's horizontal overflow and the elements causing it.
 * Elements inside a scroll/clip container (e.g. .table-responsive) are ignored,
 * because they scroll within their box instead of widening the page.
 */
export async function horizontalOverflow(page) {
  return page.evaluate(() => {
    const vw = document.documentElement.clientWidth;
    const sw = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
    const offenders = [];
    const describe = (el) => {
      let s = el.tagName.toLowerCase();
      if (el.id) s += `#${el.id}`;
      const cls = [...el.classList].slice(0, 3).join('.');
      if (cls) s += `.${cls}`;
      return s;
    };
    if (sw > vw + 1) {
      for (const el of document.querySelectorAll('body *')) {
        const r = el.getBoundingClientRect();
        if (r.width === 0 || r.right <= vw + 1) continue;
        let clipped = false;
        for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
          const ox = getComputedStyle(a).overflowX;
          if (ox !== 'visible') { clipped = true; break; }
        }
        if (getComputedStyle(el).position === 'fixed') clipped = true;
        if (!clipped) offenders.push(`${describe(el)} (right=${Math.round(r.right)})`);
        if (offenders.length >= 8) break;
      }
    }
    return { viewport: vw, scrollWidth: sw, offenders };
  });
}
