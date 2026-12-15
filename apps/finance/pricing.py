"""Consultation pricing: a rate per 30 minutes, charged proportionally to the length."""
from decimal import ROUND_HALF_UP, Decimal

BLOCK_MINUTES = 30


def clinic_settings():
    from apps.pages.models import ClinicSettings
    return ClinicSettings.load()


def rate_for(professional, settings=None):
    """Price per 30 min for a professional: their own rate, or the clinic default."""
    if professional is not None and professional.price_per_30min is not None:
        return professional.price_per_30min
    return (settings or clinic_settings()).price_per_30min


def price_for(minutes, rate):
    """rate × minutes ÷ 30, rounded to cents (45 min at 250 → 375.00)."""
    if not minutes or rate is None:
        return Decimal('0.00')
    amount = Decimal(rate) * Decimal(minutes) / Decimal(BLOCK_MINUTES)
    return amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def price_consultation(consultation):
    settings = clinic_settings()
    return price_for(consultation.duration, rate_for(consultation.professional, settings)), settings.currency
