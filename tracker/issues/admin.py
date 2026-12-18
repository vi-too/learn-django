from django.contrib import admin
from issues.models import Label, Issue, Project

# Register your models here.
@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):
    list_display = ["title", "project", "status", "priority", "assignee"]
    list_filter = ["status", "priority", "project"]
    search_fields = ["title"]

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ["name"]}

admin.site.register(Label)
