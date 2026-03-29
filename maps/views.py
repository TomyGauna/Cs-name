from django.db import IntegrityError
from django.http import JsonResponse
from django.views import View
from django.views.generic import TemplateView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Position, Callout, Vote
from .serializers import PositionSerializer


MAPS = [
    {"id": "dust2",   "display_name": "Dust II",  "image": "/static/maps/dust2.jpg"},
    {"id": "mirage",  "display_name": "Mirage",   "image": "/static/maps/mirage.jpg"},
    {"id": "inferno", "display_name": "Inferno",  "image": "/static/maps/inferno.jpg"},
    {"id": "nuke",    "display_name": "Nuke",     "image": "/static/maps/nuke.jpg"},
    {"id": "ancient", "display_name": "Ancient",  "image": "/static/maps/ancient.jpg"},
    {"id": "anubis",  "display_name": "Anubis",   "image": "/static/maps/anubis.jpg"},
    {"id": "vertigo", "display_name": "Vertigo",  "image": "/static/maps/vertigo.jpg"},
]


class MapListView(APIView):
    def get(self, request):
        return Response(MAPS)


class MapPositionsView(APIView):
    def get(self, request, map_name):
        fingerprint = request.GET.get("fp", "")
        positions = Position.objects.filter(map_name=map_name).prefetch_related("callouts__votes")
        serializer = PositionSerializer(positions, many=True, context={"fingerprint": fingerprint})
        return Response(serializer.data)


class SuggestCalloutView(APIView):
    def post(self, request, position_id):
        name = request.data.get("name", "").strip()
        fingerprint = request.data.get("fingerprint", "").strip()

        if not name or len(name) > 100:
            return Response({"error": "Nombre inválido."}, status=status.HTTP_400_BAD_REQUEST)
        if not fingerprint or len(fingerprint) != 64:
            return Response({"error": "Fingerprint inválido."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            position = Position.objects.get(pk=position_id)
        except Position.DoesNotExist:
            return Response({"error": "Posición no encontrada."}, status=status.HTTP_404_NOT_FOUND)

        callout = Callout.objects.create(position=position, name=name)
        return Response({"id": callout.id, "name": callout.name, "votes": 0, "user_voted": False},
                        status=status.HTTP_201_CREATED)


class VoteView(APIView):
    def post(self, request, callout_id):
        fingerprint = request.data.get("fingerprint", "").strip()

        if not fingerprint or len(fingerprint) != 64:
            return Response({"error": "Fingerprint inválido."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            callout = Callout.objects.get(pk=callout_id)
        except Callout.DoesNotExist:
            return Response({"error": "Callout no encontrado."}, status=status.HTTP_404_NOT_FOUND)

        # Un fingerprint solo puede votar un callout por posición
        position = callout.position
        existing_vote = Vote.objects.filter(
            fingerprint=fingerprint,
            callout__position=position
        ).first()

        if existing_vote:
            if existing_vote.callout_id == callout_id:
                # Ya votó este mismo → toggle off
                existing_vote.delete()
                return Response({"voted": False, "votes": callout.votes.count()})
            else:
                # Cambiar voto: borrar el anterior y crear nuevo
                existing_vote.delete()

        Vote.objects.create(callout=callout, fingerprint=fingerprint)
        return Response({"voted": True, "votes": callout.votes.count()})


class FrontendView(View):
    def get(self, request):
        from django.shortcuts import render
        return render(request, "index.html")
