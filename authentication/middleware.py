from django.http import JsonResponse

EXCLUDED_PATHS = [
    '/auth/',      
    '/health',     
    '/static/',    
    '/',          
    '/dashboard',  
    '/login',     
    '/api/docs',   
]

class ApiVersionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
      
        print(f"Middleware checking path: {request.path}")
        
        #
        for path in EXCLUDED_PATHS:
            if request.path.startswith(path):
                print(f"Skipping version check for: {request.path}")
                return self.get_response(request)
        

        if request.path.startswith('/api/'):
            version = request.headers.get('X-Api-Version') or request.headers.get('X-API-Version')
            if not version:
                print(f"Missing API version header for: {request.path}")
                return JsonResponse({'status': 'error', 'message': 'API version header required'}, status=400)
            print(f"API version {version} accepted for: {request.path}")
        
        return self.get_response(request)