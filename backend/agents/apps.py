from django.apps import AppConfig


class AgentsConfig(AppConfig):
    name = 'agents'

    def ready(self):
        # Tracing (Phase 3): when LangSmith tracing is on, upload with Windows' trusted certificates.
        from .tracing import use_system_certificates_for_tracing

        use_system_certificates_for_tracing()
