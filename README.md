
# NeuroAtlas Inventory

**A community-oriented registry for neuroanatomical, histological and tract-tracing collections.**

![Status](https://img.shields.io/badge/status-research%20prototype-orange)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Database](https://img.shields.io/badge/database-SQLite-blue)
![Deployment](https://img.shields.io/badge/deployment-Railway-purple)

---

## Overview

NeuroAtlas Inventory is a lightweight research software prototype designed to document distributed neuroanatomical collections and assess their potential for future digitization, harmonization and integration into multimodal brain atlases.

The initial focus is on macaque neuroanatomy, while the registry can accommodate material from other species.

Decades of neuroanatomical research have generated substantial collections of histological material, tract-tracing experiments, anatomical reconstructions and associated experimental data. However, much of this information remains distributed across laboratories, physical collections, publications and heterogeneous digital formats.

This initiative aims to facilitate the identification of existing experimental material and associated digital resources without requiring researchers to reorganize their collections, convert their data or adopt a particular software package.

Registration documents the existence of a collection. It does not imply consent to share scientific material or experimental data.

---

## Objectives

- Identify existing neuroanatomical collections.
- Document available experimental and histological material.
- Assess preservation and digitization status.
- Identify existing digital representations and metadata.
- Facilitate collaboration between contributing laboratories.
- Reduce technical barriers to scientific data integration.
- Support the reuse of existing experimental material.
- Evaluate opportunities for interoperability with existing research infrastructures.

---

## Scientific scope

The registry accommodates multiple scientific modalities, including:

| Modality | Description |
|---|---|
| Anterograde tracing | Axonal projections and terminal fields |
| Retrograde tracing | Neuronal populations of origin |
| Viral tracing | Viral-vector-based connectivity mapping |
| Cytoarchitecture | Nissl and other cell-body stains |
| Myeloarchitecture | Myelin and fiber organization |
| Immunohistochemistry | Protein and cellular phenotyping |
| Receptor autoradiography | Receptor distribution |
| Gene expression | In situ hybridization and molecular mapping |
| Golgi preparations | Neuronal morphology |
| MRI / DTI | Structural imaging and diffusion imaging |
| Electrophysiology | Experimental recordings |
| Lesions / perturbations | Anatomical and functional interventions |

Other experimental modalities can also be documented.

---

## Current features

- Collection-level registration.
- Experimental case-level registration.
- Editing of existing records.
- Searchable collection inventory.
- Filtering by scientific modality.
- Filtering by integration status.
- Collection and case statistics.
- Documentation of histological and digital assets.
- Documentation of access restrictions.
- CSV export.
- JSON export.
- Persistent SQLite database.
- Password-protected remote access.
- Railway-compatible deployment.
- Application health monitoring.

Only the collection name and institution are required when registering a collection.

Individual experimental cases can be documented progressively.

---

## Application architecture

The application uses a lightweight architecture without external Python dependencies.

```mermaid
flowchart TD

    A[Researcher] --> B[Web interface]

    B --> C[HTML CSS JavaScript]

    C -->|HTTP / JSON| D[Python REST API]

    D --> E[Input validation]

    D --> F[Authentication]

    D --> G[(SQLite database)]

    G --> H[Collections]

    G --> I[Experimental cases]

    D --> J[CSV exports]

    D --> K[JSON exports]

```

### Technology stack

| Component | Technology |
|---|---|
| Frontend | HTML5 |
| Styling | CSS3 |
| Client-side logic | JavaScript |
| Backend | Python |
| Database | SQLite |
| Communication | REST API / JSON |
| Authentication | HTTP Basic Authentication |
| Deployment | Railway |
| Version control | Git and GitHub |

No external Python packages are required.

---

## Project structure

```text
neuroatlas-inventory/
│
├── server.py
│   Python backend and REST API
│
├── schema.sql
│   SQLite database schema
│
├── static/
│   ├── index.html
│   ├── style.css
│   └── app.js
│
├── README.md
│
└── .gitignore
```

The SQLite database is generated automatically when the application is started.

Database files and private collection information should not be committed to GitHub.

---

## Database structure

The database distinguishes between collections and individual experimental cases.

A collection can contain multiple experimental cases.

```mermaid
erDiagram

    COLLECTIONS ||--o{ CASES : contains

    COLLECTIONS {

        int id PK
        string name
        string institution
        string country
        string custodian
        string species
        int estimated_cases
        string modalities
        string digitization
        string sharing

    }

    CASES {

        int id PK
        int collection_id FK
        string case_code
        string species
        string tracer
        string injection_site
        string survival_time
        string available_series

    }
```

The diagram illustrates the principal relational structure rather than every field in the database.

---

## Local installation

### Requirements

- Python 3.10 or later
- A modern web browser
- Git (optional)

### Clone the repository

```bash
git clone https://github.com/gian-chavez/neuroatlas-inventory.git
```

Navigate to the project directory:

```bash
cd neuroatlas-inventory
```

### Start the application

```bash
python server.py
```

On Windows, the following command can also be used:

```powershell
py server.py
```

On macOS or Linux:

```bash
python3 server.py
```

Open the application in your browser:

http://127.0.0.1:8000

The database will be created automatically:

```text
inventory.sqlite3
```

To stop the application, press:

```text
Ctrl + C
```

---

## Railway deployment

NeuroAtlas Inventory supports deployment using Railway.

GitHub stores the application source code, while Railway executes the Python backend and provides remote access to the application.

### 1. Create a Railway project

Visit:

https://railway.com/

Create a new project and select:

```text
Deploy from GitHub repository
```

Select the NeuroAtlas Inventory repository.

Use the `main` branch.

### 2. Configure the start command

Under the service deployment settings, configure:

```bash
python server.py
```

The root directory should contain:

```text
server.py
schema.sql
static/
```

If these files are located at the root of the repository, use:

```text
/
```

### 3. Configure persistent storage

Attach a Railway Volume to the application service.

Set the mount path to:

```text
/data
```

The SQLite database will be stored at:

```text
/data/inventory.sqlite3
```

The persistent volume separates database storage from the deployed application files.

This helps preserve database records across ordinary application redeployments.

### 4. Configure environment variables

Navigate to the Variables tab of the Railway application service.

Configure the following:

| Variable | Value |
|---|---|
| HOST | 0.0.0.0 |
| PORT | 8000 |
| INVENTORY_DB | /data/inventory.sqlite3 |
| INVENTORY_USER | admin |
| INVENTORY_PASSWORD | Your unique secure password |

An additional optional variable is:

| Variable | Description |
|---|---|
| INVENTORY_ORIGIN | Exact public HTTPS origin of the application |

For example:

```text
INVENTORY_ORIGIN=https://your-application.up.railway.app
```

Replace the example URL with the actual domain generated by Railway.

Do not store actual authentication credentials in the GitHub repository.

### 5. Configure public networking

Under:

```text
Settings
→ Networking
→ Public Networking
→ Generate Domain
```

Set the target port to:

```text
8000
```

Railway will generate a public HTTPS domain.

### 6. Configure the health check

Under deployment settings, configure the health check path:

```text
/health
```

A successful health check returns:

```json
{
    "status": "ok"
}
```

The health endpoint does not expose scientific inventory data.

### 7. Deploy

Apply the Railway configuration changes and deploy the application.

Expected deployment logs:

```text
Inventory running on 0.0.0.0:8000

Database: /data/inventory.sqlite3
```

Open the generated Railway domain.

The browser will request the configured username and password.

### 8. Verify persistence

Before collecting real scientific information:

1. Register a fictional test collection.
2. Verify that it appears in the inventory.
3. Redeploy the application.
4. Confirm that the test record remains available.

If the record disappears, verify the persistent volume configuration.

---

## Environment variables

| Variable | Purpose | Default |
|---|---|---|
| HOST | Server listening address | Localhost or Railway-compatible host |
| PORT | HTTP server port | 8000 |
| INVENTORY_DB | SQLite database location | inventory.sqlite3 |
| INVENTORY_USER | Authentication username | admin |
| INVENTORY_PASSWORD | Authentication password | Empty locally |
| INVENTORY_ORIGIN | Allowed public website origin | Automatically evaluated |

Authentication is mandatory when deploying on Railway or binding to a non-loopback network interface.

For local development, authentication is optional.

---

## REST API

### System endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Application health check |

### Collection endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/collections | Retrieve registered collections |
| POST | /api/collections | Register a new collection |
| PUT | /api/collections/{id} | Update an existing collection |

### Experimental case endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/cases | Retrieve registered cases |
| POST | /api/cases | Register a new case |
| PUT | /api/cases/{id} | Update an existing case |

### Metadata endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/modalities | Retrieve supported scientific modalities |

### Export endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/collections.csv | Export collection inventory |
| GET | /api/cases.csv | Export experimental cases |
| GET | /api/export.json | Export complete inventory |

All inventory endpoints require authentication when a password is configured.

The health check remains publicly accessible.

---

## Data storage and preservation

The application stores structured inventory metadata rather than large scientific image datasets.

The current database can document the existence of:

- Physical histological collections.
- Digitized histological sections.
- Existing two-dimensional plots.
- Three-dimensional reconstructions.
- Subject-specific MRI.
- Anatomical annotations.
- Experimental metadata.
- Existing digital file formats.
- Associated publications.
- Access restrictions.
- Opportunities for data integration.

Original scientific data remain under the control of their respective custodians.

Unknown information should remain unspecified rather than being inferred.

Estimated collection sizes should not be interpreted as deduplicated counts of experimental subjects.

---

## Interoperability

The long-term objective is to facilitate interoperability between distributed neuroanatomical collections and existing scientific research infrastructures.

Potential resources and standards for future evaluation include:

| Resource | Potential relevance |
|---|---|
| CoCoMac | Macaque connectivity information |
| MEBRAINS | Multimodal macaque atlas framework |
| NMT | Macaque reference template |
| EBRAINS | Digital neuroscience research infrastructure |
| BIDS | Research data organization and metadata |
| openMINDS | Semantic neuroscience metadata |
| OME | Microscopy image formats and metadata |
| OME-Zarr | Large multidimensional microscopy datasets |

These resources are candidates for future evaluation and integration.

The current application does not implement or claim compliance with these standards.

The registry is not intended to replace existing atlases, databases or research infrastructures.

---

## Research philosophy

The initiative follows a community-oriented research infrastructure approach.

The objective is to reduce duplicated technical effort across laboratories by facilitating shared tools, documentation and interoperable workflows.

An important consideration is minimizing the additional workload imposed on contributing researchers.

Rather than requiring every laboratory to adopt identical software or file formats, future developments should explore mechanisms for accommodating existing workflows and progressively harmonizing heterogeneous scientific data.

---

## Security and privacy

The current application is intended as a password-protected research prototype.

Implemented safeguards include:

- Shared password authentication.
- HTTPS compatibility through Railway.
- Input validation.
- Parameterized SQL statements.
- Restricted database table access.
- Restricted static file access.
- HTTP origin validation.
- Request size limits.
- Basic security response headers.
- CSV formula injection mitigation.

Current limitations include:

- No individual researcher accounts.
- No separate administrator and contributor roles.
- No submission approval workflow.
- No audit trail.
- No rate limiting.
- No dedicated spam prevention.
- No separation between public and private metadata fields.
- No automatic database backup system.

Authenticated users currently have equal access to the registered information.

The underlying Python HTTP server is intended for small research pilots rather than production-scale public services.

Real scientific information and personal contact details should only be collected after appropriate privacy, security and institutional data governance arrangements have been established.

---

## Database backups

The database should be backed up periodically.

For local use, stop the application before copying:

```text
inventory.sqlite3
```

For Railway deployments, use appropriate volume backup mechanisms where available.

CSV and JSON exports provide additional access to inventory records, but they are not a complete automated database restoration mechanism.

Do not copy an actively written SQLite database using ordinary file copying. Use the SQLite backup API or stop the application first.

---

## Troubleshooting

### Application failed to respond

Verify the Railway start command:

```bash
python server.py
```

Verify the network settings:

```text
HOST=0.0.0.0
PORT=8000
```

Verify the public networking target port:

```text
8000
```

Check the Railway deployment logs.

### Application terminates immediately

Verify that the authentication password has been configured:

```text
INVENTORY_PASSWORD
```

The application refuses to start on Railway without a password.

### Origin rejected

Verify that the optional INVENTORY_ORIGIN variable exactly matches the public HTTPS domain.

Do not include a trailing slash.

### Database records disappear after deployment

Verify that the persistent volume is mounted at:

```text
/data
```

Verify the database environment variable:

```text
INVENTORY_DB=/data/inventory.sqlite3
```

Setting the database path alone does not provide persistent storage.

### Python cannot locate server.py

Verify the Railway root directory and repository structure.

The application should be started from the project directory containing server.py.

---

## Development roadmap

### Phase 1 — Collection inventory

- [x] Collection registration.
- [x] Collection-level metadata.
- [x] Experimental case registration.
- [x] Search and filtering.
- [x] CSV and JSON exports.
- [x] Configurable database location.
- [x] Railway-compatible server configuration.
- [x] Shared password authentication.
- [x] Application health check.
- [ ] Community review of metadata fields.

### Phase 2 — Data harmonization

- [ ] Establish minimum metadata requirements.
- [ ] Distinguish mandatory and optional metadata.
- [ ] Evaluate existing metadata standards.
- [ ] Introduce controlled vocabularies.
- [ ] Support bulk import of laboratory inventories.
- [ ] Implement duplicate collection detection.
- [ ] Expand experimental case metadata.

### Phase 3 — Community infrastructure

- [ ] Individual researcher accounts.
- [ ] Administrator and contributor permissions.
- [ ] Submission approval workflows.
- [ ] Private and public metadata separation.
- [ ] Audit trails.
- [ ] Automated backups.
- [ ] Institutional hosting and governance.

### Phase 4 — Scientific interoperability

- [ ] Integration with existing scientific repositories.
- [ ] Documentation of individual histological series.
- [ ] Documentation of injection sites and anatomical annotations.
- [ ] Support for spatial reference systems.
- [ ] Links to original histological images and plots.
- [ ] Evaluation of atlas registration workflows.
- [ ] Support for multimodal anatomical queries.

Future developments are subject to community discussion and technical evaluation.

---

## Contributing

Contributions and feedback are welcome, particularly regarding:

- Neuroanatomical metadata requirements.
- Histological collection documentation.
- Scientific data standards.
- Software interoperability.
- Research software engineering.
- Database architecture.
- User interface accessibility.
- Reproducible computational workflows.

GitHub Issues can be used to suggest improvements or report problems.

Pull requests can be used to propose modifications to the application.

Please use fictional or appropriately authorized examples when contributing code or documentation.

Do not include unpublished scientific data, personal contact information or restricted collection information in public issues or commits.

---

## Project status

NeuroAtlas Inventory is currently a research software prototype.

Its scientific scope, metadata requirements and technical architecture remain open to refinement through discussions with the neuroanatomical research community.

The application does not currently perform histological image registration, automated neuronal detection or multimodal atlas reconstruction.

---

## License and attribution

A software license has not yet been selected.

Public visibility of the repository does not itself grant permission to reuse, modify or redistribute its contents.

A software license and attribution policy should be agreed upon before wider distribution.

Scientific data and collection access remain subject to separate permissions.