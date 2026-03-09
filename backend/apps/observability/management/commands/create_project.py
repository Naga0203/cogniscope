from django.core.management.base import BaseCommand, CommandError

from apps.observability.models import IngestAPIKey, Project


class Command(BaseCommand):
    help = "Creates or updates a project and prints a newly generated API key."

    def add_arguments(self, parser):
        parser.add_argument("--name", required=True, help="Human-readable project name")
        parser.add_argument("--slug", required=True, help="Project slug used for API identity")
        parser.add_argument("--description", default="", help="Project description")
        parser.add_argument("--key-name", default="default", help="API key label")

    def handle(self, *args, **options):
        project, created = Project.objects.get_or_create(
            slug=options["slug"],
            defaults={
                "name": options["name"],
                "description": options["description"],
            },
        )

        if not created and options["name"]:
            project.name = options["name"]
            project.description = options["description"]
            project.save(update_fields=["name", "description", "updated_at"])

        try:
            _, raw_key = IngestAPIKey.create_for_project(project=project, name=options["key_name"])
        except Exception as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(self.style.SUCCESS("Project ready."))
        self.stdout.write(f"slug: {project.slug}")
        self.stdout.write(f"api_key: {raw_key}")