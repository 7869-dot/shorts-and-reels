"""Loopback-only status and emergency stop API."""
from contextlib import closing

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

import studio


def create_app(folder=studio.RUNTIME):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])

    @app.get("/", response_class=HTMLResponse)
    def console():
        return """<!doctype html><html lang="en"><meta charset="utf-8">
        <title>Views | Offline rehearsal</title>
        <style>
        body{max-width:760px;margin:8vh auto;background:#101821;color:#edf5ff;
        font:17px/1.6 system-ui;padding:24px}h1{font-size:44px;margin:0}
        strong{color:#86e6cc}button{background:#ff9988;border:0;padding:14px 24px;
        border-radius:8px;font:bold 16px system-ui}li{margin:10px 0}
        </style><h1>Views</h1><strong>AI Art · Offline rehearsal</strong>
        <p>No live rendering or uploads. Spending $0. Credits unverified.</p>
        <button id="stop">Stop all runs</button><p id="state" role="status"></p>
        <h2>Simulated runs</h2><ul id="runs"></ul>
        <script>
        const state=document.querySelector('#state'), runs=document.querySelector('#runs');
        const button=document.querySelector('#stop');
        async function refresh(){
          try {
            const response=await fetch('/api/status',{cache:'no-store'});
            if(!response.ok) throw Error();
            const data=await response.json();
            state.textContent=data.stopped?'Stopped':'Dry runs enabled';
            button.disabled=data.stopped;
            runs.replaceChildren(...data.runs.map(row=>{
              const item=document.createElement('li');
              item.textContent=[row.day,row.arm,row.winner||'No winner',row.state].join(' · ');
              return item;
            }));
          } catch {state.textContent='Status unavailable. Check the local server.'}
        }
        button.onclick=async()=>{
          try {
            const result=await fetch('/api/stop',{method:'POST',headers:{'X-Views':'stop'}});
            if(!result.ok) throw Error();
            await refresh();
          } catch {state.textContent='Stop unconfirmed. Run python studio.py stop'}
        };
        refresh();setInterval(refresh,5000);
        </script></html>"""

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
