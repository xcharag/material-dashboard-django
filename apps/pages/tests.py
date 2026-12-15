from datetime import date, time, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from apps.finance.models import PaymentRequest

from .models import ClinicSettings, Consultation, Consultorio, Patient, Professional, WeeklyAvailability
from .utils.availability import free_ranges, generate_slots
from .views import _appointment_minutes


def next_weekday(d=None):
    d = (d or date.today()) + timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


class AppointmentMinutesTests(TestCase):
    def test_from_start_and_end(self):
        self.assertEqual(_appointment_minutes('10:00', '11:15'), (75, None))

    def test_falls_back_to_duration(self):
        self.assertEqual(_appointment_minutes('10:00', None, '45'), (45, None))

    def test_rejects_end_before_start(self):
        minutes, error = _appointment_minutes('11:00', '10:00')
        self.assertIsNone(minutes)
        self.assertIn('posterior', error)

    def test_rejects_off_grid_length(self):
        self.assertIsNotNone(_appointment_minutes('10:00', '10:20')[1])

    def test_rejects_too_long(self):
        self.assertIsNotNone(_appointment_minutes('08:00', '17:00')[1])


class SchedulingTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('elena', password='x-pass-123')
        self.prof = Professional.objects.create(user=self.user, first_name='Elena', last_name='S', role='psychologist')
        self.day = next_weekday()
        WeeklyAvailability.objects.create(professional=self.prof, weekday=self.day.weekday(),
                                          start_time=time(9, 0), end_time=time(13, 0))
        self.room = Consultorio.objects.create(name='Consultorio 1')
        self.patient = Patient.objects.create(first_name='Ana', last_name='Q', professional=self.prof)

    def book(self, start, minutes, **extra):
        return Consultation.objects.create(patient=self.patient, professional=self.prof, consultory=self.room.name,
                                           consultorio_fk=self.room, date=self.day, time=start, duration=minutes,
                                           **extra)


class AvailabilityTests(SchedulingTestCase):
    def test_free_ranges_split_around_bookings(self):
        self.book(time(10, 0), 45)
        ranges = [(s.strftime('%H:%M'), e.strftime('%H:%M')) for s, e in free_ranges(self.prof, self.day)]
        self.assertEqual(ranges, [('09:00', '10:00'), ('10:45', '13:00')])

    def test_slots_use_15_minute_grid(self):
        self.book(time(10, 0), 45)
        slots = generate_slots(self.prof, self.day, duration_minutes=15, step_minutes=15)
        self.assertIn('09:45', slots)
        self.assertNotIn('10:00', slots)
        self.assertIn('10:45', slots)

    def test_cancelled_bookings_do_not_block(self):
        self.book(time(10, 0), 60, status='cancelled')
        self.assertEqual(len(free_ranges(self.prof, self.day)), 1)

    def test_excluded_booking_counts_as_free(self):
        c = self.book(time(10, 0), 60)
        self.assertEqual(len(free_ranges(self.prof, self.day, exclude_id=c.id)), 1)


class BookingViewTests(SchedulingTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def post_booking(self, start, end):
        return self.client.post(reverse('consult'), {
            'patient': self.patient.id, 'consultory': self.room.id, 'date': self.day.isoformat(),
            'time': start, 'end_time': end, 'notes': '',
        }, HTTP_X_REQUESTED_WITH='XMLHttpRequest')

    def test_booking_uses_start_and_end_and_prices_it(self):
        res = self.post_booking('10:00', '11:15')
        self.assertEqual(res.status_code, 200, res.content)
        c = Consultation.objects.get()
        self.assertEqual(c.duration, 75)
        self.assertEqual(PaymentRequest.objects.get(consultation=c).expected_amount, Decimal('625.00'))

    def test_overlapping_booking_is_rejected(self):
        self.book(time(10, 30), 60)
        res = self.post_booking('10:00', '11:00')
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Consultation.objects.count(), 1)

    def test_back_to_back_booking_is_allowed(self):
        self.book(time(10, 0), 30)
        self.assertEqual(self.post_booking('10:30', '11:00').status_code, 200)

    def test_slots_api_reports_rate_and_ranges(self):
        ClinicSettings.objects.update_or_create(pk=1, defaults={'price_per_30min': Decimal('300')})
        data = self.client.get(reverse('available_slots_api'),
                               {'date': self.day.isoformat(), 'duration': 15, 'step': 15}).json()
        self.assertEqual(data['rate'], '300.00')
        self.assertEqual(data['free_ranges'], [['09:00', '13:00']])
        self.assertEqual(data['step'], 15)

    def test_edit_changes_length_and_reprices(self):
        c = self.book(time(10, 0), 60)
        res = self.client.post(reverse('consultation_edit_api', args=[c.id]), {
            'date': self.day.isoformat(), 'time': '10:00', 'end_time': '10:45', 'consultorio': self.room.id,
        })
        self.assertEqual(res.status_code, 200, res.content)
        c.refresh_from_db()
        self.assertEqual(c.duration, 45)
        self.assertEqual(PaymentRequest.objects.get(consultation=c).expected_amount, Decimal('375.00'))


class PricingSettingsViewTests(TestCase):
    def test_staff_can_update_clinic_rate(self):
        admin = User.objects.create_user('admin', password='x-pass-123', is_staff=True)
        self.client.force_login(admin)
        self.client.post(reverse('update_pricing'), {'price_per_30min': '275,50'})
        self.assertEqual(ClinicSettings.load().price_per_30min, Decimal('275.50'))

    def test_non_staff_cannot_update_clinic_rate(self):
        user = User.objects.create_user('elena', password='x-pass-123')
        self.client.force_login(user)
        self.client.post(reverse('update_pricing'), {'price_per_30min': '1'})
        self.assertEqual(ClinicSettings.load().price_per_30min, Decimal('250.00'))
