from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import FormView

from apps.captacao_leads.forms import (
    FormularioDeContatoComercial,
    FormularioDePedidoDeSuporte,
)
from apps.captacao_leads.models import PedidoDeSuporteAnexo
from apps.captacao_leads.services.notificador_por_email import NotificadorPorEmail
from apps.captacao_leads.services.notificador_suporte_por_email import (
    NotificadorDeSuportePorEmail,
)


class FormularioDeContatoView(FormView):
    """Exibe e processa o formulário de contato comercial do site institucional."""

    template_name = "captacao_leads/contato.html"
    form_class = FormularioDeContatoComercial
    success_url = reverse_lazy("captacao_leads:contato")

    def form_valid(self, form):
        contato = form.save(commit=False)
        contato.aceitou_a_politica_em = timezone.now()

        if settings.HABILITAR_REGISTRO_BANCO:
            contato.save()

        if settings.HABILITAR_ENVIO_EMAIL:
            NotificadorPorEmail().notificar(contato)

        messages.success(
            self.request,
            "Recebemos seu contato! Nossa equipe vai falar com você em breve.",
        )
        return super().form_valid(form)


class FormularioDePedidoDeSuporteView(FormView):
    """Processa o formulário de pedido de suporte técnico enviado pelo usuário."""

    form_class = FormularioDePedidoDeSuporte
    success_url = reverse_lazy("nucleo:central_de_ajuda")

    def form_valid(self, form):
        pedido = form.save(commit=False)
        pedido.aceitou_a_politica_em = timezone.now()

        arquivos_anexos = self.request.FILES.getlist("anexos")

        if settings.HABILITAR_REGISTRO_BANCO:
            pedido.save()
            for arquivo in arquivos_anexos:
                PedidoDeSuporteAnexo.objects.create(
                    pedido_de_suporte=pedido,
                    arquivo=arquivo,
                )

        if settings.HABILITAR_ENVIO_EMAIL:
            NotificadorDeSuportePorEmail().notificar(pedido, arquivos_anexados=arquivos_anexos)

        messages.success(
            self.request,
            "Sua solicitação de suporte foi enviada com sucesso! Nossa equipe entrará em contato em breve.",
        )
        return super().form_valid(form)

    def form_invalid(self, form):
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(self.request, f"{error}")
        return redirect("nucleo:central_de_ajuda")


