import json
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.finance.models import Payment, PaymentRequest
from apps.pages.models import (
    Consultation, ConsultationNote, Consultorio, EEGReading, EEGSession, Patient,
    PatientAIMessage, PatientAIThread, Professional, Specialty, WeeklyAvailability,
)

PASSWORD = 'demo-pass-123'

FIRST = ['Ana', 'Luis', 'María', 'Jorge', 'Carla', 'Diego', 'Lucía', 'Pablo', 'Sofía', 'Andrés',
         'Valeria', 'Mateo', 'Camila', 'Sebastián']
LAST = ['Quispe', 'Mamani', 'Rojas', 'Fernández', 'Vargas', 'Gutiérrez', 'Choque', 'Flores',
        'Rodríguez', 'Montaño-Villarroel', 'Pérez', 'Céspedes']


class Command(BaseCommand):
    help = ("Fill an empty SQLite database with realistic demo data for the responsive "
            "test suite. Refuses to run against any non-SQLite database.")

    def add_arguments(self, parser):
        parser.add_argument('--fixtures-out', help='Write the ids the tests need to this JSON file.')

    def handle(self, *args, **opts):
        engine = settings.DATABASES['default']['ENGINE']
        if not engine.endswith('sqlite3'):
            raise CommandError(f'seed_demo only runs on SQLite (current engine: {engine}).')
        if User.objects.filter(username='demo_admin').exists():
            self.stdout.write('Demo data already present; skipping.')
        else:
            self._seed()
        if opts.get('fixtures_out'):
            self._write_fixtures(Path(opts['fixtures_out']))

    def _user(self, username, first, last, staff=False):
        user = User.objects.create_user(username, f'{username}@example.com', PASSWORD,
                                        first_name=first, last_name=last)
        user.is_staff = staff
        user.is_superuser = staff
        user.save()
        return user

    def _seed(self):
        rnd = random.Random(42)
        today = timezone.localdate()

        specialties = [Specialty.objects.create(name=n) for n in
                       ['Psicología clínica', 'Terapia cognitivo-conductual', 'Psiquiatría infantil',
                        'Neuropsicología']]
        rooms = [Consultorio.objects.create(name=f'Consultorio {i}', address=f'Av. Arce #{100 + i}')
                 for i in range(1, 4)]

        self._user('demo_admin', 'Admin', 'CeRe', staff=True)
        sec_user = self._user('demo_secretary', 'Rosa', 'Medina')
        Professional.objects.create(user=sec_user, first_name='Rosa', last_name='Medina', role='secretary',
                                    email='rosa@example.com')
        psy_user = self._user('demo_psychologist', 'Elena', 'Salvatierra')
        psy = Professional.objects.create(
            user=psy_user, first_name='Elena', last_name='Salvatierra', role='psychologist',
            email='elena@example.com', phone='+591 70000001', license_number='PSI-2231',
            years_experience=8, languages_spoken='Español, Inglés',
            biography='Psicóloga clínica especializada en ansiedad y terapia cognitivo-conductual.')
        psy.specialties.set(specialties[:2])
        # Clinic default 250 BOB / 30 min; the psychiatrist has his own rate
        psy2 = Professional.objects.create(first_name='Marco', last_name='Antezana', role='psychiatrist',
                                           email='marco@example.com', price_per_30min=Decimal('350.00'))
        psy2.specialties.set(specialties[2:])

        for prof in (psy, psy2):
            for wd in range(7):
                if wd == 6:
                    WeeklyAvailability.objects.create(professional=prof, weekday=wd, is_closed=True)
                else:
                    WeeklyAvailability.objects.create(professional=prof, weekday=wd,
                                                      start_time=time(8, 0), end_time=time(20, 0))

        colors = ['#1A73E8', '#43A047', '#E53935', '#8E24AA', '#FB8C00', '#00897B']
        patients = []
        for i in range(14):
            patients.append(Patient.objects.create(
                first_name=FIRST[i % len(FIRST)], last_name=LAST[i % len(LAST)],
                email=f'paciente{i}@example.com', phone=f'+591 7{rnd.randint(1000000, 9999999)}',
                date_of_birth=date(1975 + i, (i % 12) + 1, 10),
                address='Calle Sagárnaga 123, La Paz',
                professional=psy if i < 10 else psy2, color=colors[i % len(colors)]))

        statuses = ['completed', 'completed', 'attended', 'no_show', 'cancelled']
        hour = 8
        for i, patient in enumerate(patients):
            prof = patient.professional
            for k in range(3):
                day = today - timedelta(days=7 * (k + 1) + i % 5)
                c = Consultation.objects.create(
                    patient=patient, professional=prof, consultorio_fk=rooms[k % 3], consultory=rooms[k % 3].name,
                    date=day, time=time(9 + (i + k) % 8, 0), duration=60 if k else 30,
                    status=statuses[(i + k) % len(statuses)],
                    notes='Seguimiento de tratamiento.')
                ConsultationNote.objects.create(
                    consultation=c, title=f'Sesión {k + 1}', created_by=prof.user,
                    content='Paciente refiere mejoría en el sueño. Se trabajan técnicas de respiración y '
                            'reestructuración cognitiva. Se acuerda registro diario de pensamientos.')
                pr = PaymentRequest.objects.get(consultation=c)
                if k == 0:
                    Payment.objects.create(request=pr, amount=pr.expected_amount, method='qr', reference=f'QR-{c.id}')
                elif k == 1:
                    Payment.objects.create(request=pr, amount=Decimal('100.00'), method='cash')
            if i < 6:
                Consultation.objects.create(
                    patient=patient, professional=prof, consultorio_fk=rooms[i % 3], consultory=rooms[i % 3].name,
                    date=today, time=time(min(hour + i, 19), 30), duration=60, status='pending')
            Consultation.objects.create(
                patient=patient, professional=prof, consultorio_fk=rooms[(i + 1) % 3],
                consultory=rooms[(i + 1) % 3].name, date=today + timedelta(days=1 + i % 6),
                time=time(10 + i % 8, 0), duration=60, status='pending')

        thread = PatientAIThread.objects.create(professional=psy, patient=patients[0], model='gpt-5-mini',
                                                title='Resumen clínico')
        PatientAIMessage.objects.create(thread=thread, role='assistant', is_summary=True, content=(
            '## Resumen clínico\n\n**Motivo de consulta:** ansiedad generalizada.\n\n'
            '- Evolución favorable en las últimas 3 sesiones.\n- Mejora en la calidad del sueño.\n\n'
            '**Recomendaciones:** continuar TCC semanal.'))
        PatientAIMessage.objects.create(thread=thread, role='user', content='¿Cómo evolucionó el sueño?')
        PatientAIMessage.objects.create(thread=thread, role='assistant',
                                        content='Según las notas, el paciente pasó de 4 a 6 horas de sueño.')

        emotions = ['POSITIVE', 'NEUTRAL', 'NEGATIVE']
        for i in range(6):
            start = timezone.make_aware(datetime.combine(today - timedelta(days=i * 3), time(10, 0)))
            s = EEGSession.objects.create(patient=patients[i % 3], operator_name='Elena Salvatierra',
                                          started_at=start, ended_at=start + timedelta(minutes=12),
                                          dominant_emotion=emotions[i % 3])
            EEGReading.objects.bulk_create([
                EEGReading(session=s, timestamp=start + timedelta(seconds=j * 5),
                           attention=rnd.randint(30, 90), meditation=rnd.randint(30, 90),
                           delta=rnd.random() * 10, theta=rnd.random() * 8, alpha=rnd.random() * 6,
                           beta=rnd.random() * 5, gamma=rnd.random() * 3,
                           emotion_label=rnd.choice(emotions), emotion_confidence=rnd.random())
                for j in range(30)])
        self.stdout.write(self.style.SUCCESS('Demo data created.'))

    def _write_fixtures(self, path):
        psy = Professional.objects.get(user__username='demo_psychologist')
        patient = Patient.objects.filter(professional=psy).order_by('id').first()
        consultation = Consultation.objects.filter(professional=psy, status='completed').order_by('id').first()
        data = {
            'password': PASSWORD,
            'users': {'admin': 'demo_admin', 'secretary': 'demo_secretary', 'psychologist': 'demo_psychologist'},
            'patient_id': patient.id,
            'consultation_id': consultation.id,
            'professional_id': psy.id,
            'payment_request_id': PaymentRequest.objects.order_by('id').first().id,
            'specialty_id': Specialty.objects.order_by('id').first().id,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding='utf-8')
        self.stdout.write(f'Fixtures written to {path}')
