from app.ingest import chunk_pages
from app.comparison import compare_requirements
from app.db import password_hash, verify_password


def test_chunking_preserves_page_reference_and_text():
    chunks = chunk_pages(
        [("p. 7", "03 30 00", "Concrete columns require 4000 psi at 28 days.")],
        size=20,
        overlap=4,
    )
    assert chunks and chunks[0][0] == "p. 7" and "Concrete" in chunks[0][2]


def test_comparison_flags_same_scope_different_values_without_governing_choice():
    result = compare_requirements(
        "Parking structure columns require 4,000 psi.",
        "Parking structure columns require 5,000 psi.",
    )
    assert result["conflict"] is True
    assert "Human review" in result["uncertainty"]


def test_password_storage_is_not_plaintext():
    encoded = password_hash("LocalDemo123")
    assert (
        encoded != "LocalDemo123"
        and verify_password("LocalDemo123", encoded)
        and not verify_password("wrong", encoded)
    )
