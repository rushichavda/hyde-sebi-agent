# Golden Dataset - Ground Truth Annotations

This directory contains manually annotated ground truth references for evaluating the SEBI Reference Extraction Agent.

## Annotation Methodology

1. **Selection**: Selected 3 circulars with diverse content and reference patterns
2. **Manual Review**: Manually read each PDF and identified all references
3. **Verification**: Cross-checked annotations against actual PDF content (Feb 22, 2026)
4. **Documentation**: Recorded reference type, title, and page number for each

## Annotated Circulars

1. **1757430792935.pdf** - AIF Co-investment Framework (3 pages, 7 references)
2. **1767785053772.pdf** - Extension of Distributor Incentives Timeline (2 pages, 5 references)
3. **1759232056254.pdf** - Algo Trading Timeline Extension (3 pages, 6 references)

## Annotation Format

Each annotation file (`<filename>.json`) contains:
```json
{
  "filename": "1757430792935.pdf",
  "total_pages": 3,
  "annotated_by": "Manual Review",
  "annotated_date": "2026-02-22",
  "references": [
    {
      "reference_type": "regulation|circular|act|section|master_circular",
      "title": "Full title or identifier",
      "page_number": 1
    }
  ]
}
```

## Quality Standards

- All references explicitly mentioned in the circular are included
- Page numbers are 1-indexed
- Reference types follow the agent's classification scheme
- Titles are extracted exactly as they appear in the document
- Annotations verified against actual PDF content (not inferred)
