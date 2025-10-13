print(´´ola mundo!´´)
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Dict, Any
import random

app = FastAPI(
    title="IAudit API",
    description="Backend para auditoria de agentes de IA",
    version="1.0"
)

# Modelo de dados
class AgentData(BaseModel):
    name: str
    description: str
    model: str
    metrics: Dict[str, Any] = {}

@app.get("/")
def root():
    return {"message": "🚀 Servidor da Auditoria IA está ativo e pronto!"}

@app.post("/runs.create")
def create_audit(agent: AgentData):
    """Simula uma análise de eficiência e risco de um agente de IA."""

    # Simula métricas básicas
    score_accuracy = round(random.uniform(70, 99), 2)
    score_bias = round(random.uniform(0, 10), 2)
    score_efficiency = round(random.uniform(60, 100), 2)

    # Resultado e recomendação
    result = {
        "agent_name": agent.name,
        "model_type": agent.model,
        "scores": {
            "accuracy": score_accuracy,
            "bias": score_bias,
            "efficiency": score_efficiency
        },
        "recommendation": "✅ Aprovado" if score_accuracy > 80 and score_bias < 5 else "⚠️ Revisar"
    }

    return {"status": "success", "data": result}
