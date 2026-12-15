from datetime import date, time, timedelta
from decimal import Decimal

from django.test import TestCase

from apps.pages.models import ClinicSettings, Consultation, Patient, Professional

from .models import Payment, PaymentRequest
from .pricing import price_for, rate_for


class PriceForTests(TestCase):
    def test_proportional_to_minutes(self):
        rate = Decimal('250.00')
        self.assertEqual(price_for(30, rate), Decimal('250.00'))
        self.assertEqual(price_for(45, rate), Decimal('375.00'))
        self.assertEqual(price_for(75, rate), Decimal('625.00'))
        self.assertEqual(price_for(120, rate), Decimal('1000.00'))

    def test_rounds_half_up_to_cents(self):
        self.assertEqual(price_for(45, Decimal('333.33')), Decimal('500.00'))  # 499.995

    def test_zero_length_is_free(self):
        self.assertEqual(price_for(0, Decimal('250')), Decimal('0.00'))


class RateForTests(TestCase):
    def test_clinic_default_is_250_bob(self):
        settings = ClinicSettings.load()
        self.assertEqual(settings.price_per_30min, Decimal('250.00'))
        self.assertEqual(settings.currency, 'BOB')

    def test_professional_override_wins(self):
        prof = Professional(first_name='A', last_name='B', role='psychiatrist', price_per_30min=Decimal('350'))
        self.assertEqual(rate_for(prof), Decimal('350'))

    def test_empty_override_uses_clinic_rate(self):
        settings = ClinicSettings.load()
        settings.price_per_30min = Decimal('300')
        settings.save()
        prof = Professional(first_name='A', last_name='B', role='psychologist')
        self.assertEqual(rate_for(prof), Decimal('300'))

    def test_settings_is_a_singleton(self):
        ClinicSettings(price_per_30min=Decimal('1')).save()
        ClinicSettings(price_per_30min=Decimal('2')).save()
        self.assertEqual(ClinicSettings.objects.count(), 1)
        self.assertEqual(ClinicSettings.load().price_per_30min, Decimal('2'))


class PaymentRequestPricingTests(TestCase):
    def setUp(self):
        self.prof = Professional.objects.create(first_name='Elena', last_name='S', role='psychologist')
        self.patient = Patient.objects.create(first_name='Ana', last_name='Q', professional=self.prof)

    def book(self, minutes, prof=None):
        return Consultation.objects.create(
            patient=self.patient, professional=prof or self.prof, consultory='C1',
            date=date.today() + timedelta(days=1), time=time(10, 0), duration=minutes)

    def request_for(self, consultation):
        return PaymentRequest.objects.get(consultation=consultation)

    def test_new_consultation_is_priced_by_length(self):
        self.assertEqual(self.request_for(self.book(75)).expected_amount, Decimal('625.00'))

    def test_professional_rate_is_used(self):
        psychiatrist = Professional.objects.create(first_name='M', last_name='A', role='psychiatrist',
                                                   price_per_30min=Decimal('350'))
        self.assertEqual(self.request_for(self.book(60, psychiatrist)).expected_amount, Decimal('700.00'))

    def test_length_change_reprices_while_unpaid(self):
        c = self.book(60)
        c = Consultation.objects.get(pk=c.pk)
        c.duration = 90
        c.save()
        self.assertEqual(self.request_for(c).expected_amount, Decimal('750.00'))

    def test_length_change_keeps_price_once_paid(self):
        c = self.book(60)
        Payment.objects.create(request=self.request_for(c), amount=Decimal('100'), method='cash')
        c = Consultation.objects.get(pk=c.pk)
        c.duration = 90
        c.save()
        self.assertEqual(self.request_for(c).expected_amount, Decimal('500.00'))

    def test_status_change_does_not_reprice_after_rate_change(self):
        c = self.book(60)
        settings = ClinicSettings.load()
        settings.price_per_30min = Decimal('400')
        settings.save()
        c = Consultation.objects.get(pk=c.pk)
        c.status = 'completed'
        c.save(update_fields=['status'])
        self.assertEqual(self.request_for(c).expected_amount, Decimal('500.00'))
