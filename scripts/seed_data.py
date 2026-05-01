import os
import sys
import json
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'insighta.settings')
django.setup()

from profiles.models import Profile
from profiles.services import get_age_group

def seed():
    file_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'seed_profiles.json')
    
    print('Reading seed data from file...')
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Debug: Print the type and structure of the loaded data
        print(f"Data type: {type(data)}")
        print(f"Data content preview: {str(data)[:200]}")  
        # Handle different possible JSON structures
        if isinstance(data, list):
            profiles = data
        elif isinstance(data, dict):
        
            if 'profiles' in data:
                profiles = data['profiles']
            elif 'results' in data:
                profiles = data['results']
            else:
                if 'name' in data:
                    profiles = [data]
                else:
                    print(f"Unexpected dictionary structure. Keys: {list(data.keys())}")
                    return
        else:
            print(f"Unexpected data type: {type(data)}")
            return
            
    except FileNotFoundError:
        print(f"Error: seed_profiles.json not found at {file_path}")
        return
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON file: {e}")
        return
    
    print(f'Got {len(profiles)} profiles. Seeding...')
    inserted = 0
    skipped = 0
    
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
            print(f'Skipped {p.get("name", "unknown")}: {e}')
            skipped += 1
    
    print(f'Done. Inserted: {inserted}, Skipped: {skipped}')

if __name__ == '__main__':
    seed()