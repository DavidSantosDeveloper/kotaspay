# Intencionalmente vazio.
#
# O Django Admin existe SOMENTE no schema público (backoffice da KotasPay) e o ledger
# vive nos schemas dos tenants: não há registro de admin para lançamentos. Qualquer
# consulta ao ledger por parte da equipe deve passar por telas/relatórios somente leitura.
