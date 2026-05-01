import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'insighta.settings')
django.setup()

from django.core.management import call_command
call_command('collectstatic', '--noinput')
call_command('migrate', '--noinput')