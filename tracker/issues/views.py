from django.shortcuts import render
from django.views.decorators.http import require_GET

# Create your views here.

@require_GET
def issue_list(request):
    context = {
        'issues': []
    }

    return render(request, 'issues/issue_list.html', context)
