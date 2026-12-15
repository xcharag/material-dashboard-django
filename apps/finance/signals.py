from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.pages.models import Consultation

from .models import PaymentRequest
from .pricing import price_consultation


@receiver(post_save, sender=Consultation)
def sync_payment_request(sender, instance: Consultation, created, **kwargs):
    """Every consultation has a PaymentRequest priced from its length and rate.

    The expected amount is recalculated when the length or the professional
    changes, but only while no payment has been registered: once money was
    received, the amount stays fixed so receipts do not change afterwards.
    """
    pr = PaymentRequest.objects.filter(consultation=instance).first()
    if pr is None:
        amount, currency = price_consultation(instance)
        PaymentRequest.objects.create(consultation=instance, expected_amount=amount, currency=currency)
    else:
        needs_price = pr.expected_amount is None or (instance.pricing_changed() and not pr.payments.exists())
        if needs_price:
            amount, currency = price_consultation(instance)
            pr.expected_amount = amount
            pr.currency = pr.currency or currency
            pr.save(update_fields=['expected_amount', 'currency', 'updated_at'])
    instance._loaded_pricing = (instance.duration, instance.professional_id)
