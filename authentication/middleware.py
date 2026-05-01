from django.http import JsonResponse

EXCLUDED_PATHS = ['/auth/', '/health', '/static/', '/']

class ApiVersionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith('/api/'):
            version = request.headers.get('X-Api-Version') or request.headers.get('X-API-Version')
            if not version:
                return JsonResponse({'status': 'error', 'message': 'API version header required'}, status=400)
        return self.get_response(request)