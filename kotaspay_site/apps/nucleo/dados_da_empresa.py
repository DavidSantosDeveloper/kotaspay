"""
Dados da empresa exibidos nas páginas legais (Política de Privacidade,
Termos de Uso e LGPD).
Item vazio ("")  => a página legal o mostra destacado em amarelo como pendente 
pois não está preseente e com valor diferente de vazio  no dicionario 'DADOS_DA_EMPRESA' abaixo.
"""

DADOS_DA_EMPRESA = {
    "razao_social": "",
    "cnpj": "",
    "endereco": "",
    "nome_do_encarregado": "",
    "email_do_encarregado": "",
    "email_de_contato": "mariadorosariosantossousa23@gmail.com",   # contato comercial / vendas
    "email_de_suporte": "mariadorosariosantossousa23@gmail.com",   # e-mail de suporte técnico para o usuário
    "foro": "Teresina-PI", 
    "prazo_de_retencao": "12 meses",  # ex.: "12 meses"
    "data_de_atualizacao": "20/10/2026",  # ex.: "11/10/2026"
}
