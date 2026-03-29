import json
from pathlib import Path
from django.core.management.base import BaseCommand
from django.conf import settings
from maps.models import Position, Callout


class Command(BaseCommand):
    help = "Carga las posiciones y callouts iniciales desde los archivos JSON en /data/"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Borra y recarga todo")

    def handle(self, *args, **options):
        data_dir = settings.DATA_DIR
        json_files = list(data_dir.glob("*.json"))

        if not json_files:
            self.stderr.write(f"No se encontraron archivos JSON en {data_dir}")
            return

        for json_path in sorted(json_files):
            map_name = json_path.stem  # e.g. "dust2"
            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)

            if options["reset"]:
                Position.objects.filter(map_name=map_name).delete()
                self.stdout.write(f"  Reseteado: {map_name}")

            positions_loaded = 0
            callouts_loaded = 0

            for pos_data in data.get("positions", []):
                pos_id = pos_data["id"]
                position, created = Position.objects.get_or_create(
                    id=pos_id,
                    defaults={
                        "map_name": map_name,
                        "x": pos_data["x"],
                        "y": pos_data["y"],
                        "zoom_x": pos_data.get("zoom_x", pos_data["x"]),
                        "zoom_y": pos_data.get("zoom_y", pos_data["y"]),
                        "zoom_scale": pos_data.get("zoom_scale", 3.0),
                    }
                )

                if created:
                    positions_loaded += 1

                for callout_name in pos_data.get("callouts", []):
                    _, c_created = Callout.objects.get_or_create(
                        position=position,
                        name=callout_name
                    )
                    if c_created:
                        callouts_loaded += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"[{map_name}] {positions_loaded} posiciones, {callouts_loaded} callouts cargados."
                )
            )
