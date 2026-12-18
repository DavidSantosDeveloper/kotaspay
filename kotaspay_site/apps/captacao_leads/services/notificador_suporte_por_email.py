from django.conf import settings
from django.core.mail import EmailMessage

from apps.captacao_leads.models import PedidoDeSuporte
from apps.captacao_leads.services.interfaces import NotificadorDePedidoDeSuporte
from apps.nucleo.dados_da_empresa import DADOS_DA_EMPRESA


class NotificadorDeSuportePorEmail(NotificadorDePedidoDeSuporte):
    """Envia um e-mail com anexos para a equipe de suporte técnico da KotasPay."""

    def notificar(self, pedido: PedidoDeSuporte, arquivos_anexados: list | None = None) -> None:
        destinatario = (
            DADOS_DA_EMPRESA.get("email_de_suporte")
            or getattr(settings, "EMAIL_SUPORTE_KOTASPAY", "")
            or getattr(settings, "EMAIL_COMERCIAL_KOTASPAY", "")
        )

        assunto = f"[Suporte KotasPay] {pedido.assunto}"
        corpo = (
            f"Novo pedido de suporte técnico recebido pelo site institucional:\n\n"
            f"Nome do solicitante: {pedido.nome_completo}\n"
            f"E-mail para resposta: {pedido.email}\n"
            f"Assunto: {pedido.assunto}\n"
            f"Data/hora: {pedido.criado_em.strftime('%d/%m/%Y às %H:%M') if pedido.criado_em else 'Agora'}\n\n"
            f"--- Conteúdo da solicitação ---\n"
            f"{pedido.mensagem}\n"
        )

        email = EmailMessage(
            subject=assunto,
            body=corpo,
            from_email=settings.EMAIL_REMETENTE_PADRAO,
            to=[destinatario],
            reply_to=[pedido.email],
        )

        if arquivos_anexados:
            for anexo in arquivos_anexados:
                # Se for um UploadedFile do Django
                if hasattr(anexo, "read") and hasattr(anexo, "name"):
                    anexo.seek(0)
                    email.attach(anexo.name, anexo.read(), getattr(anexo, "content_type", None))
                # Se for uma instância de PedidoDeSuporteAnexo já salva
                elif hasattr(anexo, "arquivo") and anexo.arquivo:
                    with anexo.arquivo.open("rb") as f:
                        email.attach(anexo.arquivo.name.split("/")[-1], f.read())

        email.send(fail_silently=False)
