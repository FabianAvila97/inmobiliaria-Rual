"""
Fixtures compartidos para tests.
"""

import pytest


@pytest.fixture
def sample_facebook_text():
    """Texto de ejemplo de una publicación de Facebook."""
    return """
    ¡Se vende hermosa casa en Col. Providencia! 🏡

    📍 Col. Providencia, Guadalajara, Jalisco

    🏠 Características:
    - 3 recámaras
    - 2.5 baños
    - 2 estacionamientos
    - 180 m² de construcción
    - 250 m² de terreno
    - Cocina integral
    - Cuarto de servicio

    💰 $2,850,000 MXN

    📞 Contacto: 33 1234 5678
    ¡No dejes pasar esta oportunidad!
    """


@pytest.fixture
def sample_facebook_text_renta():
    """Texto de ejemplo de renta."""
    return """
    Se renta departamento amueblado en Zapopan.

    Fracc. Puerta de Hierro
    2 recámaras, 1 baño, 1 cajón de estacionamiento
    90m2 de construcción

    Renta mensual: $18,500/mes

    Incluye mantenimiento.
    """
