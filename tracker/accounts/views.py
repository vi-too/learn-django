from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET
from django.contrib.auth import get_user_model

# Create your views here.

@require_GET
def get_user_profile(request, username):
    user = get_object_or_404(get_user_model(), username=username)
    context = {
        'profile_user': user
    }
    
    return render(request, "accounts/profile.html", context)
