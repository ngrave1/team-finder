from django.http import HttpResponse


def placeholder(request, **kwargs):
    return HttpResponse("-", status=501)
