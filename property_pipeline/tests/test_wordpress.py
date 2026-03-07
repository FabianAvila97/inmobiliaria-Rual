"""
Tests para el módulo de WordPress.

Nota: Los tests de integración requieren conexión real a WP.
Estos tests verifican lógica interna sin llamadas HTTP.
"""

import json
import tempfile
from pathlib import Path

import pytest
from models.schemas import ACFFieldInfo, ACFSchema, StructuredPropertyData
from wordpress.acf_inspector import ACFInspector


class TestACFInspector:
    """Tests para el inspector ACF."""

    def setup_method(self):
        # No inicializar con cliente real
        self.inspector = ACFInspector.__new__(ACFInspector)
        self.inspector._client = None
        self.inspector._cached_schema = None

    def test_known_field_map_has_expected_fields(self):
        """Verificar que el mapa de campos conocidos incluye los del PHP."""
        expected = ["price", "location", "status", "tipo", "recamaras", "banos"]
        for field in expected:
            assert field in ACFInspector.KNOWN_FIELD_MAP

    def test_infer_type_string(self):
        assert self.inspector._infer_type("hello") == "text"
        assert self.inspector._infer_type("a" * 300) == "textarea"

    def test_infer_type_number(self):
        assert self.inspector._infer_type(42) == "number"
        assert self.inspector._infer_type(3.14) == "number"

    def test_infer_type_boolean(self):
        assert self.inspector._infer_type(True) == "true_false"

    def test_infer_type_list(self):
        assert self.inspector._infer_type(["url1", "url2"]) == "gallery"

    def test_build_from_known_fields(self):
        schema = self.inspector._build_from_known_fields()
        assert schema.cpt_slug == "propiedad"
        assert len(schema.fields) > 0
        assert schema.inspection_method == "known_php_fields"

        field_names = [f.field_name for f in schema.fields]
        assert "price" in field_names
        assert "recamaras" in field_names

    def test_map_extracted_data_only_existing_fields(self):
        """Solo mapea campos que existen en el esquema."""
        schema = ACFSchema(
            cpt_slug="propiedad",
            fields=[
                ACFFieldInfo(field_name="price", field_type="text", meta_keys=["price", "precio"]),
                ACFFieldInfo(field_name="location", field_type="text", meta_keys=["location", "ubicacion"]),
            ],
        )

        extracted = {
            "precio": "2850000",
            "ubicacion": "Guadalajara",
            "campo_que_no_existe": "valor",
        }

        mapped = self.inspector.map_extracted_data(extracted, schema)

        assert "price" in mapped
        assert "location" in mapped
        assert "campo_que_no_existe" not in mapped
