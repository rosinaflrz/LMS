def google_provider_enabled(request):
    try:
        from allauth.socialaccount.models import SocialApp
        return {
            'google_provider_enabled': SocialApp.objects.filter(provider='google').exists()
        }
    except Exception:
        return {'google_provider_enabled': False}

