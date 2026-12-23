from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_GET

from issues.models import Issue, Project
from issues.queries import issue_stats

# Create your views here.

@require_GET
def issue_list(request):
    context = {
        'issues': Issue.objects.open().with_related()
    }

    return render(request, 'issues/issue_list.html', context)

@require_GET
def issue_detail(request, pk):
    issue = get_object_or_404(Issue.objects.with_related(), pk=pk)
    
    return render(request, 'issues/issue_detail.html', { 'issue': issue })

@require_GET
def project_detail(request, slug):
    project = get_object_or_404(Project, slug=slug)
    issue_stats_dict = issue_stats(project)
    issues = Issue.objects.open().filter(project=project)

    return render(request, "issues/project_detail.html", context={'project': project, 'stats': issue_stats_dict, 'issues': issues})
