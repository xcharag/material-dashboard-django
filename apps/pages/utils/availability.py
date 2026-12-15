from datetime import datetime, timedelta

from apps.pages.models import AvailabilityException, Consultation, WeeklyAvailability

# Appointment lengths are chosen as start/end times on this grid.
SLOT_STEP_MINUTES = 15
MIN_DURATION_MINUTES = 15
MAX_DURATION_MINUTES = 8 * 60


def _busy_intervals(professional, date_obj, exclude_id=None):
    """Return (working_window, busy_intervals) for a professional on a date.

    working_window is (start_dt, end_dt) or None when the day is closed.
    busy_intervals are existing consultations plus blocked exception ranges.
    - AvailabilityException.is_closed=True closes the whole day.
    - An exception with start_time+end_time blocks only that range.
    """
    try:
        weekly = professional.weekly_availability.get(weekday=date_obj.weekday())
    except WeeklyAvailability.DoesNotExist:
        return None, []
    if weekly.is_closed or not weekly.start_time or not weekly.end_time:
        return None, []

    busy = []
    try:
        exception = professional.availability_exceptions.get(date=date_obj)
        if exception.is_closed:
            return None, []
        if exception.start_time and exception.end_time:
            ex_start = datetime.combine(date_obj, exception.start_time)
            ex_end = datetime.combine(date_obj, exception.end_time)
            if ex_start < ex_end:
                busy.append((ex_start, ex_end))
    except AvailabilityException.DoesNotExist:
        pass

    consultations = (Consultation.objects.filter(professional=professional, date=date_obj)
                     .exclude(status='cancelled'))
    if exclude_id:
        consultations = consultations.exclude(id=exclude_id)
    for c in consultations:
        start = datetime.combine(date_obj, c.time)
        busy.append((start, start + timedelta(minutes=c.duration)))

    window = (datetime.combine(date_obj, weekly.start_time), datetime.combine(date_obj, weekly.end_time))
    return window, busy


def _free_from(window, busy):
    if window is None:
        return []
    ranges = []
    cursor, day_end = window
    for b_start, b_end in sorted(busy):
        if b_end <= cursor:
            continue
        if b_start > cursor:
            ranges.append((cursor, min(b_start, day_end)))
        cursor = max(cursor, b_end)
        if cursor >= day_end:
            break
    if cursor < day_end:
        ranges.append((cursor, day_end))
    return [(s, e) for s, e in ranges if e > s]


def free_ranges(professional, date_obj, exclude_id=None):
    """Free intervals inside the working day, as a sorted list of (start_dt, end_dt)."""
    return _free_from(*_busy_intervals(professional, date_obj, exclude_id))


def generate_slots(professional, date_obj, duration_minutes=60, step_minutes=30, exclude_id=None):
    """Start times ('HH:MM') where an appointment of duration_minutes fits, on a step grid."""
    window, busy = _busy_intervals(professional, date_obj, exclude_id)
    if window is None:
        return []
    block = timedelta(minutes=duration_minutes)
    step = timedelta(minutes=step_minutes)
    day_start = window[0]
    slots = []
    for r_start, r_end in _free_from(window, busy):
        # Align to the grid measured from the start of the working day
        offset = (r_start - day_start) % step
        cursor = r_start if not offset else r_start + (step - offset)
        while cursor + block <= r_end:
            slots.append(cursor.strftime('%H:%M'))
            cursor += step
    return slots
