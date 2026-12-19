"""
CLI script to ingest metadata from sample_ingest_asset.json

Usage:
    python scripts/ingest_metadata.py [--base-url http://localhost:8000]
"""
import sys
import json
from pathlib import Path
from datetime import datetime

# Add backend/ to sys.path for imports
backend_dir = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend_dir))

try:
    # Try TestClient first (works when app is not running)
    from fastapi.testclient import TestClient
    from app.main import app
    
    client = TestClient(app)
    base_url = ""
    use_test_client = True
except ImportError:
    # Fall back to httpx if TestClient unavailable
    import httpx
    base_url = sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == "--base-url" else "http://localhost:8000"
    client = httpx.Client(base_url=base_url)
    use_test_client = False


def main():
    """Ingest sample asset metadata via API."""
    # Load sample data
    sample_file = backend_dir / "app" / "data" / "sample_ingest_asset.json"
    
    if not sample_file.exists():
        print(f"ERROR: Sample file not found at {sample_file}")
        sys.exit(1)
    
    with open(sample_file, "r", encoding="utf-8") as f:
        payload = json.load(f)
    
    print("=" * 80)
    print("METADATA INGESTION SCRIPT")
    print("=" * 80)
    print(f"Source: {sample_file.name}")
    print(f"Asset: {payload['asset']['asset_id']} ({payload['asset']['display_name']})")
    print(f"Upstream edges: {len(payload.get('upstream_edges', []))}")
    print(f"Baseline included: {payload.get('baseline') is not None}")
    print("-" * 80)
    
    # POST /api/v1/assets/ingest
    try:
        if use_test_client:
            response = client.post("/api/v1/assets/ingest", json=payload)
        else:
            response = client.post(f"{base_url}/api/v1/assets/ingest", json=payload)
        
        response.raise_for_status()
        result = response.json()
        
        print(f"\nIngestion Status: {result['status'].upper()}")
        print(f"Asset ID: {result['asset_id']}")
        print(f"Edges Added: {result['edges_added']}")
        print(f"Baseline Saved: {result['baseline_saved']}")
        print(f"Auto-generated Findings: {len(result['auto_generated_finding_ids'])}")
        
        if result['auto_generated_finding_ids']:
            print("\nAuto-generated Pending Findings:")
            for finding_id in result['auto_generated_finding_ids']:
                # Determine finding type from ID
                if "pii" in finding_id:
                    print(f"  - {finding_id} (PII Classification)")
                elif "owner" in finding_id:
                    print(f"  - {finding_id} (Ownership Gap)")
                else:
                    print(f"  - {finding_id}")
        
        print("\n" + "=" * 80)
        print("SUCCESS: Metadata ingested successfully")
        print("=" * 80)
        
        # Verify via GET /api/v1/assets/{asset_id}
        asset_id = result['asset_id']
        if use_test_client:
            verify_response = client.get(f"/api/v1/assets/{asset_id}")
        else:
            verify_response = client.get(f"{base_url}/api/v1/assets/{asset_id}")
        
        if verify_response.status_code == 200:
            asset_data = verify_response.json()
            print(f"\nVerified: Asset '{asset_data['display_name']}' found in catalog")
            print(f"  Owner: {asset_data.get('owner', '(none)')}")
            print(f"  Sensitivity: {asset_data.get('sensitivity_level', '(none)')}")
            print(f"  Columns: {len(asset_data.get('schema_columns', []))}")
        
    except Exception as e:
        print(f"\nERROR: Ingestion failed")
        print(f"  {type(e).__name__}: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
