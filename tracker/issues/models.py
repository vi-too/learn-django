from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.conf import settings

# Create your models here.

class Project(models.Model):
    class Meta:
        ordering = ["name"]

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('projects:detail', kwargs={'slug': self.slug})

class Label(models.Model):
    class Meta:
        ordering = ["name"]

    name = models.CharField(max_length=50, unique=True)
    
    def __str__(self):
        return self.name

class IssueQuerySet(models.QuerySet):
    def open(self):
        return self.filter(status__in=Issue.OPEN_REP)

    def overdue(self):
        return self.open().filter(due_date__lt=timezone.localdate())

    def with_related(self):
        return self.select_related('project', 'reporter', 'assignee').prefetch_related('labels')

class Issue(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In progress"
        CLOSED = "closed", "Closed"

    class Priority(models.IntegerChoices):
        LOW = 1, "Low"
        MEDIUM = 2, "Medium"
        HIGH = 3, "High"
        
    class Meta:
        constraints = [models.CheckConstraint(
            name="check_bounds",
            condition=Q(priority__gte=1) & Q(priority__lte=3)
        )]
        ordering = ["-created_at"]

    OPEN_REP = (Status.OPEN, Status.IN_PROGRESS)

    objects = IssueQuerySet.as_manager()

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="issues")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=11, choices=Status, default=Status.OPEN)
    priority = models.PositiveSmallIntegerField(choices=Priority, default=Priority.MEDIUM)
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reported_issues")
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_issues")
    labels = models.ManyToManyField("Label", related_name="issues", blank=True)
    due_date = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    votes = models.PositiveIntegerField(default=0)

    @property
    def is_overdue(self):
        return self.due_date is not None and self.due_date < timezone.localdate() and self.status != self.Status.CLOSED

    def get_absolute_url(self):
        return reverse("issues:detail", kwargs={"pk": self.pk})

    def __str__(self: Issue):
        return "#%d %s" % (self.pk or 0, self.title)
