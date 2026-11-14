from django.http import HttpResponse


def placeholder():
    return HttpResponse("-", status=501)
