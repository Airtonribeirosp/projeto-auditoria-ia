from fastapi import FastAPI

app = FastAPI(
    title="IAudit API",
    description="Backend para auditoria de agentes de IA",
    version="1.0"
)

@app.get("/")
def read_root():
    return {
        "message": "IAudit API está rodando!",
        "status": "online",
        "version": "1.0"
    }
