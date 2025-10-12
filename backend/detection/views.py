from django.shortcuts import render

# Create your views here.
from rest_framework.response import Response
from rest_framework.decorators import api_view

from django.http import HttpResponse

@api_view(['GET'])
def test_api(request):
    return Response({"message": "Django backend working successfully!"})
