from django.shortcuts import render
from django.views.decorators.http import require_GET
from django.http import JsonResponse
from django.db import connection
from django.db.utils import DatabaseError

@require_GET
def home(request):
    return render(request, "home.html")

@require_GET
def health(request):
    response = {
        'status': 'ok',
        'database': 'ok'
    }
    http_status = 200
    
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        response['status'] = 'error'
        response['database'] = 'error'
        http_status = 503
    
    return JsonResponse(response, status=http_status)

