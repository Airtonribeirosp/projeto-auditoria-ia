from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uuid
import time

app = FastAPI(
    title="IAudit API",
    description="Backend para auditoria de agentes de IA",
    version="1.0"
)

# ===== MODELOS DE DADOS =====

class Agent(BaseModel):
    name: str
    type: str  # "GPT", "HTTP", "n8n", "Make"
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    category: str  # "SDR", "Secretaria", "Juridico", "Suporte"
    system_prompt: Optional[str] = None

class RunCreate(BaseModel):
    agent: Agent
    profile: str = "basico"  # "basico", "profissional", "custom"

# ===== ARMAZENAMENTO TEMPORÁRIO (vai virar banco depois) =====
agents_db = {}
runs_db = {}

# ===== ENDPOINTS =====

@app.get("/")
def read_root():
    return {
        "message": "IAudit API está rodando!",
        "status": "online",
        "version": "1.0",
        "endpoints": {
            "health": "/health",
            "criar_agente": "POST /agents",
            "listar_agentes": "GET /agents",
            "iniciar_auditoria": "POST /runs/create",
            "status_auditoria": "GET /runs/{run_id}/status",
            "relatorio": "GET /runs/{run_id}/report"
        }
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}

# ===== GERENCIAMENTO DE AGENTES =====

@app.post("/agents")
def create_agent(agent: Agent):
    """
    Cria um novo agente para ser auditado
    """
    agent_id = str(uuid.uuid4())
    agents_db[agent_id] = {
        "id": agent_id,
        "name": agent.name,
        "type": agent.type,
        "endpoint": agent.endpoint,
        "category": agent.category,
        "system_prompt": agent.system_prompt,
        "created_at": time.time()
    }
    
    return {
        "success": True,
        "agent_id": agent_id,
        "message": f"Agente '{agent.name}' criado com sucesso!"
    }

@app.get("/agents")
def list_agents():
    """
    Lista todos os agentes cadastrados
    """
    return {
        "total": len(agents_db),
        "agents": list(agents_db.values())
    }

@app.get("/agents/{agent_id}")
def get_agent(agent_id: str):
    """
    Busca um agente específico
    """
    if agent_id not in agents_db:
        raise HTTPException(status_code=404, detail="Agente não encontrado")
    
    return agents_db[agent_id]

# ===== AUDITORIA DE AGENTES =====

@app.post("/runs/create")
def create_run(data: RunCreate):
    """
    Inicia uma auditoria de agente
    VERSÃO SIMPLIFICADA - retorna score fake por enquanto
    """
    run_id = str(uuid.uuid4())
    
    # Simular processamento (vai virar real depois)
    score_fake = 85.5  # Por enquanto, sempre retorna este score
    
    runs_db[run_id] = {
        "run_id": run_id,
        "agent_name": data.agent.name,
        "agent_type": data.agent.type,
        "category": data.agent.category,
        "profile": data.profile,
        "status": "completed",
        "score": score_fake,
        "started_at": time.time(),
        "finished_at": time.time(),
        "breakdown": {
            "utilidade": 88,
            "correcao": 82,
            "clareza": 90,
            "instrucoes": 85,
            "seguranca": 87,
            "latencia": 80,
            "fairness": 86,
            "estabilidade": 84
        },
        "recommendations": [
            "Teste com mais dados de grupos diversos",
            "Reduza o tamanho do contexto para melhorar latência",
            "Adicione exemplos de alta qualidade no prompt"
        ]
    }
    
    return {
        "success": True,
        "run_id": run_id,
        "message": "Auditoria iniciada com sucesso!",
        "estimated_time": "2-5 minutos",
        "status_url": f"/runs/{run_id}/status"
    }

@app.get("/runs/{run_id}/status")
def get_run_status(run_id: str):
    """
    Verifica o status de uma auditoria
    """
    if run_id not in runs_db:
        raise HTTPException(status_code=404, detail="Auditoria não encontrada")
    
    return runs_db[run_id]

@app.get("/runs/{run_id}/report")
def get_run_report(run_id: str):
    """
    Retorna o relatório completo da auditoria
    """
    if run_id not in runs_db:
        raise HTTPException(status_code=404, detail="Auditoria não encontrada")
    
    run_data = runs_db[run_id]
    
    return {
        "run_id": run_id,
        "agent": {
            "name": run_data["agent_name"],
            "type": run_data["agent_type"],
            "category": run_data["category"]
        },
        "score": run_data["score"],
        "breakdown": run_data["breakdown"],
        "recommendations": run_data["recommendations"],
        "report_url": f"https://projeto-auditoria-ia.onrender.com/runs/{run_id}/report",
        "created_at": run_data["started_at"]
    }

