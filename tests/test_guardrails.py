"""Testes dos guardrails de saída e do mascaramento de PII (A11)."""

import pytest

from equipe_atende.guardrails import DraftRejected, validate_draft
from equipe_atende.redact import mask_pii, mask_sender, preview


def test_rascunho_valido_passa():
    assert validate_draft("Olá! Como posso ajudar?") == "Olá! Como posso ajudar?"


def test_rascunho_vazio_rejeitado():
    with pytest.raises(DraftRejected):
        validate_draft("   ")
    with pytest.raises(DraftRejected):
        validate_draft("")


def test_rascunho_gigante_rejeitado():
    with pytest.raises(DraftRejected):
        validate_draft("x" * 2001)


def test_rascunho_com_chave_de_api_rejeitado():
    # O segredo de teste é montado por concatenação para que o arquivo
    # não contenha um valor com formato de chave real (o Gitleaks
    # sinalizaria o fixture); em tempo de execução a string é a mesma
    # e o guardrail precisa recusá-la.
    with pytest.raises(DraftRejected):
        validate_draft("Use esta chave: api_key: " + "sk-abcdefgh12345678" + " para acessar.")
    with pytest.raises(DraftRejected):
        validate_draft("Token ghp_abcdefghij1234567890 aqui.")


def test_rascunho_pedindo_senha_rejeitado():
    with pytest.raises(DraftRejected):
        validate_draft("Olá! Envie sua senha para confirmarmos o pedido.")


def test_rascunho_pedindo_codigo_rejeitado():
    with pytest.raises(DraftRejected):
        validate_draft("Informe o código de verificação que chegou no seu celular.")


def test_rascunho_pedindo_pix_para_liberar_rejeitado():
    with pytest.raises(DraftRejected):
        validate_draft("Faça um Pix para liberar o seu prêmio.")


def test_rascunho_com_promessa_impossivel_rejeitado():
    with pytest.raises(DraftRejected):
        validate_draft("Fique tranquilo: reembolso garantido na hora!")
    with pytest.raises(DraftRejected):
        validate_draft("Você ganha desconto de 50% garantido.")


def test_email_mascarado():
    masked = mask_pii("fale com ana.souza@email.com por favor")
    assert "ana.souza@email.com" not in masked
    assert "@email.com" in masked


def test_cpf_mascarado():
    masked = mask_pii("meu CPF é 123.456.789-09")
    assert "123.456.789-09" not in masked
    assert "123.***" in masked


def test_telefone_mascarado():
    masked = mask_pii("meu telefone é (31) 99999-1234")
    assert "99999-1234" not in masked
    assert "****-1234" in masked


def test_cartao_mascarado():
    masked = mask_pii("cartão 4111 1111 1111 1111")
    assert "4111 1111 1111 1111" not in masked


def test_remetente_mascarado():
    assert mask_sender("Ana Souza") == "Ana ***"
    assert mask_sender("ana@email.com").startswith("an***@")


def test_previa_corta_e_mascara():
    text = "a" * 100 + " ana@email.com"
    out = preview(text, limit=20)
    assert len(out) <= 20
    assert "ana@email.com" not in out
