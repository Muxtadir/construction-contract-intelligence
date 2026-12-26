from .models import Evidence

PROJECT = {
    "id": "bayview",
    "name": "Bayview Medical Center Expansion",
    "location": "Oakland, CA",
    "status": "Active",
    "fictional": True,
}

EVIDENCE = [
    Evidence(
        document_id="spec-033000",
        file_name="033000-Cast-in-Place-Concrete.pdf",
        revision="Rev 2",
        page_or_section="p. 7",
        section="03 30 00 §2.3.A",
        excerpt="Structural concrete for the parking structure columns shall have a minimum compressive strength of 4,000 psi at 28 days.",
    ),
    Evidence(
        document_id="structural-set",
        file_name="Structural Drawings - Foundation Set.pdf",
        revision="Rev 1",
        page_or_section="S-204",
        section="Foundation Schedule",
        excerpt="C5 / Parking Structure Column: f'c = 5,000 psi. Coordinate reinforcing with Detail 7/S-512.",
    ),
    Evidence(
        document_id="addendum-02",
        file_name="Addendum 02 - Structural Clarifications.pdf",
        revision="Rev 0",
        page_or_section="p. 3",
        section="Question 12",
        excerpt="Addendum 02 does not revise the concrete strength shown in the Structural Drawings for parking structure columns.",
    ),
]
