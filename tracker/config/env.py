import os
from django.core.exceptions import ImproperlyConfigured

def env_bool(name, default=False):
    value = os.environ.get(name, default)
    value = str(value).lower().strip()
    
    match value:
        case "1" | "true" | "yes" | "on":
            return True
        case "0" | "false" | "no" | "off" | "":
            return False
        case _:
            raise ImproperlyConfigured(f'The "{name}" environment variable is invalid.')

def env_list(name, default=None):
    value = os.environ.get(name)

    list_value = default if value is None else value.split(",")

    if list_value is None:
        return []

    return [val.strip() for val in list_value if val.strip() != ""]


def env_required(name):
    value = os.environ.get(name)
    
    if value is None or value.strip() == "":
        raise ImproperlyConfigured(f'The "{name}" environment variable is invalid.')

    return value
