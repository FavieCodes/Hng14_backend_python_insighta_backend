import requests

def get_age_group(age):
    if age <= 12:  return 'child'
    if age <= 19:  return 'teenager'
    if age <= 59:  return 'adult'
    return 'senior'

def get_top_country(countries):
    if not countries:
        return None
    return max(countries, key=lambda c: c['probability'])

def fetch_genderize(name):
    r = requests.get(f'https://api.genderize.io?name={name}')
    data = r.json()
    if not data.get('gender') or data.get('count', 0) == 0:
        raise ValueError('Genderize returned an invalid response')
    return {'gender': data['gender'], 'gender_probability': data['probability'], 'sample_size': data['count']}

def fetch_agify(name):
    r = requests.get(f'https://api.agify.io?name={name}')
    data = r.json()
    if data.get('age') is None:
        raise ValueError('Agify returned an invalid response')
    return {'age': data['age']}

def fetch_nationalize(name):
    r = requests.get(f'https://api.nationalize.io?name={name}')
    data = r.json()
    if not data.get('country'):
        raise ValueError('Nationalize returned an invalid response')
    return {'countries': data['country']}