"""Loopback-only status and emergency stop API."""
from contextlib import closing

from fastapi import FastAPI, Header, HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

import studio


def create_app(folder=studio.RUNTIME):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])

    @app.get("/api/status")
    def status():
        with closing(studio.connect(folder)) as db:
            return {"mode": "offline", "stopped": studio.stopped(db),
                    "credit_usd": None, "spent_usd": 0,
                    "output_estimate_usd": studio.OUTPUT_MICRO_USD / 1_000_000,
                    "runs": [dict(row) for row in db.execute(
                        "SELECT day,state,winner,arm FROM runs ORDER BY day DESC LIMIT 30")]}

    @app.post("/api/stop")
    def emergency_stop(origin: str = Header(""), x_views: str = Header("")):
        if origin != "http://127.0.0.1:8000" or x_views != "stop":
            raise HTTPException(403)
        with closing(studio.connect(folder)) as db:
            studio.stop(db)
        return {"stopped": True}

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
