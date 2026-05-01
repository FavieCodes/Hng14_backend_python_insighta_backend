import re

COUNTRY_MAP = {
    'nigeria': 'NG', 'ghana': 'GH', 'kenya': 'KE', 'angola': 'AO',
    'ethiopia': 'ET', 'south africa': 'ZA', 'egypt': 'EG',
    'morocco': 'MA', 'tanzania': 'TZ', 'uganda': 'UG',
    'cameroon': 'CM', 'senegal': 'SN', 'ivory coast': 'CI',
    'benin': 'BJ', 'togo': 'TG', 'rwanda': 'RW',
    'democratic republic of congo': 'CD', 'drc': 'CD', 'congo': 'CG',
    'usa': 'US', 'united states': 'US', 'uk': 'GB', 'united kingdom': 'GB',
    'france': 'FR', 'germany': 'DE', 'canada': 'CA', 'brazil': 'BR',
    'india': 'IN', 'china': 'CN', 'japan': 'JP', 'australia': 'AU',
}

def parse_query(q):
    if not q or not q.strip():
        return None

    text = q.lower().strip()
    filters = {}

    # Gender
    has_male   = bool(re.search(r'\bmales?\b', text))
    has_female = bool(re.search(r'\bfemales?\b', text))
    if has_male and not has_female:
        filters['gender'] = 'male'
    elif has_female and not has_male:
        filters['gender'] = 'female'

    # Age group
    if re.search(r'\b(children|child|kids?)\b', text):
        filters['age_group'] = 'child'
    elif re.search(r'\bteenagers?\b|\bteens?\b', text):
        filters['age_group'] = 'teenager'
    elif re.search(r'\badults?\b', text):
        filters['age_group'] = 'adult'
    elif re.search(r'\bseniors?\b|\belderly\b|\bold people\b', text):
        filters['age_group'] = 'senior'

    # "young" → 16–24
    if re.search(r'\byoung\b', text) and 'age_group' not in filters:
        filters['min_age'] = 16
        filters['max_age'] = 24

    # Explicit age expressions
    m = re.search(r'(?:above|over|older than)\s+(\d+)', text)
    if m: filters['min_age'] = int(m.group(1))

    m = re.search(r'(?:below|under|younger than)\s+(\d+)', text)
    if m: filters['max_age'] = int(m.group(1))

    m = re.search(r'between\s+(\d+)\s+and\s+(\d+)', text)
    if m:
        filters['min_age'] = int(m.group(1))
        filters['max_age'] = int(m.group(2))

    # Country — longest match first
    for country_name in sorted(COUNTRY_MAP, key=len, reverse=True):
        if country_name in text:
            filters['country_id'] = COUNTRY_MAP[country_name]
            break

    # Fallback: 2-letter ISO code
    if 'country_id' not in filters:
        m = re.search(r'(?:from|in)\s+([a-z]{2})\b', text)
        if m:
            filters['country_id'] = m.group(1).upper()

    return filters if filters else None