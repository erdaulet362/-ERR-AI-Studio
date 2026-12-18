"""Report readiness and retain bounded catalog evidence without exposing credentials."""
from datetime import datetime, timezone
import json
import os
from free_router import Router
from model_context import COVER_EXPERIMENT
from model_tasks import ProductionModels, STUDIO
from scene_recovery import atomic_write


def save_catalog(router, path):
    """Use only the snapshot from the existing check; never issue another request."""
    snapshot = getattr(router, "snapshot", None)
    if not isinstance(snapshot, dict) or snapshot.get("remote") is not True:
        return "not_observed"
    catalog = snapshot["catalog"]
    approved = [name for name in snapshot["models"][0]
                if name.endswith(":free") and name in router.models]
    report = {
        "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "catalog": catalog,
        "discovered": snapshot["discovered"],
        "catalog_limit": 200,
        "reason": snapshot["reason"],
        "approved_free_intersection": approved,
        "pricing_and_terms_verified": False,
        "scope": "Filtered diagnostic snapshot, not authorization for future requests.",
    }
    try:
        atomic_write(path, json.dumps(report, indent=2) + "\n")
    except OSError:
        return "write_failed"
    return "saved"


def main():
    router = Router()
    if not router.enabled:
        missing = [key for key in ("FREELLMAPI_URL", "FREELLMAPI_KEY") if not os.environ.get(key)]
        print(json.dumps({"state": "blocked", "reason": "MISSING_CONFIGURATION" if missing else "no_approved_route",
                          "missing": missing, "requests_sent": 0}))
        return 2
    if os.getenv("FREELLMAPI_EXPERIMENTS") != COVER_EXPERIMENT or not router.models:
        print(json.dumps({"state": "blocked", "reason": "explicit_experiment_and_model_allowlist_required",
                          "requests_sent": 0}))
        return 2
    models = ProductionModels(STUDIO / "runtime/model-check", router=router)
    result, reason = models._remote_choice()
    saved = save_catalog(router, STUDIO / "checks/available-models.json")
    if result is None:
        print(json.dumps({"state": "blocked", "reason": reason, "catalog_snapshot": saved}))
        return 2
    print(json.dumps({"state": "completion_verified", "model": result["model"], "catalog_snapshot": saved}))
    return 0
