# NeuroAtlas Inventory

**A community-oriented registry for neuroanatomical, histological and tract-tracing collections.**

![Status](https://img.shields.io/badge/status-research%20prototype-orange)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Database](https://img.shields.io/badge/database-SQLite-blue)

## Overview

NeuroAtlas Inventory is a lightweight research software prototype designed to document distributed neuroanatomical collections and assess their potential for future digitization, harmonization and integration into multimodal brain atlases.

The initial focus is on macaque neuroanatomy, while the registry can accommodate material from other species. It aims to help laboratories identify existing experimental material, associated histological series, digital assets and opportunities for collaboration without requiring researchers to convert their data or adopt a particular software package.

Registration documents the existence of a collection; it does not imply consent to share material or data.

## Features

- Register, browse and edit collection-level records.
- Optionally document individual experimental cases linked to a collection.
- Record modalities, tracers, anatomical coverage, tissue preservation and labeling viability.
- Document digitization status, existing plots, 3D reconstructions, MRI, software, file formats and reference spaces.
- Record access conditions, integration interest and required technical support.
- Search and filter collections by text, modality and integration status.
- Export collection and case records as CSV or a combined JSON snapshot.
- Store records locally in a persistent SQLite database.

## Getting started

### Requirements

- Python 3.10 or later
- A modern web browser
- Git (optional, for cloning the repository)

No third-party Python packages, Node.js or separate database server are required.

### Run locally

Download the repository using **Code → Download ZIP**, extract it and open a terminal in the folder containing `server.py`. Alternatively, clone the repository using the URL provided by GitHub.

```bash
python server.py
```

On Windows, `py server.py` is an alternative; on macOS and Linux, use `python3 server.py` if necessary.

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. The database (`inventory.sqlite3`) is created automatically. No demonstration records are included. Stop the application with `Ctrl+C`.

## Usage

1. Register a collection. Only the collection name and institution are required.
2. Provide additional information where available. Unknown information can remain unspecified.
3. Browse the inventory and optionally register individual experimental cases. Each case code must be unique within its collection.
4. Export records for further analysis or review. CSV exports include protection against common spreadsheet formula interpretation; JSON preserves the original values.

Estimated case counts are not deduplicated across collections. Unspecified fields should not be interpreted as negative observations.

## Architecture

```mermaid
flowchart LR
    A[Browser: HTML, CSS, JavaScript] -->|HTTP / JSON| B[Python REST API]
    B --> C[(SQLite)]
    B --> D[CSV / JSON exports]
```

The database uses a one-to-many relationship between collections and experimental cases. Collection modalities are stored as a JSON list for simplicity.

```text
.
├── server.py           # HTTP server, API, validation and exports
├── schema.sql          # SQLite schema
├── static/
│   ├── index.html      # Browser interface
│   ├── style.css       # Visual styling
│   └── app.js          # Forms, search and API interactions
├── .gitignore          # Excludes local data and development files
└── README.md
```

### API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET / POST | `/api/collections` | List / create collections |
| PUT | `/api/collections/{id}` | Update collection |
| GET / POST | `/api/cases` | List / create cases |
| PUT | `/api/cases/{id}` | Update case |
| GET | `/api/modalities` | List supported modalities |
| GET | `/api/collections.csv` | Export collections |
| GET | `/api/cases.csv` | Export cases |
| GET | `/api/export.json` | Export complete inventory |

### Configuration and backups

The optional `PORT` environment variable sets the local HTTP port (default: 8000). `INVENTORY_DB` sets the database file path (default: `inventory.sqlite3` next to `server.py`). The parent directory of a custom database path must exist.

To back up the database, stop the server and copy the SQLite file to a secure location. Do not commit the database, real collection exports or personal contact information to GitHub.

## Scientific scope and roadmap

The registry is intended as an initial inventory, not as a replacement for existing connectivity databases or atlas infrastructures such as CoCoMac, MEBRAINS or EBRAINS.

Potential future development:

- [ ] Community review of minimum metadata requirements and controlled vocabularies.
- [ ] Evaluation of compatibility with existing standards, including BIDS, openMINDS and OME.
- [ ] More detailed documentation of histological series, injections and digital assets.
- [ ] Import and conversion of existing laboratory inventories.
- [ ] Authentication, contributor permissions and submission review.
- [ ] Persistent institutional hosting, secure backups and data governance.
- [ ] Links to existing repositories, atlas resources and registration workflows.

These are proposed directions, not implemented capabilities or commitments by participating institutions.

## Current limitations and deployment

This version is a **local research demonstrator**, not a production-ready public service. The server binds to `127.0.0.1`. It does not provide authentication, authorization, moderation, audit trails, duplicate-collection detection, a deletion interface or private/public field separation. Contact details and access notes are included in exports. It does not upload scientific images, perform atlas registration or validate against BIDS or openMINDS.

Do not expose the current server directly to the internet or collect real third-party contact details without appropriate governance and permission. Public deployment requires security and privacy controls, HTTPS-compatible request handling, persistent storage, backups and a production-ready server. GitHub hosts the source code; GitHub Pages alone cannot run the Python backend or SQLite database.

## Contributing

Feedback on the scientific scope, metadata fields, usability, data standards and interoperability is welcome. GitHub Issues can be used to suggest improvements or report problems, and pull requests can propose code changes. Please use synthetic examples and do not include unpublished data, personal details or restricted collection information in public issues or commits.

## License and attribution

A software license has not yet been selected. Public visibility of the repository does not itself grant permission to reuse, modify or redistribute its contents. A license and project attribution policy should be agreed before wider distribution. Scientific data and collection access remain subject to separate permissions.
