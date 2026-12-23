from datetime import timedelta
from django.db import transaction
from django.db.models import F, Q, Count, QuerySet, Sum
from django.utils import timezone
from django.contrib.auth import get_user_model

from issues.models import Issue, Project

@transaction.atomic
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
    return list(user.assigned_issues
            .open()
            .order_by('-priority', 'created_at')
            .values_list('title', flat=True))

def projects_using_label(name):
    return Project.objects.filter(issues__labels__name=name).distinct()

def upvote(issue: Issue) -> int: 
    issue.votes = F("votes") + 1
    issue.save(update_fields=["votes"])

    return issue.votes

def close_stale_issues(project: Project, *, days: int) -> int:
    return Issue.objects.open() \
            .filter(project=project, updated_at__lte=timezone.now() - timedelta(days=days)) \
            .update(status=Issue.Status.CLOSED, updated_at=timezone.now())

def project_summaries():
    open_q = Q(issues__status__in=Issue.OPEN_REP)
    overdue_q = open_q & Q(issues__due_date__lt=timezone.localdate())

    return Project.objects.annotate(
                open_count=Count("issues", filter=open_q),
                overdue_count=Count("issues", filter=overdue_q)
            ).order_by('-open_count', "name")

def user_workload() -> QuerySet:
    return get_user_model().objects.annotate(
            reported_count=Count("reported_issues", distinct=True),
            open_assigned_count=Count("assigned_issues", distinct=True, filter=Q(assigned_issues__status__in=Issue.OPEN_REP))
        ).order_by('username')

def issue_stats(project: Project) -> dict[str,int]:
    open_q = Q(status__in=Issue.OPEN_REP)
    overdue_q = open_q & Q(due_date__lt=timezone.localdate())

    result = project.issues.aggregate(
        total=Count("pk"),
        open=Count("pk", filter=open_q),
        overdue=Count("pk", filter=overdue_q),
        votes=Sum("votes", default=0)
    )

    return result

@transaction.atomic
def take_next_issue(user, project: Project):
    issue: Issue | None = Issue.objects.open().filter(project=project, assignee__isnull=True).order_by('-priority', 'created_at').select_for_update(skip_locked=True).first()

    if issue is None:
        return issue
    
    issue.assignee = user
    issue.status = Issue.Status.IN_PROGRESS
    issue.save(update_fields=['updated_at', 'assignee', 'status'])

    return issue
