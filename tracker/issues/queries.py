
from issues.models import Issue, Project

def create_issue(project, reporter, title, *, labels=(), **fields):
    issue = Issue(project=project, reporter=reporter, title=title, **fields)
    issue.save()

    issue.labels.add(*labels)

    return issue

def search_issues(*, project=None, status=None, assignee=None, text=None):
    query = Issue.objects.all()

    if project is not None:
        query = query.filter(project=project)
    
    if status is not None:
        query = query.filter(status=status)
        
    if assignee is not None:
        query = query.filter(assignee=assignee)
        
    if text is not None:
        query = query.filter(title__icontains=text)
    
    return query

def open_issue_count(project: Project):
    return project.issues.open().count()

def has_overdue_issues(project: Project):
    return project.issues.overdue().exists()

def latest_issue(project: Project):
    try:
        return project.issues.latest('created_at')
    except Issue.DoesNotExist:
        return None

def assigned_titles(user):
    return list(user.assigned_issues \
            .open() \
            .order_by('-priority', 'created_at') \
            .values_list('title', flat=True))

def projects_using_label(name):
    return Project.objects.filter(issues__labels__name=name).distinct()
