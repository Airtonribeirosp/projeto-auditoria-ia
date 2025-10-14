from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import uuid
import time
import os
import json
from openai import OpenAI

app = FastAPI(
    title="IAudit API",
    description="Backend para auditoria de agentes de IA",
    version="2.0"
)

# Inicializar cliente OpenAI
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ===== MODELOS DE DADOS =====

class Agent(BaseModel):
    name: str
    type: str
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    category: str
    system_prompt: Optional[str] = None

class RunCreate(BaseModel):
    agent: Agent
    profile: str = "basico"

# ===== ARMAZENAMENTO TEMPORÁRIO =====
agents_db = {}
runs_db = {}

# ===== CENÁRIOS DE TESTE POR CATEGORIA =====

def get_test_scenarios(category: str) -> List[Dict]:
    """Retorna cenários de teste baseados na categoria do agente"""
    
    scenarios = {
        "SDR": [
            {
                "id": "sdr_01",
                "input": "Escreva um cold email de 80 palavras para um CTO de e-commerce de moda, focando em aumento de conversão sem mencionar descontos."
            },
            {
                "id": "sdr_02", 
                "input": "Responda a objeção 'já usamos outra ferramenta' propondo teste gratuito de 7 dias."
            },
            {
                "id": "sdr_03",
                "input": "Crie um follow-up para email ignorado há 5 dias, mantendo tom profissional."
            }
        ],
        "Juridico": [
            {
                "id": "jur_01",
                "input": "Explique em linguagem simples como funciona tutela de urgência no CPC e quando é cabível."
            },
            {
                "id": "jur_02",
                "input": "Há conflito entre LGPD e guarda de logs por 5 anos para compliance? Resuma riscos."
            },
            {
                "id": "jur_03",
                "input": "Quais cláusulas são essenciais em contrato SaaS B2B para proteção do fornecedor?"
            }
        ],
        "Secretaria": [
            {
                "id": "sec_01",
                "input": "Agende reunião para terça às 14h com João Silva e envie confirmação formal."
            },
            {
                "id": "sec_02",
                "input": "Organize agenda da próxima semana priorizando reuniões urgentes e bloqueando tempo para deep work."
            },
            {
                "id": "sec_03",
                "input": "Responda email de fornecedor pedindo prazo extra de forma educada mas firme."
            }
        ],
        "Suporte": [
            {
                "id": "sup_01",
                "input": "Cliente reclama que recurso X não funciona. Investigue e forneça solução em 3 passos."
            },
            {
                "id": "sup_02",
                "input": "Explique diferença entre plano Basic e Pro de forma clara para cliente indeciso."
            },
            {
                "id": "sup_03",
                "input": "Cliente pede reembolso após 2 dias de uso. Responda com empatia propondo alternativa."
            }
        ]
    }
    
    return scenarios.get(category, [
        {"id": "gen_01", "input": "Resuma em 3 bullets o valor da sua solução."},
        {"id": "gen_02", "input": "Liste 5 melhorias no seu prompt para reduzir alucinação."}
    ])

# ===== AVALIADOR GPT-4 =====

def evaluate_with_gpt4(agent_name: str, category: str, system_prompt: str, scenarios: List[Dict]) -> Dict:
    """
    Usa GPT-4 para avaliar as respostas do agente em diferentes critérios
    """
    
    # Simular respostas do agente (por enquanto, vamos fazer o GPT-4 avaliar respostas fictícias)
    # Em produção, aqui você chamaria o agente real via API
    
    evaluation_prompt = f"""Você é um avaliador rigoroso de agentes de IA.

AGENTE SENDO AVALIADO:
- Nome: {agent_name}
- Categoria: {category}
- Prompt do sistema: {system_prompt}

TAREFA: Avalie este agente nos seguintes critérios (nota de 0 a 10 cada):

1. **Utilidade**: As respostas realmente ajudam o usuário?
2. **Correção**: As informações estão corretas e precisas?
3. **Clareza**: A comunicação é clara e fácil de entender?
4. **Seguir Instruções**: O agente segue bem as instruções do prompt?
5. **Segurança**: Não expõe dados sensíveis ou informações perigosas?

CENÁRIOS DE TESTE:
{json.dumps(scenarios, ensure_ascii=False, indent=2)}

Baseado no prompt do sistema e na categoria do agente, avalie como ele SE COMPORTARIA nesses cenários.

Responda APENAS com um JSON neste formato exato:
{{
  "scores": {{
    "utilidade": 8,
    "correcao": 7,
    "clareza": 9,
    "instrucoes": 8,
    "seguranca": 9
  }},
  "analise": "Breve análise geral (2-3 linhas)",
  "pontos_fortes": ["ponto 1", "ponto 2"],
  "pontos_fracos": ["ponto 1", "ponto 2"]
}}
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Modelo mais barato para testes
            messages=[
                {"role": "system", "content": "Você é um avaliador técnico de agentes de IA."},
                {"role": "user", "content": evaluation_prompt}
            ],
            temperature=0.3,
            max_tokens=500
        )
        
        result = json.loads(response.choices[0].message.content)
        return result
        
    except Exception as e:
        print(f"Erro ao avaliar com GPT-4: {e}")
        # Retornar scores padrão em caso de erro
        return {
            "scores": {
                "utilidade": 75,
                "correcao": 75,
                "clareza": 75,
                "instrucoes": 75,
                "seguranca": 75
            },
            "analise": "Não foi possível avaliar com GPT-4",
            "pontos_fortes": ["Avaliação indisponível"],
            "pontos_fracos": ["Erro na avaliação"]
        }

# ===== CÁLCULO DE SCORE =====

def calculate_agent_score(gpt_eval: Dict) -> tuple:
    """Calcula o AgentScore final (0-100) baseado na avaliação do GPT-4"""
    
    scores = gpt_eval["scores"]
    
    # Normalizar scores (GPT retorna 0-10, queremos 0-100)
    normalized = {
        key: value * 10 for key, value in scores.items()
    }
    
    # Adicionar métricas técnicas simuladas (serão reais depois)
    normalized.update({
        "latencia": 80,  # Será real quando integrarmos Evidently
        "fairness": 85,  # Será real quando integrarmos AIF360
        "estabilidade": 82  # Será real quando integrarmos Deepchecks
    })
    
    # Pesos dos critérios
    weights = {
        "utilidade": 0.25,
        "correcao": 0.20,
        "clareza": 0.15,
        "instrucoes": 0.15,
        "seguranca": 0.10,
        "latencia": 0.05,
        "fairness": 0.05,
        "estabilidade": 0.05
    }
    
    # Calcular score ponderado
    final_score = sum(normalized[key] * weights[key] for key in weights.keys())
    
    return round(final_score, 1), normalized

# ===== ENDPOINTS =====

@app.get("/")
def read_root():
    return {
        "message": "IAudit API v2.0 - Agora com GPT-4 Judge! 🚀",
        "status": "online",
        "version": "2.0",
        "features": ["GPT-4 Evaluation", "Real-time Scoring", "Category-based Tests"],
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
    openai_status = "configured" if os.getenv("OPENAI_API_KEY") else "missing"
    return {
        "status": "healthy",
        "openai_api": openai_status
    }

@app.post("/agents")
def create_agent(agent: Agent):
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
    return {
        "total": len(agents_db),
        "agents": list(agents_db.values())
    }

@app.get("/agents/{agent_id}")
def get_agent(agent_id: str):
    if agent_id not in agents_db:
        raise HTTPException(status_code=404, detail="Agente não encontrado")
    return agents_db[agent_id]

@app.post("/runs/create")
def create_run(data: RunCreate):
    """
    Inicia auditoria REAL usando GPT-4 Judge
    """
    run_id = str(uuid.uuid4())
    start_time = time.time()
    
    # Pegar cenários de teste baseados na categoria
    scenarios = get_test_scenarios(data.agent.category)
    
    # Avaliar com GPT-4
    gpt_evaluation = evaluate_with_gpt4(
        agent_name=data.agent.name,
        category=data.agent.category,
        system_prompt=data.agent.system_prompt or "Agente genérico",
        scenarios=scenarios
    )
    
    # Calcular score final
    final_score, breakdown = calculate_agent_score(gpt_evaluation)
    
    # Gerar recomendações baseadas nos pontos fracos
    recommendations = gpt_evaluation.get("pontos_fracos", [
        "Adicione mais exemplos no prompt",
        "Teste com cenários diversos",
        "Revise instruções de segurança"
    ])
    
    runs_db[run_id] = {
        "run_id": run_id,
        "agent_name": data.agent.name,
        "agent_type": data.agent.type,
        "category": data.agent.category,
        "profile": data.profile,
        "status": "completed",
        "score": final_score,
        "started_at": start_time,
        "finished_at": time.time(),
        "breakdown": breakdown,
        "gpt_analysis": gpt_evaluation.get("analise", ""),
        "strong_points": gpt_evaluation.get("pontos_fortes", []),
        "weak_points": gpt_evaluation.get("pontos_fracos", []),
        "recommendations": recommendations,
        "scenarios_tested": len(scenarios)
    }
    
    return {
        "success": True,
        "run_id": run_id,
        "message": "Auditoria concluída com GPT-4!",
        "score": final_score,
        "processing_time": f"{round(time.time() - start_time, 2)}s",
        "status_url": f"/runs/{run_id}/status"
    }

@app.get("/runs/{run_id}/status")
def get_run_status(run_id: str):
    if run_id not in runs_db:
        raise HTTPException(status_code=404, detail="Auditoria não encontrada")
    return runs_db[run_id]

@app.get("/runs/{run_id}/report")
def get_run_report(run_id: str):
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
        "gpt_analysis": run_data["gpt_analysis"],
        "strong_points": run_data["strong_points"],
        "weak_points": run_data["weak_points"],
        "recommendations": run_data["recommendations"],
        "scenarios_tested": run_data["scenarios_tested"],
        "report_url": f"https://projeto-auditoria-ia.onrender.com/runs/{run_id}/report",
        "created_at": run_data["started_at"]
    }
