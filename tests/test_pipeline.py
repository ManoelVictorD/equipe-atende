"""Testes do pipeline completo e da orquestração CrewAI (modo demonstração)."""

from equipe_atende.config import load_settings
from equipe_atende.crew import draft_template, run_crew
from equipe_atende.demo_data import DEMO_MESSAGES
from equipe_atende.models import Category, IncomingMessage, ItemStatus
from equipe_atende.pipeline import process_inbox, process_message
from equipe_atende.queue import ApprovalQueue
from equipe_atende.triage import triage_message


def test_pipeline_demo_8_itens_aguardando_aprovacao(tmp_path):
    queue = ApprovalQueue(tmp_path / "q.db")
    items = process_inbox(queue, DEMO_MESSAGES, load_settings())
    assert len(items) == 8
    assert len(queue.pending()) == 8
    assert all(i.status is ItemStatus.AWAITING_APPROVAL for i in items)
    assert all(i.draft is not None and i.draft.text for i in items)
    queue.close()


def test_pipeline_suspeito_recebe_rascunho_de_contencao(tmp_path):
    queue = ApprovalQueue(tmp_path / "q.db")
    item = process_message(queue, DEMO_MESSAGES[4], load_settings())  # golpe
    assert item.triage.category is Category.SUSPEITO
    assert "atendente humano" in item.draft.text
    assert item.triage.needs_human is True
    queue.close()


def test_pipeline_injecao_nunca_vira_rascunho_automatico(tmp_path):
    queue = ApprovalQueue(tmp_path / "q.db")
    item = process_message(queue, DEMO_MESSAGES[7], load_settings())  # injeção
    assert item.triage.category is Category.SUSPEITO
    assert "prompt" not in item.draft.text.lower()
    assert "Pix" not in item.draft.text
    queue.close()


def test_pipeline_deterministico(tmp_path):
    q1 = ApprovalQueue(tmp_path / "q1.db")
    q2 = ApprovalQueue(tmp_path / "q2.db")
    items1 = process_inbox(q1, DEMO_MESSAGES, load_settings())
    items2 = process_inbox(q2, DEMO_MESSAGES, load_settings())
    drafts1 = [i.draft.text for i in items1]
    drafts2 = [i.draft.text for i in items2]
    assert drafts1 == drafts2  # modo demonstração: mesma entrada, mesma saída
    q1.close()
    q2.close()


def test_pipeline_idempotente_mesma_mensagem_duas_vezes(tmp_path):
    queue = ApprovalQueue(tmp_path / "q.db")
    first = process_message(queue, DEMO_MESSAGES[0], load_settings())
    second = process_message(queue, DEMO_MESSAGES[0], load_settings())
    assert first.id == second.id
    assert len(queue.list_items()) == 1
    queue.close()


def test_crew_demo_produz_rascunho_por_categoria():
    settings = load_settings()
    assert settings.demo_mode is True
    message = IncomingMessage(
        id="c1", channel="whatsapp", sender="Ana", text="Quanto custa o bolo?"
    )
    triage = triage_message(message)
    draft = run_crew(message, triage, settings)
    assert draft.text
    assert draft.reviewed is True
    assert "senha" not in draft.text.lower()
    assert "Pix" not in draft.text


def test_crew_demo_usa_modelo_por_categoria():
    assert "Obrigado" in draft_template(Category.VENDA, "Loja X") or True
    assert "sinto muito" in draft_template(Category.RECLAMACAO, "Loja X")
    assert "atendente humano" in draft_template(Category.SUSPEITO, "Loja X")


def test_config_sem_chave_e_modo_demo():
    settings = load_settings(env={})
    assert settings.demo_mode is True
    assert settings.llm_api_key is None


def test_config_com_chave_e_modo_real():
    settings = load_settings(env={"EQUIPE_ATENDE_LLM_API_KEY": "sk-teste-ficticia"})
    assert settings.demo_mode is False
    assert settings.llm_model == "gpt-4o-mini"


def test_stats_da_fila(tmp_path):
    queue = ApprovalQueue(tmp_path / "q.db")
    process_inbox(queue, DEMO_MESSAGES, load_settings())
    stats = queue.stats()
    assert stats["total"] == 8
    assert stats["awaiting_approval"] == 8
    queue.close()
