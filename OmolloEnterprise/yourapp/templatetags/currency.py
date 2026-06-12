from django import template

register = template.Library()


@register.filter
def kES(value):
    """Format a value as Kenyan Shillings."""
    try:
        return f"KES {float(value):,.2f}"
    except (ValueError, TypeError):
        return value
