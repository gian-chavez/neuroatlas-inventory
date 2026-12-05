
"""
NeuroAtlas Inventory
====================

A lightweight research software platform for documenting distributed
neuroanatomical, histological and tract-tracing collections.

Backend architecture:
    - Python standard library
    - SQLite relational database
    - REST API using JSON
    - HTML, CSS and JavaScript frontend

Deployment:
    - Local development
    - Railway cloud hosting
    - Persistent SQLite storage
    - Optional local authentication
    - Mandatory authentication on Railway

Requirements:
    Python 3.10 or later

Usage:
    python server.py

No external Python packages are required.

This application is intended as a password-protected research
prototype rather than a production-ready public platform.
"""


# ============================================================
# 1. IMPORTS
# ============================================================

import base64
import binascii
import csv
import hmac
import io
import json
import logging
import os
import re
import sqlite3

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


# ============================================================
# 2. APPLICATION CONFIGURATION
# ============================================================

# Absolute path to the directory containing server.py.
# This ensures that files can be located independently of
# the directory from which the application is started.

ROOT = Path(__file__).resolve().parent


# Database location.
#
# Local development:
#     inventory.sqlite3
#
# Railway deployment:
#     /data/inventory.sqlite3
#
# The environment variable allows the database to be stored
# on a persistent volume independently of the source code.

DB = Path(
    os.environ.get(
        "INVENTORY_DB",
        str(ROOT / "inventory.sqlite3")
    )
)


# Detect whether the application is running on Railway.

ON_RAILWAY = bool(
    os.environ.get("RAILWAY_PROJECT_ID")
    or os.environ.get("RAILWAY_ENVIRONMENT_ID")
)


# Network configuration.
#
# Localhost prevents external access during local development.
# Railway requires the application to listen on 0.0.0.0.

HOST = os.environ.get(
    "HOST",
    "0.0.0.0" if ON_RAILWAY else "127.0.0.1"
)

PORT = int(
    os.environ.get("PORT", "8000")
)


# Shared authentication credentials.
#
# Credentials should be configured using environment variables.
# Never hardcode actual passwords into the source code.

USERNAME = os.environ.get(
    "INVENTORY_USER",
    "admin"
)

PASSWORD = os.environ.get(
    "INVENTORY_PASSWORD",
    ""
)


# Optional public website origin.
#
# Example:
# https://neuroatlas-inventory-production.up.railway.app
#
# Replace the example with your actual Railway domain.

PUBLIC_ORIGIN = os.environ.get(
    "INVENTORY_ORIGIN",
    ""
).rstrip("/")


# Maximum accepted HTTP request size, in bytes.

MAX_BODY = 200_000


# Maximum length of individual text fields.

MAX_TEXT = 10_000


# Application logger.

LOG = logging.getLogger("neuroatlas")


# ============================================================
# 3. DATABASE FIELD DEFINITIONS
# ============================================================

# These field names must correspond to the existing schema.sql
# and frontend app.js files.
#
# Changing the identifiers requires corresponding changes
# to the database schema and frontend.


# Collection-level metadata.

FIELDS = (
    "name institution country custodian contact species "
    "estimated_cases modalities tracers regions coverage "
    "tissue stains viability digitization plots "
    "reconstruction mri software formats metadata "
    "reference_space publications access_conditions "
    "restrictions sharing support notes"
).split()


# Individual experimental case metadata.

CASE_FIELDS = (
    "collection_id case_code species age sex tracer "
    "injection_site injection_volume concentration "
    "survival_time fixation section_plane section_thickness "
    "section_spacing available_series data_status notes"
).split()


# Allowed database tables and their corresponding fields.

TABLE_FIELDS = {
    "collections": FIELDS,
    "cases": CASE_FIELDS,
}


# Supported scientific modalities.
#
# These values must correspond to the options used
# by the frontend.

MODALITIES = [

    "Anterograde tracing",
    "Retrograde tracing",
    "Viral tracing",

    "Cytoarchitecture / Nissl",
    "Myeloarchitecture",
    "Immunohistochemistry",

    "Receptor autoradiography",
    "Gene expression / ISH",
    "Golgi / morphology",

    "MRI / DTI",
    "Electrophysiology",
    "Lesions / perturbations",

    "Other",

]


# ============================================================
# 4. STATIC FRONTEND FILES
# ============================================================

# Only explicitly listed frontend files can be served.
# This prevents accidental exposure of the database,
# Python source code or other server files.

STATIC = {

    "/": (
        "index.html",
        "text/html"
    ),

    "/app.js": (
        "app.js",
        "application/javascript"
    ),

    "/style.css": (
        "style.css",
        "text/css"
    ),

}


# ============================================================
# 5. DATABASE CONNECTION MANAGEMENT
# ============================================================

@contextmanager
def connect():
    """
    Open a database connection for a single operation.

    Features:
        - Automatic transaction handling
        - Automatic rollback on failure
        - Automatic connection closure
        - Foreign key enforcement
        - Named access to database columns
    """

    connection = sqlite3.connect(
        DB,
        timeout=10
    )

    connection.row_factory = sqlite3.Row

    try:

        connection.execute(
            "PRAGMA foreign_keys=ON"
        )

        with connection:
            yield connection

    finally:

        connection.close()


def init():
    """
    Initialize the SQLite database.

    The database directory is created automatically.

    Existing records are preserved because the schema
    creates tables only when they do not already exist.
    """

    DB.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    schema = (
        ROOT / "schema.sql"
    ).read_text(
        encoding="utf-8"
    )

    with connect() as connection:

        connection.executescript(schema)


# ============================================================
# 6. DATABASE RECORD RETRIEVAL
# ============================================================

def records(table):
    """
    Retrieve all records from an allowed database table.

    Parameters
    ----------
    table : str
        Either 'collections' or 'cases'.

    Returns
    -------
    list
        Database records represented as dictionaries.
    """

    if table not in TABLE_FIELDS:

        raise ValueError(
            "Unknown table."
        )

    with connect() as connection:

        rows = [

            dict(row)

            for row in connection.execute(
                f"SELECT * FROM {table} ORDER BY id DESC"
            )

        ]

    # SQLite stores collection modalities as JSON text.
    # Convert them back to Python lists for the frontend.

    if table == "collections":

        for row in rows:

            row["modalities"] = json.loads(
                row["modalities"]
            )

    return rows


# ============================================================
# 7. INPUT VALIDATION
# ============================================================

def clean(data, table):
    """
    Validate incoming collection or case metadata.

    Validation includes:
        - Allowed database fields
        - Required fields
        - Numerical fields
        - Scientific modality options
        - Maximum text length
        - Appropriate handling of unknown values

    Optional empty fields are stored as SQL NULL rather
    than being interpreted as negative observations.
    """

    if not isinstance(data, dict):

        raise ValueError(
            "Expected a JSON object."
        )

    result = {}

    for key in TABLE_FIELDS[table]:

        value = data.get(key)

        # ----------------------------------------------------
        # Scientific modalities
        # ----------------------------------------------------

        if key == "modalities":

            value = [] if value is None else value

            if (
                not isinstance(value, list)
                or any(x not in MODALITIES for x in value)
            ):

                raise ValueError(
                    "Invalid modalities."
                )

            # Remove duplicate modalities.

            result[key] = json.dumps(
                list(dict.fromkeys(value))
            )

        # ----------------------------------------------------
        # Numerical fields
        # ----------------------------------------------------

        elif key in (
            "estimated_cases",
            "collection_id"
        ):

            if value is None or value == "":

                result[key] = None

            else:

                if (
                    isinstance(value, bool)
                    or not re.fullmatch(
                        r"[0-9]{1,10}",
                        str(value)
                    )
                ):

                    raise ValueError(
                        f"Invalid {key}."
                    )

                number = int(value)

                if number > 1_000_000_000:

                    raise ValueError(
                        f"Invalid {key}."
                    )

                result[key] = number

        # ----------------------------------------------------
        # Text fields
        # ----------------------------------------------------

        else:

            if (
                value is not None
                and not isinstance(value, str)
            ):

                raise ValueError(
                    f"Invalid {key}."
                )

            value = (value or "").strip()

            if len(value) > MAX_TEXT:

                raise ValueError(
                    f"{key} is too long."
                )

            result[key] = value or None

    # --------------------------------------------------------
    # Required fields
    # --------------------------------------------------------

    if table == "cases":

        required = (
            "collection_id",
            "case_code"
        )

    else:

        required = (
            "name",
            "institution"
        )

    for key in required:

        if not result[key]:

            raise ValueError(
                f'{key.replace("_", " ")} is required.'
            )

    return result


# ============================================================
# 8. CSV EXPORT
# ============================================================

def csv_bytes(table):
    """
    Export a database table as UTF-8 encoded CSV.

    Collection modalities are converted to semicolon-separated
    values.

    Common spreadsheet formula prefixes are neutralized
    to reduce the risk of CSV formula injection.
    """

    buffer = io.StringIO(
        newline=""
    )

    writer = csv.DictWriter(

        buffer,

        fieldnames=[
            "id",
            "created_at"
        ] + TABLE_FIELDS[table]

    )

    writer.writeheader()

    for row in records(table):

        for key, value in row.items():

            if isinstance(value, list):

                value = "; ".join(value)

            if (
                isinstance(value, str)
                and value.lstrip().startswith(
                    ("=", "+", "-", "@")
                )
            ):

                value = "'" + value

            row[key] = value

        writer.writerow(row)

    return buffer.getvalue().encode(
        "utf-8-sig"
    )


# ============================================================
# 9. HTTP REQUEST HANDLER
# ============================================================

class Handler(BaseHTTPRequestHandler):
    """
    Main HTTP request handler.

    Responsibilities:
        - Serve frontend files
        - Authenticate users
        - Handle REST API requests
        - Validate incoming data
        - Create and update database records
        - Export inventory data
        - Provide application health checks
    """

    # --------------------------------------------------------
    # Connection setup
    # --------------------------------------------------------

    def setup(self):

        super().setup()

        self.connection.settimeout(20)

    # --------------------------------------------------------
    # HTTP response generation
    # --------------------------------------------------------

    def respond(
        self,
        data,
        status=200,
        mime="application/json; charset=utf-8",
        filename=None,
        challenge=False
    ):
        """
        Generate an HTTP response.

        Python dictionaries and lists are automatically
        converted to JSON.

        Binary data can be returned directly, allowing
        HTML, CSS, JavaScript and CSV responses.
        """

        if not isinstance(data, bytes):

            data = json.dumps(
                data,
                ensure_ascii=False
            ).encode("utf-8")

        self.send_response(status)

        self.send_header(
            "Content-Type",
            mime
        )

        self.send_header(
            "Content-Length",
            str(len(data))
        )

        # Prevent sensitive inventory information from being
        # stored in browser or intermediary caches.

        self.send_header(
            "Cache-Control",
            "no-store"
        )

        self.send_header(
            "X-Content-Type-Options",
            "nosniff"
        )

        self.send_header(
            "X-Frame-Options",
            "DENY"
        )

        self.send_header(
            "Referrer-Policy",
            "no-referrer"
        )

        # Downloadable exports.

        if filename:

            self.send_header(

                "Content-Disposition",

                f'attachment; filename="{filename}"'

            )

        # Browser authentication prompt.

        if challenge:

            self.send_header(

                "WWW-Authenticate",

                'Basic realm="NeuroAtlas Inventory", '
                'charset="UTF-8"'

            )

        self.end_headers()

        self.wfile.write(data)

    # --------------------------------------------------------
    # Authentication
    # --------------------------------------------------------

    def authorized(self):
        """
        Validate shared HTTP Basic credentials.

        Authentication is optional when running locally,
        but mandatory when deploying on Railway.

        Remote access must use HTTPS.
        """

        if not PASSWORD:

            return True

        try:

            scheme, token = self.headers.get(
                "Authorization",
                ""
            ).split(" ", 1)

            supplied = base64.b64decode(
                token,
                validate=True
            )

            expected = (
                f"{USERNAME}:{PASSWORD}"
            ).encode("utf-8")

            valid = (

                scheme.lower() == "basic"

                and hmac.compare_digest(
                    supplied,
                    expected
                )

            )

        except (
            ValueError,
            binascii.Error
        ):

            valid = False

        if not valid:

            self.respond(

                {
                    "error": "Authentication required"
                },

                401,

                challenge=True

            )

        return valid

    # ========================================================
    # 10. GET REQUESTS
    # ========================================================

    def do_GET(self):
        """
        Handle requests for frontend files, database records,
        scientific modalities and exports.
        """

        try:

            path = urlparse(
                self.path
            ).path

            # ------------------------------------------------
            # Railway health check
            # ------------------------------------------------

            # This endpoint does not expose inventory records
            # and does not require authentication.

            if path == "/health":

                with connect() as connection:

                    connection.execute(
                        "SELECT 1"
                    ).fetchone()

                return self.respond({

                    "status": "ok"

                })

            # ------------------------------------------------
            # Authentication
            # ------------------------------------------------

            if not self.authorized():

                return

            # ------------------------------------------------
            # Frontend files
            # ------------------------------------------------

            if path in STATIC:

                filename, mime = STATIC[path]

                content = (

                    ROOT
                    / "static"
                    / filename

                ).read_bytes()

                return self.respond(

                    content,

                    mime=mime + "; charset=utf-8"

                )

            # ------------------------------------------------
            # Retrieve collections and experimental cases
            # ------------------------------------------------

            if path in (

                "/api/collections",
                "/api/cases"

            ):

                table = path.split("/")[-1]

                return self.respond(
                    records(table)
                )

            # ------------------------------------------------
            # Scientific modality definitions
            # ------------------------------------------------

            if path == "/api/modalities":

                return self.respond(
                    MODALITIES
                )

            # ------------------------------------------------
            # Complete JSON export
            # ------------------------------------------------

            if path == "/api/export.json":

                return self.respond(

                    {

                        "schema_version": 1,

                        "collections": records(
                            "collections"
                        ),

                        "cases": records(
                            "cases"
                        ),

                    },

                    filename="inventory.json"

                )

            # ------------------------------------------------
            # CSV exports
            # ------------------------------------------------

            if path in (

                "/api/collections.csv",
                "/api/cases.csv"

            ):

                table = path.split(
                    "/"
                )[-1].split(".")[0]

                return self.respond(

                    csv_bytes(table),

                    mime="text/csv; charset=utf-8",

                    filename=table + ".csv"

                )

            # ------------------------------------------------
            # Unknown endpoint
            # ------------------------------------------------

            return self.respond(

                {
                    "error": "Not found"
                },

                404

            )

        except (
            OSError,
            sqlite3.Error
        ) as exc:

            LOG.error(

                "Read failed: %s",

                type(exc).__name__

            )

            self.respond(

                {
                    "error": "Unable to read inventory"
                },

                500

            )

    # ========================================================
    # 11. POST AND PUT REQUESTS
    # ========================================================

    def do_POST(self):
        """
        Create a new collection or experimental case.
        """

        self.write_record()

    def do_PUT(self):
        """
        Update an existing collection or experimental case.
        """

        self.write_record()

    # --------------------------------------------------------
    # Create or update database records
    # --------------------------------------------------------

    def write_record(self):
        """
        Handle record creation and modification.

        SQL values are parameterized to prevent
        SQL injection.

        Only the explicitly permitted database tables
        and field identifiers can be used.
        """

        if not self.authorized():

            return

        # Validate the requested API endpoint.

        match = re.fullmatch(

            r"/api/(collections|cases)(?:/([0-9]{1,18}))?",

            urlparse(self.path).path

        )

        if (

            not match

            or (
                self.command == "POST"
            ) != (
                match.group(2) is None
            )

        ):

            return self.respond(

                {
                    "error": "Not found"
                },

                404

            )

        # ----------------------------------------------------
        # Origin validation
        # ----------------------------------------------------

        # Railway provides HTTPS through its reverse proxy.
        #
        # The browser therefore uses an HTTPS origin even
        # though the backend itself receives HTTP traffic.
        #
        # Cross-origin writes are rejected.

        origin = self.headers.get(
            "Origin"
        )

        host = self.headers.get(
            "Host",
            ""
        )

        if PUBLIC_ORIGIN:

            allowed = {
                PUBLIC_ORIGIN
            }

        else:

            allowed = {

                f"http://{host}",

                f"https://{host}"

            }

        if origin and origin not in allowed:

            return self.respond(

                {
                    "error": "Origin rejected"
                },

                403

            )

        # ----------------------------------------------------
        # Validate request format
        # ----------------------------------------------------

        if (

            self.headers.get_content_type()

            != "application/json"

        ):

            return self.respond(

                {
                    "error": "JSON required"
                },

                415

            )

        try:

            length = int(

                self.headers.get(
                    "Content-Length",
                    "0"
                )

            )

            if not 0 < length <= MAX_BODY:

                return self.respond(

                    {
                        "error": "Invalid request size"
                    },

                    413

                )

            raw = self.rfile.read(length)

            if len(raw) != length:

                raise ValueError(
                    "Incomplete request body."
                )

            table, record_id = match.groups()

            row = clean(

                json.loads(raw),

                table

            )

            # ------------------------------------------------
            # Database operation
            # ------------------------------------------------

            with connect() as connection:

                # Update existing record.

                if record_id is not None:

                    assignments = ",".join(

                        f"{key}=?"

                        for key in row

                    )

                    cursor = connection.execute(

                        f"UPDATE {table} "
                        f"SET {assignments} "
                        "WHERE id=?",

                        (

                            *row.values(),

                            int(record_id)

                        )

                    )

                    if not cursor.rowcount:

                        return self.respond(

                            {
                                "error": "Record not found"
                            },

                            404

                        )

                # Create new record.

                else:

                    columns = ",".join(row)

                    placeholders = ",".join(

                        "?"

                        for _ in row

                    )

                    cursor = connection.execute(

                        f"INSERT INTO {table} "
                        f"({columns}) "
                        f"VALUES ({placeholders})",

                        tuple(row.values())

                    )

                    record_id = cursor.lastrowid

            # Return the identifier of the saved record.

            return self.respond(

                {
                    "id": int(record_id)
                },

                201 if self.command == "POST" else 200

            )

        # ----------------------------------------------------
        # Error handling
        # ----------------------------------------------------

        except (

            ValueError,
            TypeError,
            UnicodeError

        ) as exc:

            return self.respond(

                {
                    "error": str(exc)
                },

                400

            )

        except sqlite3.IntegrityError:

            return self.respond(

                {

                    "error":

                        "Invalid collection reference "
                        "or duplicate case code."

                },

                409

            )

        except sqlite3.Error as exc:

            LOG.error(

                "Write failed: %s",

                type(exc).__name__

            )

            return self.respond(

                {
                    "error": "Unable to save record"
                },

                500

            )

        except TimeoutError:

            return self.respond(

                {
                    "error": "Request timed out"
                },

                408

            )


# ============================================================
# 12. APPLICATION INITIALIZATION
# ============================================================

def main():
    """
    Configure and start the NeuroAtlas Inventory application.

    Startup checks prevent accidental deployment of an
    unprotected inventory to an external network.
    """

    logging.basicConfig(

        level=logging.INFO,

        format=(
            "%(asctime)s "
            "%(levelname)s "
            "%(message)s"
        )

    )

    # --------------------------------------------------------
    # Security configuration
    # --------------------------------------------------------

    if (

        (

            ON_RAILWAY

            or HOST not in (
                "127.0.0.1",
                "localhost"
            )

        )

        and not PASSWORD

    ):

        raise SystemExit(

            "Set INVENTORY_PASSWORD before exposing "
            "the registry to a network."

        )

    if ":" in USERNAME or not USERNAME:

        raise SystemExit(

            "INVENTORY_USER must be nonempty "
            "and cannot contain a colon."

        )

    # --------------------------------------------------------
    # Initialize the database
    # --------------------------------------------------------

    init()

    # Warn about potentially temporary database storage.

    if (

        ON_RAILWAY

        and "INVENTORY_DB" not in os.environ

    ):

        LOG.warning(

            "No persistent database path configured; "
            "redeployment may erase records."

        )

    # --------------------------------------------------------
    # Start HTTP server
    # --------------------------------------------------------

    with ThreadingHTTPServer(

        (HOST, PORT),

        Handler

    ) as server:

        LOG.info(

            "Inventory running on %s:%s",

            HOST,

            PORT

        )

        LOG.info(

            "Database: %s",

            DB

        )

        try:

            server.serve_forever()

        except KeyboardInterrupt:

            LOG.info(
                "Server stopped."
            )


# ============================================================
# 13. APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()