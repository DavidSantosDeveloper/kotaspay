(function () {
  "use strict";

  /**
   * Calcula a maior ordem já preenchida nos formulários visíveis de um inline-group
   * (ignorando o empty-form e o formulário recém-adicionado, se informado).
   */
  function obterMaiorOrdem(grupo, linhaIgnorada) {
    var maior = 0;
    var inputs = grupo.querySelectorAll('input[id$="-ordem"]');
    inputs.forEach(function (input) {
      var linha = input.closest(".inline-related");
      if (!linha || linha.classList.contains("empty-form") || linha === linhaIgnorada) {
        return;
      }
      var valor = parseInt(input.value, 10);
      if (!isNaN(valor) && valor > maior) {
        maior = valor;
      }
    });
    return maior;
  }

  /**
   * Preenche o campo ordem da linha informada com (maior ordem + 1).
   */
  function definirProximaOrdem(grupo, linha) {
    if (!grupo || !linha) return;
    var inputOrdem = linha.querySelector('input[id$="-ordem"]');
    if (!inputOrdem) return;
    inputOrdem.value = obterMaiorOrdem(grupo, linha) + 1;
  }

  /**
   * Configura o cabeçalho <h3> de cada item do StackedInline como dropdown colapsável.
   */
  function configurarDropdownItem(linha, iniciarRecolhido) {
    if (!linha || linha.dataset.dropdownConfigurado === "1") return;
    var cabecalho = linha.querySelector(":scope > h3");
    var conteudo = linha.querySelector(":scope > fieldset");
    if (!cabecalho || !conteudo) return;

    linha.dataset.dropdownConfigurado = "1";
    cabecalho.style.cursor = "pointer";
    cabecalho.style.userSelect = "none";

    var seta = document.createElement("span");
    seta.className = "kp-inline-seta";
    seta.style.marginRight = "6px";
    seta.style.display = "inline-block";
    seta.style.transition = "transform 0.15s ease";
    cabecalho.insertBefore(seta, cabecalho.firstChild);

    function aplicarEstado(recolhido) {
      conteudo.style.display = recolhido ? "none" : "";
      seta.textContent = recolhido ? "▸" : "▾";
      linha.dataset.recolhido = recolhido ? "1" : "0";
    }

    // Não recolhe se houver erros de validação dentro do item
    var temErro = Boolean(linha.querySelector(".errorlist"));
    aplicarEstado(iniciarRecolhido && !temErro);

    cabecalho.addEventListener("click", function (event) {
      // Preserva o clique no checkbox/label de exclusão e links internos
      if (event.target.closest("input, label, a, .delete")) return;
      aplicarEstado(linha.dataset.recolhido !== "1");
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    // Ajusta ordem e dropdown nos inlines que possuem campo ordem
    document.querySelectorAll(".inline-group").forEach(function (grupo) {
      if (!grupo.querySelector('input[id$="-ordem"]')) return;

      var linhas = grupo.querySelectorAll(".inline-related:not(.empty-form)");
      linhas.forEach(function (linha) {
        var inputId = linha.querySelector('input[id$="-id"]');
        var inputOrdem = linha.querySelector('input[id$="-ordem"]');
        var ehNovo = !inputId || !inputId.value;
        if (ehNovo && inputOrdem && (!inputOrdem.value || parseInt(inputOrdem.value, 10) === 0)) {
          definirProximaOrdem(grupo, linha);
        }
        // Itens já salvos iniciam recolhidos; novo item fica aberto para edição
        configurarDropdownItem(linha, !ehNovo);
      });
    });

    // Evento disparado pelo Django Admin ao clicar em "Adicionar outro..."
    document.addEventListener("formset:added", function (event) {
      var linha = event.target;
      var grupo = linha ? linha.closest(".inline-group") : null;
      definirProximaOrdem(grupo, linha);
      configurarDropdownItem(linha, false);
    });

    // Fallback para versões do Django Admin que disparam via django.jQuery
    if (window.django && window.django.jQuery) {
      window.django.jQuery(document).on("formset:added", function (event, $row) {
        var linha = $row && $row[0] ? $row[0] : event.target;
        var grupo = linha ? linha.closest(".inline-group") : null;
        if (linha && grupo) {
          var inputOrdem = linha.querySelector('input[id$="-ordem"]');
          if (inputOrdem && (!inputOrdem.value || parseInt(inputOrdem.value, 10) === 0)) {
            definirProximaOrdem(grupo, linha);
          }
          configurarDropdownItem(linha, false);
        }
      });
    }
  });
})();
