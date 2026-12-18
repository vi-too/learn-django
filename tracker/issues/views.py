from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_GET

from issues.models import Issue

# Create your views here.

@require_GET
def issue_list(request):
    context = {
        'issues': Issue.objects.open()
    }

    return render(request, 'issues/issue_list.html', context)

@require_GET
def issue_detail(request, pk):
    issue = get_object_or_404(Issue, pk=pk)
    
    return render(request, 'issues/issue_detail.html', { 'issue': issue })
