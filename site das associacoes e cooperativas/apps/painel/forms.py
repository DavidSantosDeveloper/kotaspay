import re

from django import forms

from apps.associados.models import Associado
from apps.contribuicoes.models import PlanoDeContribuicao


class FormularioDeAssociado(forms.ModelForm):
    """Formulário para cadastro e edição de associados/cooperados no painel do tenant."""

    senha = forms.CharField(
        label="Senha de acesso (opcional)",
        required=False,
        widget=forms.PasswordInput(attrs={"placeholder": "Defina uma senha para acesso ao portal"}),
        help_text="Preencha para criar ou atualizar a senha de acesso ao sistema (requer e-mail).",
    )

    class Meta:
        model = Associado
        fields = ["nome_completo", "documento", "email", "telefone", "data_de_ingresso", "ativo"]
        widgets = {
            "nome_completo": forms.TextInput(attrs={"placeholder": "Nome completo"}),
            "documento": forms.TextInput(attrs={"placeholder": "Somente números (11 ou 14 dígitos)"}),
            "email": forms.EmailInput(attrs={"placeholder": "email@exemplo.com"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(00) 00000-0000"}),
            "data_de_ingresso": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["data_de_ingresso"].input_formats = ["%Y-%m-%d"]

    def clean_documento(self):
        documento = re.sub(r"\D", "", self.cleaned_data.get("documento", ""))
        return documento

    def clean(self):
        cleaned = super().clean()
        senha = (cleaned.get("senha") or "").strip()
        email = (cleaned.get("email") or "").strip()
        if senha and not email:
            self.add_error("email", "Informe o e-mail para definir uma senha de acesso.")
        return cleaned


class FormularioDePlanoDeContribuicao(forms.ModelForm):
    """Formulário para cadastro e edição de planos de contribuição da organização."""

    class Meta:
        model = PlanoDeContribuicao
        fields = [
            "nome",
            "descricao",
            "tipo_de_regra",
            "valor",
            "dia_de_vencimento",
            "competencia_unica",
            "ativo",
        ]
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Ex.: Mensalidade Padrão"}),
            "descricao": forms.Textarea(attrs={"rows": 3, "placeholder": "Descrição opcional do plano"}),
            "valor": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
            "dia_de_vencimento": forms.NumberInput(attrs={"min": "1", "max": "31"}),
            "competencia_unica": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["competencia_unica"].input_formats = ["%Y-%m-%d"]
