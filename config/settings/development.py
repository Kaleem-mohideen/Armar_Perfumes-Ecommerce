# """Local development settings."""
# from .base import *  # noqa: F401,F403
# from .base import env_bool

# DEBUG = env_bool("DEBUG", True)

# # Print e-mails (password reset, order confirmation…) to the console.
# EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# INTERNAL_IPS = ["127.0.0.1"]


"""Local development settings."""
from .base import *  # noqa: F401,F403
from .base import env_bool, env_list

DEBUG = env_bool("DEBUG", True)

ALLOWED_HOSTS = env_list(
    "ALLOWED_HOSTS",
    "127.0.0.1,localhost",
)

CSRF_TRUSTED_ORIGINS = env_list(
    "CSRF_TRUSTED_ORIGINS",
)

# Print emails to the console during development.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

INTERNAL_IPS = ["127.0.0.1"]

# Do not force HTTPS redirects locally.
SECURE_SSL_REDIRECT = False

# Temporary media serving for local demonstrations only.
SERVE_MEDIA = True
