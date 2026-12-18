"""Report readiness without printing credentials or circumventing quota cooldowns."""
import json
import os
from free_router import Router
from model_context import COVER_EXPERIMENT
from model_tasks import ProductionModels, STUDIO


def main():
    router=Router()
    if not router.enabled:
        missing=[key for key in ("FREELLMAPI_URL","FREELLMAPI_KEY") if not os.environ.get(key)]
        print(json.dumps({"state":"blocked","reason":"MISSING_CONFIGURATION" if missing else "no_approved_route",
                          "missing":missing,"requests_sent":0}))
        return 2
    if os.getenv("FREELLMAPI_EXPERIMENTS")!=COVER_EXPERIMENT or not router.models:
        print(json.dumps({"state":"blocked","reason":"explicit_experiment_and_model_allowlist_required","requests_sent":0}))
        return 2
    models=ProductionModels(STUDIO/"runtime/model-check",router=router)
    result,reason=models._remote_choice()
    if result is None:
        print(json.dumps({"state":"blocked","reason":reason}))
        return 2
    print(json.dumps({"state":"completion_verified","model":result["model"]}))
    return 0
