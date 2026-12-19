"""Export OpenAPI schema to JSON file."""
import json
import sys
from pathlib import Path

# Add backend/ to sys.path for imports
backend_dir = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend_dir))

from app.main import app

# Export OpenAPI schema
openapi_schema = app.openapi()

# Write to docs/openapi.json
output_path = backend_dir / "docs" / "openapi.json"
output_path.parent.mkdir(parents=True, exist_ok=True)

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(openapi_schema, f, indent=2)

print(f"OpenAPI schema exported to {output_path}")
print(f"Total endpoints: {len(openapi_schema['paths'])}")
print(f"Total schemas: {len(openapi_schema.get('components', {}).get('schemas', {}))}")
