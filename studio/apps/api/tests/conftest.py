import os

# Los tests nunca tocan la base local privada (data/inmopilot.db): usan una base en memoria.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ.setdefault("ALLOW_SIGNUP", "false")
