import csv, io
from concurrent.futures import ThreadPoolExecutor
from django.http import HttpResponse
from django.db.models import Q
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Profile
from .serializers import ProfileSerializer
from .services import fetch_genderize, fetch_agify, fetch_nationalize, get_age_group, get_top_country
from .nlp import parse_query

class IsAdminRole(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role == 'admin'

class IsAdminOrAnalyst(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role in ('admin', 'analyst')

def apply_filters(qs, params):
    if params.get('gender'):
        qs = qs.filter(gender__iexact=params['gender'])
    if params.get('age_group'):
        qs = qs.filter(age_group__iexact=params['age_group'])
    if params.get('country_id'):
        qs = qs.filter(country_id__iexact=params['country_id'])
    if params.get('min_age'):
        qs = qs.filter(age__gte=int(params['min_age']))
    if params.get('max_age'):
        qs = qs.filter(age__lte=int(params['max_age']))
    if params.get('min_gender_probability'):
        qs = qs.filter(gender_probability__gte=float(params['min_gender_probability']))
    if params.get('min_country_probability'):
        qs = qs.filter(country_probability__gte=float(params['min_country_probability']))
    return qs

def apply_sort(qs, params):
    VALID_FIELDS = {'age', 'created_at', 'gender_probability'}
    sort_by = params.get('sort_by', 'created_at')
    order   = params.get('order', 'asc')
    if sort_by not in VALID_FIELDS:
        sort_by = 'created_at'
    prefix = '-' if order.lower() == 'desc' else ''
    return qs.order_by(f'{prefix}{sort_by}')

def paginate(qs, params, base_url):
    page  = max(1, int(params.get('page', 1)))
    limit = min(50, max(1, int(params.get('limit', 10))))
    total = qs.count()
    total_pages = (total + limit - 1) // limit
    start = (page - 1) * limit
    data  = qs[start:start + limit]

    def link(p):
        return f'{base_url}?page={p}&limit={limit}'

    return {
        'total': total,
        'total_pages': total_pages,
        'page': page,
        'limit': limit,
        'links': {
            'self': link(page),
            'next': link(page + 1) if page < total_pages else None,
            'prev': link(page - 1) if page > 1 else None,
        },
        'data': data,
    }

@api_view(['GET', 'POST'])
def profiles_list_create(request):
    if request.method == 'GET':
        if request.user.role not in ('admin', 'analyst'):
            return Response({'status': 'error', 'message': 'Insufficient permissions'}, status=403)
        qs = apply_filters(Profile.objects.all(), request.GET)
        qs = apply_sort(qs, request.GET)
        result = paginate(qs, request.GET, '/api/profiles')
        return Response({
            'status': 'success',
            **{k: v for k, v in result.items() if k != 'data'},
            'data': ProfileSerializer(result['data'], many=True).data,
        })

    # POST — admin only
    if request.user.role != 'admin':
        return Response({'status': 'error', 'message': 'Insufficient permissions'}, status=403)

    name = request.data.get('name', '').strip()
    if not name:
        return Response({'status': 'error', 'message': 'Name is required'}, status=400)

    existing = Profile.objects.filter(name__iexact=name).first()
    if existing:
        return Response({'status': 'success', 'message': 'Profile already exists', 'data': ProfileSerializer(existing).data})

    try:
        with ThreadPoolExecutor() as pool:
            g_future = pool.submit(fetch_genderize, name)
            a_future = pool.submit(fetch_agify, name)
            n_future = pool.submit(fetch_nationalize, name)
            gender_data     = g_future.result()
            agify_data      = a_future.result()
            nationalize_data = n_future.result()
    except ValueError as e:
        return Response({'status': 'error', 'message': str(e)}, status=502)

    top_country = get_top_country(nationalize_data['countries'])
    profile = Profile.objects.create(
        name=name.lower(),
        gender=gender_data['gender'],
        gender_probability=gender_data['gender_probability'],
        sample_size=gender_data['sample_size'],
        age=agify_data['age'],
        age_group=get_age_group(agify_data['age']),
        country_id=top_country['country_id'],
        country_name=top_country.get('name', ''),
        country_probability=top_country['probability'],
    )
    return Response({'status': 'success', 'data': ProfileSerializer(profile).data}, status=201)

@api_view(['GET'])
def profiles_search(request):
    if request.user.role not in ('admin', 'analyst'):
        return Response({'status': 'error', 'message': 'Insufficient permissions'}, status=403)

    q = request.GET.get('q', '').strip()
    if not q:
        return Response({'status': 'error', 'message': 'Missing or empty query parameter: q'}, status=400)

    filters = parse_query(q)
    if not filters:
        return Response({'status': 'error', 'message': 'Unable to interpret query'}, status=400)

    qs = Profile.objects.all()
    qs = apply_filters(qs, filters)
    qs = qs.order_by('created_at')
    result = paginate(qs, request.GET, '/api/profiles/search')
    return Response({
        'status': 'success',
        **{k: v for k, v in result.items() if k != 'data'},
        'data': ProfileSerializer(result['data'], many=True).data,
    })

@api_view(['GET'])
def profiles_export(request):
    if request.user.role not in ('admin', 'analyst'):
        return Response({'status': 'error', 'message': 'Insufficient permissions'}, status=403)

    qs = apply_filters(Profile.objects.all(), request.GET)
    qs = apply_sort(qs, request.GET)

    from django.utils.timezone import now
    ts = now().strftime('%Y-%m-%dT%H-%M-%S')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="profiles_{ts}.csv"'

    writer = csv.writer(response)
    writer.writerow(['id','name','gender','gender_probability','age','age_group','country_id','country_name','country_probability','created_at'])
    for p in qs:
        writer.writerow([p.id, p.name, p.gender, p.gender_probability, p.age, p.age_group, p.country_id, p.country_name, p.country_probability, p.created_at.isoformat()])
    return response

@api_view(['GET', 'DELETE'])
def profile_detail(request, pk):
    try:
        profile = Profile.objects.get(pk=pk)
    except Profile.DoesNotExist:
        return Response({'status': 'error', 'message': 'Profile not found'}, status=404)

    if request.method == 'GET':
        if request.user.role not in ('admin', 'analyst'):
            return Response({'status': 'error', 'message': 'Insufficient permissions'}, status=403)
        return Response({'status': 'success', 'data': ProfileSerializer(profile).data})

    if request.user.role != 'admin':
        return Response({'status': 'error', 'message': 'Insufficient permissions'}, status=403)
    profile.delete()
    return HttpResponse(status=204)