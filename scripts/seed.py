import os, sys, json
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'insighta.settings')
django.setup()

import requests
from profiles.models import Profile
from profiles.services import get_age_group

SEED_URL = 'PASTE_SEED_URL_HERE'

def seed():
    print('Fetching seed data...')
    profiles = requests.get(SEED_URL).json()
    print(f'Got {len(profiles)} profiles. Seeding...')
    inserted = 0
    skipped  = 0
    for p in profiles:
        try:
            Profile.objects.get_or_create(
                name=p['name'],
                defaults={
                    'gender':              p.get('gender', ''),
                    'gender_probability':  p.get('gender_probability', 0),
                    'sample_size':         p.get('sample_size', 0),
                    'age':                 p.get('age', 0),
                    'age_group':           p.get('age_group') or get_age_group(p.get('age', 0)),
                    'country_id':          p.get('country_id', ''),
                    'country_name':        p.get('country_name', ''),
                    'country_probability': p.get('country_probability', 0),
                }
            )
            inserted += 1
        except Exception as e:
            print(f'Skipped {p["name"]}: {e}')
            skipped += 1
    print(f'Done. Inserted: {inserted}, Skipped: {skipped}')

if __name__ == '__main__':
    seed()