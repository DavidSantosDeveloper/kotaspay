from django import forms

from apps.captacao_leads.models import ContatoComercial, PedidoDeSuporte


class FormularioDeContatoComercial(forms.ModelForm):
    aceite_da_politica = forms.BooleanField(
        label="Li e concordo com a Política de Privacidade",
        required=True,
        error_messages={
            "required": "Para enviar, é preciso aceitar a Política de Privacidade.",
        },
    )

    class Meta:
        model = ContatoComercial
        fields = [
            "nome_completo",
            "email",
            "whatsapp",
            "nome_da_organizacao",
            "tipo_de_organizacao",
            "faixa_de_associados",
            "objetivo_do_contato",
            "mensagem",
        ]
        widgets = {
            "mensagem": forms.Textarea(attrs={"rows": 4}),
        }


class WidgetDeUploadMultiplo(forms.FileInput):
    allow_multiple_selected = True


class FormularioDePedidoDeSuporte(forms.ModelForm):
    anexos = forms.FileField(
        label="Anexos (fotos ou arquivos)",
        required=False,
        widget=WidgetDeUploadMultiplo(attrs={"multiple": True, "class": "campo-file"}),
    )
    aceite_da_politica = forms.BooleanField(
        label="Li e concordo com a Política de Privacidade",
        required=True,
        error_messages={
            "required": "Para enviar sua solicitação, é preciso aceitar a Política de Privacidade.",
        },
    )

    class Meta:
        model = PedidoDeSuporte
        fields = [
            "nome_completo",
            "email",
            "assunto",
            "mensagem",
        ]
        widgets = {
            "nome_completo": forms.TextInput(attrs={"placeholder": "Ex: Carlos Silva"}),
            "email": forms.EmailInput(attrs={"placeholder": "seuemail@exemplo.com"}),
            "assunto": forms.TextInput(attrs={"placeholder": "Ex: Problema ao emitir cobrança"}),
            "mensagem": forms.Textarea(attrs={"rows": 4, "placeholder": "Descreva detalhadamente o problema ou dúvida..."}),
        }
