# Property Pipeline

Herramienta interna para automatizar la publicación de propiedades desde Facebook hacia WordPress.

## Inicio Rápido

```bash
cd property_pipeline
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env  # Editar con tus credenciales
python main.py
```

Abre http://localhost:8000 para acceder al dashboard.

## Documentación

Ver [ARCHITECTURE.md](ARCHITECTURE.md) para el documento técnico completo.
